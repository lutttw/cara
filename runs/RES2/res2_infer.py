# -*- coding: utf-8 -*-
"""RES2 inference: annotate the 100 test gate docs with the LoRA-adapted Qwen2.5-7B."""
import json, os, sys, time, re
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel

HERE = os.path.dirname(os.path.abspath(__file__))
RES1 = os.path.join(os.path.dirname(HERE), 'RES1')
GUID = open(os.path.join(RES1, 'g_resume.md'), encoding='utf-8').read()
OUT = os.path.join(HERE, 'test_annotations.jsonl')
MAX_NEW = 600
sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def build_user(text):
    return f'请标注以下中文简历文本中的命名实体：\n\n{text}\n\n按指南输出 JSON（entities），不要输出其他内容。'


def parse_json(text):
    m = re.search(r'\{[\s\S]*\}', text)
    if not m:
        return []
    try:
        d = json.loads(m.group(0))
    except Exception:
        return [{'text': t, 'type': ty} for t, ty in
                re.findall(r'"text"\s*:\s*"([^"]+)"\s*,\s*"type"\s*:\s*"([^"]+)"', text)]
    return [{'text': str(e['text']), 'type': str(e['type'])} for e in d.get('entities', [])
            if isinstance(e, dict) and e.get('text') and e.get('type')]


def main():
    docs = [json.loads(l) for l in open(os.path.join(HERE, 'test_docs.jsonl'), encoding='utf-8')]
    done = set()
    if os.path.exists(OUT):
        for l in open(OUT, encoding='utf-8'):
            try:
                done.add(json.loads(l)['qid'])
            except Exception:
                pass
    mid = 'Qwen/Qwen2.5-7B-Instruct'
    tok = AutoTokenizer.from_pretrained(os.path.join(HERE, 'res2_ckpt'))
    model = AutoModelForCausalLM.from_pretrained(mid, torch_dtype=torch.bfloat16, attn_implementation='sdpa', device_map='cuda')
    model = PeftModel.from_pretrained(model, os.path.join(HERE, 'res2_ckpt'))
    model.eval()
    tok.padding_side = 'left'
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    fout = open(OUT, 'a', encoding='utf-8')
    todo = [d for d in docs if d['id'] not in done]
    print('docs', len(docs), 'todo', len(todo))
    for i, d in enumerate(todo):
        torch.manual_seed(0); torch.cuda.manual_seed_all(0)
        msgs = [{'role': 'system', 'content': GUID}, {'role': 'user', 'content': build_user(d['text'])}]
        text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        enc = tok(text, return_tensors='pt', truncation=True, max_length=4096).to('cuda')
        with torch.no_grad():
            out = model.generate(**enc, max_new_tokens=MAX_NEW, do_sample=False, pad_token_id=tok.pad_token_id)
        gen = out[0][enc['input_ids'].shape[1]:]
        raw = tok.decode(gen, skip_special_tokens=True)
        fout.write(json.dumps({'qid': d['id'], 'model': 'qwen2.5-7b-lora', 'n_out': int(gen.shape[0]),
                               'raw_tail': raw[-200:], 'entities': parse_json(raw)}, ensure_ascii=False) + '\n')
        fout.flush()
        if (i+1) % 20 == 0:
            print(f'{i+1}/{len(todo)}', flush=True)
    print('RES2 INFER DONE')


if __name__ == '__main__':
    main()
