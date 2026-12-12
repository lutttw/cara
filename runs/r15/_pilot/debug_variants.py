# -*- coding: utf-8 -*-
"""试跑调试 3：探针提示词的两种中性呈现变体，在三篇池文档上看 MiniCPM4 / Yi 是否稳定作答。指令文字不变。"""
import os, sys, json, io, time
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
VARIANTS = {
    'B_无编号': lambda s: '下面是一份软件需求文档，由若干句组成。\n' + P.TYPE_DEFS_TEXT + '\n' + INSTR + '\n文档：\n' + '\n'.join(s),
    'C_编号加作答提示': lambda s: '下面是一份软件需求文档，由若干句组成。\n' + P.TYPE_DEFS_TEXT + '\n' + INSTR + '\n文档：\n' + P.doc_text(s) + '\n实体（JSON 数组）：',
}
for vname, fn in VARIANTS.items():
    for i, d in enumerate(docs):
        msgs = [{'role': 'system', 'content': P.PROBE_SYSTEM}, {'role': 'user', 'content': fn(d['sentences'])}]
        p = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        ids = tok(p, return_tensors='pt').to('cuda')
        t0 = time.time()
        with torch.no_grad():
            o = model.generate(**ids, max_new_tokens=900, do_sample=False, pad_token_id=tok.eos_token_id)
        txt = tok.decode(o[0][ids['input_ids'].shape[1]:], skip_special_tokens=True)
        print('%s | %s | doc %d | %.1fs | new_tokens %d | chars %d | head %r' % (which, vname, i, time.time() - t0, o.shape[1] - ids['input_ids'].shape[1], len(txt), txt[:40]))
