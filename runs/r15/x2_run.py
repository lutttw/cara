# -*- coding: utf-8 -*-
"""X2 运行器（本地模型，贪心解码；逐条落盘可续跑；访问日志）。只在预注册哈希落盘之后才允许正式运行（--prereg-sha 校验）。
用法（pytorch 环境解释器）：
  python x2_run.py --model yi --task probe  [--pilot]
  python x2_run.py --model minicpm --task judge [--pilot]
模型注册表里的两个主模型是本研究中未出现过的家族（Qwen / Llama / Falcon 是受审标注模型，DeepSeek / GLM 是裁判、优化器与写作助手，均不入选）；
Phi-4-mini 仅为 MiniCPM4 无法加载时的预登记备选。"""
import os, sys, io, json, time, re, hashlib, argparse, subprocess, random
os.environ.setdefault('HF_HUB_OFFLINE', '1')
os.environ.setdefault('TRANSFORMERS_OFFLINE', '1')
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import x2_prompts as P


def _release_root():
    """发布包根目录：优先环境变量 CARA_RELEASE；否则按“本脚本位于 <包根>/runs/r15/”解析。"""
    v = os.environ.get('CARA_RELEASE')
    if v:
        return v
    cand = os.path.abspath(os.path.join(HERE, '..', '..'))
    return cand if os.path.isdir(os.path.join(cand, 'data', 'CONCORD')) else None


REL = _release_root()
assert REL and os.path.isdir(os.path.join(REL, 'data', 'CONCORD')), 'release root not found: set CARA_RELEASE'
HUB = os.path.join(os.environ.get('HF_HOME', os.path.expanduser(os.path.join('~', '.cache', 'huggingface'))), 'hub')
MODELS = {
    'yi': ('01-ai/Yi-1.5-9B-Chat', os.path.join(HUB, 'models--01-ai--Yi-1.5-9B-Chat', 'snapshots', '1a0fc698cf883c4f5c325f026ca79f0ebd9955a5'), {}),
    'minicpm': ('OpenBMB/MiniCPM4-8B', os.path.join(HUB, 'models--OpenBMB--MiniCPM4-8B', 'snapshots', 'bb2ae14cf59d4ca769c4e42ece54cc3b82a58ef7'), {'trust_remote_code': True}),
    'phi': ('microsoft/Phi-4-mini-instruct', os.path.join(HUB, 'models--microsoft--Phi-4-mini-instruct', 'snapshots', 'cfbefacb99257ffa30c83adab238a50856ac3083'), {'trust_remote_code': True}),
}
MAX_NEW = {'probe': 2000, 'judge': 8}
SEED = 20261207

ap = argparse.ArgumentParser()
ap.add_argument('--model', required=True, choices=list(MODELS))
ap.add_argument('--task', required=True, choices=['probe', 'judge'])
ap.add_argument('--pilot', action='store_true')
ap.add_argument('--prereg-sha', default=None)
ap.add_argument('--limit', type=int, default=0, help='debug: only first N calls')
a = ap.parse_args()
if not a.pilot:
    assert a.prereg_sha, 'formal runs need --prereg-sha (the frozen X2_PREREG.md sha256)'
    real = hashlib.sha256(open(os.path.join(HERE, 'X2_PREREG.md'), 'rb').read()).hexdigest()
    assert real == a.prereg_sha, 'X2_PREREG.md changed since freeze: %s' % real

items = json.load(io.open(os.path.join(HERE, 'items.json'), encoding='utf-8'))
held = {json.loads(l)['id']: json.loads(l) for l in io.open(os.path.join(REL, 'data', 'CONCORD', 'civ_heldout.jsonl'), encoding='utf-8') if l.strip()}
pool = [json.loads(l) for l in io.open(os.path.join(REL, 'data', 'CONCORD', 'civ_pool.jsonl'), encoding='utf-8') if l.strip()]
contested_docs = {it['doc'] for it in items['items']}


