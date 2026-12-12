# -*- coding: utf-8 -*-
"""RES1 annotator: the paper's four-model team annotates ChineseResume gate docs.

Protocol identical to run_c1.py: system = guideline (with two gold demonstrations),
user = document text, greedy decoding, JSON output. Same four models as the paper:
Qwen2.5-7B-Instruct, Qwen3-8B, Llama-3.1-8B-Instruct, Falcon3-7B-Instruct.

Env: HF_HOME=<cache>/hf_cache, HF_HUB_OFFLINE=1
Usage: python run_resume.py [model_tag[,model_tag...]]
"""
import json, os, sys, time, gc, re
os.environ.setdefault('PYTORCH_CUDA_ALLOC_CONF', 'expandable_segments:True')
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
GUIDELINE = open(os.path.join(HERE, 'g_resume.md'), encoding='utf-8').read()
OUT_PATH = os.environ.get('RES1_OUT', os.path.join(HERE, 'resume_annotations.jsonl'))
MAX_NEW = 600

MODELS = [
    ('qwen2.5-7b',  'Qwen/Qwen2.5-7B-Instruct', {}),
    ('qwen3-8b',    'Qwen/Qwen3-8B',            {'enable_thinking': False}),
    ('llama3.1-8b', 'NousResearch/Meta-Llama-3.1-8B-Instruct', {}),
    ('falcon3-7b',  'tiiuae/Falcon3-7B-Instruct', {}),
]


def build_user(d):
    return (f'请标注以下中文简历文本中的命名实体：\n\n{d["text"]}\n\n'
            '按指南输出 JSON（entities），不要输出其他内容。')


def parse_json(text):
    m = re.search(r'\{[\s\S]*\}', text)
    if not m:
        return {'entities': [], 'relations': []}
    try:
        d = json.loads(m.group(0))
    except Exception:
        ents = re.findall(r'"text"\s*:\s*"([^"]+)"\s*,\s*"type"\s*:\s*"([^"]+)"', text)
        return {'entities': [{'text': t, 'type': ty} for t, ty in ents], 'relations': []}
    ents = []
    for e in d.get('entities', []):
        if isinstance(e, dict) and e.get('text') and e.get('type'):
            ents.append({'text': str(e['text']), 'type': str(e['type'])})
    return {'entities': ents, 'relations': []}


def load_done():
    done = set()
    if os.path.exists(OUT_PATH):
        for l in open(OUT_PATH, encoding='utf-8'):
            try:
                r = json.loads(l)
                done.add((r['qid'], r['model']))
            except Exception:
                pass
    return done


def main():
    docs_path = os.environ.get('RES1_DOCS', os.path.join(HERE, 'resume_docs.jsonl'))
    docs = [json.loads(l) for l in open(docs_path, encoding='utf-8')]
    lim = os.environ.get('RES1_LIMIT')
    if lim: docs = docs[:int(lim)]
    only = sys.argv[1] if len(sys.argv) > 1 else None
    models = [m for m in MODELS if only is None or m[0] in only.split(',')]
    done = load_done()
    print(f'docs: {len(docs)}, done pairs: {len(done)}, models: {[m[0] for m in models]}')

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
                    {'role': 'user', 'content': build_user(d)}]
            try:
                text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, **ck)
            except TypeError:
                text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
            enc = tok(text, return_tensors='pt', truncation=True, max_length=4096).to('cuda')
            with torch.no_grad():
                out = model.generate(**enc, max_new_tokens=MAX_NEW, do_sample=False,
                                     pad_token_id=tok.pad_token_id)
            gen = out[0][enc['input_ids'].shape[1]:]
            raw = tok.decode(gen, skip_special_tokens=True)
            p = parse_json(raw)
            fout.write(json.dumps({'qid': d['id'], 'model': tag, 'n_out': int(gen.shape[0]),
                                   'latency': round(time.time()-tc, 1), 'raw_tail': raw[-200:],
                                   'entities': p['entities'], 'relations': p['relations']},
                                  ensure_ascii=False) + '\n')
            fout.flush()
            del enc, out, gen
            torch.cuda.empty_cache()
            if (i+1) % 10 == 0:
                print(f'[{tag}] {i+1}/{len(todo)} docs, {time.time()-t0:.0f}s', flush=True)
        del model
        gc.collect(); torch.cuda.empty_cache()
    print('RES1 ANNOTATION DONE')


if __name__ == '__main__':
    main()
