# -*- coding: utf-8 -*-
"""试跑调试（池文档，不入读数）：MiniCPM4-8B 在探针任务上输出空数组，试几种提示词变体。只打印。"""
import os, sys, json, io, time
os.environ.setdefault('HF_HUB_OFFLINE', '1'); os.environ.setdefault('TRANSFORMERS_OFFLINE', '1')
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import torch, transformers
from transformers import AutoTokenizer, AutoModelForCausalLM
import _pilot_paths
path = _pilot_paths.PATHS['minicpm']
tok = AutoTokenizer.from_pretrained(path)
model = AutoModelForCausalLM.from_pretrained(path, torch_dtype=torch.bfloat16, device_map='cuda', trust_remote_code=True).eval()
REL = _pilot_paths.RELEASE
pool = [json.loads(l) for l in io.open(os.path.join(REL, 'data', 'CONCORD', 'civ_pool.jsonl'), encoding='utf-8') if l.strip()]
d = pool[0]
print('chat_template?', bool(getattr(tok, 'chat_template', None)), '| eos', tok.eos_token, '| pad', tok.pad_token)
TD = '- Capability：系统应具备/支持/实现/提供的能力\n- Object：能力作用的数据或目标\n- Platform：执行能力的平台单元/载体\n- Metric：性能指标要求（时延、准确率、容量、精度等）\n- Condition：环境或触发条件\n- Domain：任务域'
doc = '\n'.join('[%d] %s' % (i, s) for i, s in enumerate(d['sentences']))
plain = '\n'.join(d['sentences'])
variants = {
    'V0_原写法': '实体类型定义：\n' + TD + '\n任务：依据上述实体类型定义，从文档中抽取全部实体。\n要求：\n1. 每个实体给出它在原文中连续出现的原文字符串（不得增、删、改任何字符）以及它的类型；\n2. 只输出一个 JSON 数组，每个元素形如 {"type": "<类型名>", "text": "<原文字符串>"}；不要输出任何解释或其他内容。\n文档：\n' + doc,
    'V1_无句编号': '实体类型定义：\n' + TD + '\n任务：依据上述实体类型定义，从下面的需求文档中抽取全部实体。\n要求：每个实体给出原文中连续出现的原文字符串和它的类型；只输出 JSON 数组，元素形如 {"type": "类型名", "text": "原文字符串"}。\n需求文档：\n' + plain + '\nJSON 数组：',
    'V2_逐句': '实体类型定义：\n' + TD + '\n下面每一行是一句需求文档，后面跟着从该句抽取的实体（JSON 数组）。请照此格式为每一行作答：\n' + '\n'.join('[%d] %s' % (i, s) for i, s in enumerate(d['sentences'])) + '\n输出（每行：句子编号 + JSON 数组）：',
}
for name, user in variants.items():
    msgs = [{'role': 'system', 'content': '你是一名软件需求文档的信息抽取标注员。严格按要求作答，只输出要求的内容。'}, {'role': 'user', 'content': user}]
    p = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    ids = tok(p, return_tensors='pt').to('cuda')
    t0 = time.time()
    with torch.no_grad():
        o = model.generate(**ids, max_new_tokens=700, do_sample=False, pad_token_id=tok.eos_token_id)
    txt = tok.decode(o[0][ids['input_ids'].shape[1]:], skip_special_tokens=True)
    print('\n=== %s | %.1fs | %d chars' % (name, time.time() - t0, len(txt)))
    print(txt[:700])
print('\n--- formatted prompt head (V0):\n', p[:300])