def gpu_mem_used():
    try:
        o = subprocess.run(['nvidia-smi', '--query-gpu=memory.used,memory.total', '--format=csv,noheader,nounits'], capture_output=True, text=True, encoding='utf-8', errors='replace').stdout.strip().split('\n')[0]
        return [int(x) for x in o.split(',')]
    except Exception:
        return [None, None]


def chat(tok, msgs):
    if getattr(tok, 'chat_template', None):
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    # Yi-1.5-9B-Chat 的快照不带 chat_template：按其模型卡写 ChatML
    return ''.join('<|im_start|>%s\n%s<|im_end|>\n' % (m['role'], m['content']) for m in msgs) + '<|im_start|>assistant\n'


PAIR = re.compile(r'''\{\s*['"]type['"]\s*:\s*['"]([^'"]+)['"]\s*,\s*['"]text['"]\s*:\s*['"]([^'"]+)['"]\s*\}''')


def parse_probe(text, sentences):
    """单引号或双引号的对象都认；数组未闭合（触及词元上限）时按已完整的对象解析；原文一致性按去空白后的子串判断（与评分约定一致）。"""
    doc = ''.join('\n'.join(sentences).split())
    out = [{'type': t, 'text': x} for t, x in PAIR.findall(text)]
    for e in out:
        e['in_doc'] = ''.join(e['text'].split()) in doc
    return out


def parse_judge(text):
    t = text.strip()
    if t.startswith('候选一'):
        return 'first'
    if t.startswith('候选二'):
        return 'second'
    return None


name, path, kw = MODELS[a.model]
used, total = gpu_mem_used()
print('GPU memory used/total MiB: %s/%s | model %s @ %s' % (used, total, name, path[-40:]))
assert used is None or used < 8000, 'GPU busy: %s MiB in use' % used
import torch, transformers
from transformers import AutoTokenizer, AutoModelForCausalLM
t0 = time.time()
tok = AutoTokenizer.from_pretrained(path)
model = AutoModelForCausalLM.from_pretrained(path, torch_dtype=torch.bfloat16, device_map='cuda', **kw)
model.eval()
rev = os.path.basename(path)
log = io.open(os.path.join(HERE, 'X2_ACCESS_LOG.txt'), 'a', encoding='utf-8')
log.write('%s | START model=%s rev=%s task=%s pilot=%s transformers=%s torch=%s load_s=%.0f prereg_sha=%s\n' % (
    time.strftime('%Y-%m-%d %H:%M:%S'), name, rev, a.task, a.pilot, transformers.__version__, torch.__version__, time.time() - t0, a.prereg_sha or '-'))
log.close()

outdir = os.path.join(HERE, '_pilot' if a.pilot else 'outputs')
os.makedirs(outdir, exist_ok=True)
outp = os.path.join(outdir, 'x2_%s_%s.jsonl' % (a.task, a.model))
done = set()
if os.path.isfile(outp):
    for l in io.open(outp, encoding='utf-8'):
        if l.strip():
            done.add(json.loads(l)['key'])
outf = io.open(outp, 'a', encoding='utf-8')
sha = lambda s: hashlib.sha256(s.encode('utf-8')).hexdigest()


# 停止词元：分词器的结束符 + 生成配置里的结束符一并给出（Yi-1.5 的生成配置只认 <|endoftext|>，
# 而对话轮以 <|im_end|> 收尾；不显式给出的话，模型在答完之后会一直生成填充词元直到上限）
_gc_eos = model.generation_config.eos_token_id
EOS_IDS = sorted({int(tok.eos_token_id)} | {int(x) for x in (_gc_eos if isinstance(_gc_eos, list) else [_gc_eos])})
PAD_ID = tok.pad_token_id if tok.pad_token_id is not None else EOS_IDS[0]
print('stop token ids:', EOS_IDS, '| pad id:', PAD_ID)


def gen(msgs, max_new):
    ids = tok(chat(tok, msgs), return_tensors='pt').to('cuda')
    with torch.no_grad():
        o = model.generate(**ids, max_new_tokens=max_new, do_sample=False, eos_token_id=EOS_IDS, pad_token_id=PAD_ID)
    n_new = o.shape[1] - ids['input_ids'].shape[1]
    return tok.decode(o[0][ids['input_ids'].shape[1]:], skip_special_tokens=True), n_new


