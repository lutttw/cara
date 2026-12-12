"""修复方法迭代 runner：可配置 指南 / 输出格式 / token 上限 / 文档集 / 模型。
与 run_c1.py 的模型加载、chat template、greedy、seed、截断长度逐项一致；
新增：①紧凑行格式解析（消除 pretty-print JSON 的截断）②记录输出 token 数（精确截断判据）③raw 全文长度。
用法：
  python run_repair.py --guideline g.md --out annotations_x.jsonl [--models a,b] [--docs pilot_docs.jsonl]
                       [--format json|compact] [--max-new 900] [--limit 50]
"""
import json, os, sys, time, gc, re, argparse
os.environ.setdefault('PYTORCH_CUDA_ALLOC_CONF', 'expandable_segments:True')
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')
RESULTS = os.path.join(HERE, '..', 'results')

MODELS = [
    ('qwen2.5-7b',  'Qwen/Qwen2.5-7B-Instruct', {}),
    ('qwen3-8b',    'Qwen/Qwen3-8B',            {'enable_thinking': False}),
    ('llama3.1-8b', 'NousResearch/Meta-Llama-3.1-8B-Instruct', {}),
    ('falcon3-7b',  'tiiuae/Falcon3-7B-Instruct', {}),
]

def build_user(d, fmt):
    sents = '\n'.join(f'[{i+1}] {s}' for i, s in enumerate(d['sentences']))
    if fmt == 'compact':
        tail = '按指南的行格式输出（E|类型|文本 与 R|头|尾|关系类型），不要输出其他内容。'
    else:
        tail = '按指南输出 JSON（entities 与 relations），不要输出其他内容。'
    return f'请标注以下需求文档（共 {len(d["sentences"])} 句）：\n\n{sents}\n\n{tail}'

def parse_json(text):
    m = re.search(r'\{[\s\S]*\}', text)
    if m:
        try:
            d = json.loads(m.group(0))
            ents = [{'text': str(e['text']), 'type': str(e['type'])} for e in d.get('entities', [])
                    if isinstance(e, dict) and e.get('text') and e.get('type')]
            rels = [{'h': str(r['h']), 't': str(r['t']), 'type': str(r['type'])} for r in d.get('relations', [])
                    if isinstance(r, dict) and r.get('h') and r.get('t') and r.get('type')]
            return {'entities': ents, 'relations': rels, 'ok': True}
        except Exception:
            pass
    ents = re.findall(r'"text"\s*:\s*"([^"]+)"\s*,\s*"type"\s*:\s*"([^"]+)"', text)
    return {'entities': [{'text': t, 'type': ty} for t, ty in ents], 'relations': [], 'ok': False}

def parse_compact(text):
    ents, rels = [], []
    for ln in text.splitlines():
        ln = ln.strip().strip('`').strip()
        parts = [x.strip() for x in ln.split('|')]
        if len(parts) == 3 and parts[0] == 'E':
            ents.append({'text': parts[2], 'type': parts[1]})
        elif len(parts) == 4 and parts[0] == 'R':
            rels.append({'h': parts[1], 't': parts[2], 'type': parts[3]})
    return {'entities': ents, 'relations': rels, 'ok': bool(ents)}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--guideline', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--models', default=None)
    ap.add_argument('--docs', default='pilot_docs.jsonl')
    ap.add_argument('--format', default='json', choices=['json', 'compact'])
    ap.add_argument('--max-new', type=int, default=900)
    ap.add_argument('--limit', type=int, default=50)
    ap.add_argument('--skip', type=int, default=0)
    a = ap.parse_args()
    GUIDELINE = open(os.path.join(HERE, a.guideline), encoding='utf-8').read()
    OUT_PATH = os.path.join(RESULTS, a.out)
    docs = [json.loads(l) for l in open(os.path.join(DATA, a.docs), encoding='utf-8')][a.skip:a.skip + a.limit]
    models = [m for m in MODELS if a.models is None or m[0] in a.models.split(',')]
    done = set()
    if os.path.exists(OUT_PATH):
        for l in open(OUT_PATH, encoding='utf-8'):
            try:
                r = json.loads(l); done.add((r['qid'], r['model']))
            except Exception:
                pass
    print(f'docs: {len(docs)}, done: {len(done)}, models: {[m[0] for m in models]}, fmt: {a.format}, max_new: {a.max_new}', flush=True)
    fout = open(OUT_PATH, 'a', encoding='utf-8')
    for tag, repo, ck in models:
        t0 = time.time()
        tok = AutoTokenizer.from_pretrained(repo, trust_remote_code=True)
        model = AutoModelForCausalLM.from_pretrained(repo, torch_dtype=torch.bfloat16,
                                                     attn_implementation='sdpa', device_map='cuda',
                                                     trust_remote_code=True)
        model.eval()
        tok.padding_side = 'left'
        if tok.pad_token_id is None:
            tok.pad_token = tok.eos_token
        print(f'--- [{tag}] loaded in {time.time()-t0:.0f}s', flush=True)
        todo = [d for d in docs if (d['id'], tag) not in done]
        for i, d in enumerate(todo):
            tc = time.time()
            torch.manual_seed(0); torch.cuda.manual_seed_all(0)
            msgs = [{'role': 'system', 'content': GUIDELINE},
                    {'role': 'user', 'content': build_user(d, a.format)}]
            try:
                text_in = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, **ck)
            except TypeError:
                text_in = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
            enc = tok(text_in, return_tensors='pt', truncation=True, max_length=4096).to('cuda')
            with torch.no_grad():
                out = model.generate(**enc, max_new_tokens=a.max_new, do_sample=False,
                                     pad_token_id=tok.pad_token_id)
            n_out = int(out.shape[1] - enc['input_ids'].shape[1])
            raw = tok.decode(out[0][enc['input_ids'].shape[1]:], skip_special_tokens=True)
            p = parse_compact(raw) if a.format == 'compact' else parse_json(raw)
            fout.write(json.dumps({'qid': d['id'], 'model': tag, 'latency': round(time.time()-tc, 1),
                                   'n_out': n_out, 'parse_ok': p['ok'], 'raw_tail': raw[-200:],
                                   'entities': p['entities'], 'relations': p['relations']}, ensure_ascii=False) + '\n')
            fout.flush()
            del enc, out
            torch.cuda.empty_cache()
            if (i + 1) % 10 == 0:
                print(f'[{tag}] {i+1}/{len(todo)} docs, {time.time()-t0:.0f}s', flush=True)
        del model
        gc.collect(); torch.cuda.empty_cache()
    print('REPAIR RUN DONE', flush=True)

if __name__ == '__main__':
    main()
