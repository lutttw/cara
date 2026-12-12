# -*- coding: utf-8 -*-
"""试跑调试 2：用运行器的原提示词，在新进程里对三篇池文档各生成一次，看“第二篇起返回 []”是否来自调用间的状态残留。"""
import os, sys, json, io, time
os.environ.setdefault('HF_HUB_OFFLINE', '1'); os.environ.setdefault('TRANSFORMERS_OFFLINE', '1')
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import x2_prompts as P
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
import _pilot_paths
path = _pilot_paths.PATHS['minicpm']
tok = AutoTokenizer.from_pretrained(path)
model = AutoModelForCausalLM.from_pretrained(path, torch_dtype=torch.bfloat16, device_map='cuda', trust_remote_code=True).eval()
REL = _pilot_paths.RELEASE
items = json.load(io.open(os.path.join(HERE, 'items.json'), encoding='utf-8'))['items']
contested = {it['doc'] for it in items}
pool = [json.loads(l) for l in io.open(os.path.join(REL, 'data', 'CONCORD', 'civ_pool.jsonl'), encoding='utf-8') if l.strip()]
docs = [d for d in pool if d['id'] not in contested][:3]
order = [int(x) for x in sys.argv[1:]] if len(sys.argv) > 1 else [0, 1, 2]
for i in order:
    d = docs[i]
    msgs = P.probe_messages(d['sentences'])
    p = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    ids = tok(p, return_tensors='pt').to('cuda')
    t0 = time.time()
    with torch.no_grad():
        o = model.generate(**ids, max_new_tokens=900, do_sample=False, pad_token_id=tok.eos_token_id)
    txt = tok.decode(o[0][ids['input_ids'].shape[1]:], skip_special_tokens=True)
    print('doc %d %s | in_tokens %d | %.1fs | new_tokens %d | out chars %d | head %r' % (i, d['id'], ids['input_ids'].shape[1], time.time() - t0, o.shape[1] - ids['input_ids'].shape[1], len(txt), txt[:50]))
    print('   last sentence of prompt:', repr(d['sentences'][-1][-40:]))
