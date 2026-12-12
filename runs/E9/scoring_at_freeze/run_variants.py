# -*- coding: utf-8 -*-
"""主流方法验证的 GPU 运行器（与 run_repair.py 的模型加载、chat template、截断设置逐项一致）。模式：
  annotate  任一指南 + 任一输出格式（compact / json / code）标注；code = 代码式输出（Python 列表字面量）
  conf      口头自信度：对已有的实体标注，让同一模型给每条标注打 0～100 的把握（主流的 verbalized confidence）
  sc        自一致：同一模型 T>0 采样 k 次（主流的 self-consistency），评估时按条目多数票聚合
用法：
  python run_variants.py annotate --guideline g_b0.md --format code --out vc_code_dev.jsonl --docs pilot_docs.jsonl
  python run_variants.py conf     --ann rep_ho_b0.jsonl --out vc_conf_ho.jsonl --docs heldout_docs.jsonl
  python run_variants.py sc       --k 3 --temp 0.7 --out vc_sc_ho.jsonl --docs heldout_docs.jsonl
断点续跑：已写入的 (qid, model[, k]) 跳过。
"""
import json, os, sys, time, gc, re, ast, argparse
os.environ.setdefault('PYTORCH_CUDA_ALLOC_CONF', 'expandable_segments:True')
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run_repair import MODELS, build_user, parse_compact, parse_json

DATA = os.path.join(HERE, '..', 'data')
RESULTS = os.path.join(HERE, '..', 'results')
G0_TASK = open(os.path.join(HERE, 'g_b0.md'), encoding='utf-8').read().split('## 4. 输出格式')[0]
CODE_TAIL = ('请标注以下需求文档（共 {n} 句），把抽取到的全部实体写成一个 Python 列表字面量：每个元素是 (文本, 类型) 的元组，'
             '类型只能取 Capability、Object、Platform、Metric、Condition、Domain 之一。只输出这个列表，不要解释、不要输出关系：\n\n{sents}')
CONF_TAIL = '请为你列出的每一条实体标注给出把握程度：你认为它确实是应抽取的、类型恰当的实体的概率，取 0～100 的整数。\n按行输出「编号 把握」，不要解释。'


def build_user_code(d):
    sents = '\n'.join(f'[{i + 1}] {s}' for i, s in enumerate(d['sentences']))
    return CODE_TAIL.format(n=len(d['sentences']), sents=sents)


def parse_code(text):
    m = re.search(r'\[.*\]', text, re.S)
    if m:
        try:
            v = ast.literal_eval(m.group(0))
            ents = [{'text': str(a[0]), 'type': str(a[1])} for a in v if isinstance(a, (tuple, list)) and len(a) >= 2 and a[0] and a[1]]
            if ents:
                return ents, True
        except Exception:
            pass
    ents = [{'text': a, 'type': b} for a, b in re.findall(r'\(\s*["\'](.+?)["\']\s*,\s*["\'](\w+)["\']\s*\)', text)]
    return ents, bool(ents)