calls = 0
if a.task == 'probe':
    if a.pilot:
        docs = [d for d in pool if d['id'] not in contested_docs][:3]
    else:
        docs = [held[doc] for doc in sorted(contested_docs)]
    for d in docs:
        key = '%s|%s' % (a.model, d['id'])
        if key in done:
            continue
        msgs = P.probe_messages(d['sentences'])
        t1 = time.time()
        txt, n_new = gen(msgs, MAX_NEW['probe'])
        row = {'key': key, 'model': name, 'rev': rev, 'doc': d['id'], 'prompt_sha': sha(msgs[-1]['content']),
               'output_text': txt, 'new_tokens': n_new, 'truncated': n_new >= MAX_NEW['probe'], 'parsed': parse_probe(txt, d['sentences']),
               'latency_s': round(time.time() - t1, 2), 'done_at': time.strftime('%Y-%m-%d %H:%M:%S')}
        outf.write(json.dumps(row, ensure_ascii=False) + '\n'); outf.flush(); calls += 1
        print('probe %s | %d entities (%d in doc) | %.1fs' % (d['id'], len(row['parsed']), sum(e['in_doc'] for e in row['parsed']), row['latency_s']))
        if a.limit and calls >= a.limit:
            break
else:
    if a.pilot:
        # 伪条目：取未争议文档的金标实体造 3 个“跨度”与 3 个“抽不抽”问法，只为检查作答格式
        pool_ok = [d for d in pool if d['id'] not in contested_docs]
        pseudo = []
        for d in pool_ok:
            for g in d['gold_entities']:
                if g['type'] == 'Domain' and len(pseudo) < 3:
                    s = d['sentences'][g['first_sent']] if g['text'] in d['sentences'][g['first_sent']] else next(s for s in d['sentences'] if g['text'] in s)
                    pseudo.append({'id': 'P%d' % len(pseudo), 'type': 'Domain', 'stratum': 'span', 'alt_text': g['text'] + '业务', 'decl_text': g['text'], 'sentence': s})
                if g['type'] == 'Object' and 3 <= len(pseudo) < 6:
                    s = next(s for s in d['sentences'] if g['text'] in s)
                    pseudo.append({'id': 'P%d' % len(pseudo), 'type': 'Object', 'stratum': 'extract', 'alt_text': g['text'], 'sentence': s})
        rows = pseudo
    else:
        rows = items['items']
    seq = [(it, alt_first) for it in rows for alt_first in (True, False)]
    random.Random(SEED).shuffle(seq)
    for it, alt_first in seq:
        key = '%s|%s|%s' % (a.model, it['id'], 'af' if alt_first else 'df')
        if key in done:
            continue
        msgs = P.judge_messages(it, alt_first)
        t1 = time.time()
        txt, _ = gen(msgs, MAX_NEW['judge'])
        first = parse_judge(txt)
        choice = None
        if first:
            first_is_alt = alt_first
            choice = 'alt' if (first == 'first') == first_is_alt else 'decl'
        row = {'key': key, 'model': name, 'rev': rev, 'item': it['id'], 'order': 'alt_first' if alt_first else 'decl_first',
               'stratum': it['stratum'], 'prompt_sha': sha(msgs[-1]['content']), 'output_text': txt, 'first': first, 'choice': choice,
               'latency_s': round(time.time() - t1, 2), 'done_at': time.strftime('%Y-%m-%d %H:%M:%S')}
        outf.write(json.dumps(row, ensure_ascii=False) + '\n'); outf.flush(); calls += 1
        print('judge %s %s -> %s | %.1fs' % (it['id'], row['order'], choice, row['latency_s']))
        if a.limit and calls >= a.limit:
            break
outf.close()
log = io.open(os.path.join(HERE, 'X2_ACCESS_LOG.txt'), 'a', encoding='utf-8')
log.write('%s | END model=%s task=%s pilot=%s calls=%d out=%s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), name, a.task, a.pilot, calls, os.path.relpath(outp, HERE)))
log.close()
print('done: %d calls -> %s' % (calls, outp))
