# -*- coding: utf-8 -*-
"""试跑调试 4：探针提示词呈现 A（现行：编号句、无尾行）对 C（编号句 + 作答提示行），三篇池文档，max_new_tokens=2000，
稳健解析（单/双引号、未闭合数组按完整对象解析）。结果写 _pilot/debug_variants4_<model>.json。用法：python debug_variants4.py <minicpm|yi>"""
import os, sys, json, io, time, re, ast
os.environ.setdefault('HF_HUB_OFFLINE', '1'); os.environ.setdefault('TRANSFORMERS_OFFLINE', '1')
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import x2_prompts as P
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
which = sys.argv[1]
import _pilot_paths
PATHS = _pilot_paths.PATHS
path = PATHS[which]
tok = AutoTokenizer.from_pretrained(path)
model = AutoModelForCausalLM.from_pretrained(path, torch_dtype=torch.bfloat16, device_map='cuda', trust_remote_code=(which == 'minicpm')).eval()
REL = _pilot_paths.RELEASE
items = json.load(io.open(os.path.join(HERE, 'items.json'), encoding='utf-8'))['items']
contested = {it['doc'] for it in items}
pool = [json.loads(l) for l in io.open(os.path.join(REL, 'data', 'CONCORD', 'civ_pool.jsonl'), encoding='utf-8') if l.strip()]
docs = [d for d in pool if d['id'] not in contested][:3]
INSTR = ('任务：依据上述实体类型定义，从文档中抽取全部实体。\n要求：\n1. 每个实体给出它在原文中连续出现的原文字符串（不得增、删、改任何字符）以及它的类型；\n'
         '2. 只输出一个 JSON 数组，每个元素形如 {"type": "<类型名>", "text": "<原文字符串>"}；不要输出任何解释或其他内容。')
HEAD = '下面是一份软件需求文档，由若干句组成。\n' + P.TYPE_DEFS_TEXT + '\n' + INSTR + '\n文档：\n'
VARIANTS = {'A': lambda s: HEAD + P.doc_text(s), 'C': lambda s: HEAD + P.doc_text(s) + '\n实体（JSON 数组）：'}
PAIR = re.compile(r'''\{\s*['"]type['"]\s*:\s*['"]([^'"]+)['"]\s*,\s*['"]text['"]\s*:\s*['"]([^'"]+)['"]\s*\}''')


def parse(text, sentences):
    doc = '\n'.join(sentences)
    out = [{'type': t, 'text': x} for t, x in PAIR.findall(text)]
    for e in out:
        e['in_doc'] = ''.join(e['text'].split()) in ''.join(doc.split())
    return out


res = []
for vname, fn in VARIANTS.items():
    for i, d in enumerate(docs):
        msgs = [{'role': 'system', 'content': P.PROBE_SYSTEM}, {'role': 'user', 'content': fn(d['sentences'])}]
        p = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        ids = tok(p, return_tensors='pt').to('cuda')
        t0 = time.time()
        with torch.no_grad():
            o = model.generate(**ids, max_new_tokens=2000, do_sample=False, pad_token_id=tok.eos_token_id)
        txt = tok.decode(o[0][ids['input_ids'].shape[1]:], skip_special_tokens=True)
        nt = o.shape[1] - ids['input_ids'].shape[1]
        ent = parse(txt, d['sentences'])
        res.append({'variant': vname, 'doc': d['id'], 'latency_s': round(time.time() - t0, 1), 'new_tokens': nt, 'truncated': nt >= 2000,
                    'n_ent': len(ent), 'n_in_doc': sum(e['in_doc'] for e in ent), 'n_gold': len(d['gold_entities']), 'head': txt[:60],
                    'output_text': txt})
        print('%s %s doc%d %s | %.0fs | tok %d%s | ent %d (in_doc %d) | gold %d' % (which, vname, i, d['id'], res[-1]['latency_s'], nt, ' TRUNC' if res[-1]['truncated'] else '', len(ent), res[-1]['n_in_doc'], res[-1]['n_gold']), flush=True)
json.dump(res, io.open(os.path.join(HERE, '_pilot', 'debug_variants4_%s.json' % which), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('written')