def load(docs, ann=None):
    meta = [json.loads(l) for l in open(os.path.join(DATA, docs), encoding='utf-8')]
    A = {}
    if ann:
        for l in open(os.path.join(RESULTS, ann), encoding='utf-8'):
            r = json.loads(l); A.setdefault(r['model'], {})[r['qid']] = r
    return meta, A


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['annotate', 'conf', 'sc'])
    ap.add_argument('--guideline', default='g_b0.md'); ap.add_argument('--format', default='compact', choices=['compact', 'json', 'code'])
    ap.add_argument('--out', required=True); ap.add_argument('--docs', default='pilot_docs.jsonl'); ap.add_argument('--models', default=None)
    ap.add_argument('--max-new', type=int, default=900); ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--ann', default=None); ap.add_argument('--k', type=int, default=3); ap.add_argument('--temp', type=float, default=0.7)
    a = ap.parse_args()
    GUIDE = open(os.path.join(HERE, a.guideline), encoding='utf-8').read()
    meta, ANN = load(a.docs, a.ann)
    if a.limit:
        meta = meta[:a.limit]
    models = [m for m in MODELS if a.models is None or m[0] in a.models.split(',')]
    OUT_PATH = os.path.join(RESULTS, a.out)
    done = set()
    if os.path.exists(OUT_PATH):
        for l in open(OUT_PATH, encoding='utf-8'):
            try:
                r = json.loads(l); done.add((r['qid'], r['model'], r.get('k', 0)))
            except Exception:
                pass
    print(f'mode={a.mode} docs: {len(meta)}, done: {len(done)}, models: {[m[0] for m in models]}, guideline={a.guideline}, format={a.format}', flush=True)
    fout = open(OUT_PATH, 'a', encoding='utf-8')

    def jobs(tag):
        """(doc, k, user_text, system_text, gen_kwargs) —— 断点续跑后只留未完成的。"""
        out = []
        for d in meta:
            if a.mode == 'conf':
                r = ANN.get(tag, {}).get(d['id'])
                if not r or not r['entities']:
                    continue
                sents = '\n'.join(f'[{i + 1}] {s}' for i, s in enumerate(d['sentences']))
                lst = '\n'.join(f"{i + 1}. [{e['type']}] {e['text']}" for i, e in enumerate(r['entities']))
                out.append((d, 0, f'需求文档：\n{sents}\n\n你此前抽取的实体：\n{lst}\n\n{CONF_TAIL}', G0_TASK, dict(max_new_tokens=400)))
            elif a.mode == 'sc':
                for k in range(a.k):
                    out.append((d, k, build_user(d, 'compact'), GUIDE, dict(max_new_tokens=a.max_new, do_sample=True, temperature=a.temp, top_p=0.9, seed=1001 + k)))
            else:
                user = build_user_code(d) if a.format == 'code' else build_user(d, a.format)
                out.append((d, 0, user, GUIDE, dict(max_new_tokens=a.max_new)))
        return [j for j in out if (j[0]['id'], tag, j[1]) not in done]

    for tag, repo, ck in models:
        t0 = time.time()
        tok = AutoTokenizer.from_pretrained(repo, trust_remote_code=True)
        model = AutoModelForCausalLM.from_pretrained(repo, torch_dtype=torch.bfloat16, attn_implementation='sdpa', device_map='cuda',
                                                     trust_remote_code=True)
        model.eval()
        tok.padding_side = 'left'
        if tok.pad_token_id is None:
            tok.pad_token = tok.eos_token
        print(f'--- [{tag}] loaded in {time.time() - t0:.0f}s', flush=True)
        todo = jobs(tag)
        for i, (d, k, user, system, g) in enumerate(todo):
            tc = time.time()
            msgs = [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]
            try:
                text_in = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, **ck)
            except TypeError:
                text_in = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
            enc = tok(text_in, return_tensors='pt', truncation=True, max_length=4096).to('cuda')
            if g.get('seed'):
                torch.manual_seed(g['seed']); torch.cuda.manual_seed_all(g['seed'])
            with torch.no_grad():
                out = model.generate(**enc, do_sample=g.get('do_sample', False), max_new_tokens=g['max_new_tokens'],
                                     pad_token_id=tok.pad_token_id, **({k: g[k] for k in ('temperature', 'top_p') if k in g}))
            n_out = int(out.shape[1] - enc['input_ids'].shape[1])
            raw = tok.decode(out[0][enc['input_ids'].shape[1]:], skip_special_tokens=True)
            row = dict(qid=d['id'], model=tag, k=k, n_out=n_out, latency=round(time.time() - tc, 1), raw_tail=raw[-200:])
            if a.mode == 'conf':
                conf = {}
                for line in raw.splitlines():
                    nums = re.findall(r'\d+', line)
                    if len(nums) >= 2:
                        conf[int(nums[0]) - 1] = int(nums[1])
                row['conf'] = conf
            elif a.format == 'code':
                ents, ok = parse_code(raw); row.update(entities=ents, relations=[], parse_ok=ok)
            elif a.format == 'compact':
                p = parse_compact(raw); row.update(entities=p['entities'], relations=p['relations'], parse_ok=p['ok'])
            else:
                p = parse_json(raw); row.update(entities=p['entities'], relations=p['relations'], parse_ok=p['ok'])
            fout.write(json.dumps(row, ensure_ascii=False) + '\n'); fout.flush()
            del enc, out
            torch.cuda.empty_cache()
            if (i + 1) % 10 == 0:
                print(f'[{tag}] {i + 1}/{len(todo)} docs, {time.time() - t0:.0f}s', flush=True)
        del model
        gc.collect(); torch.cuda.empty_cache()
    print('VARIANT RUN DONE', flush=True)


if __name__ == '__main__':
    main()
