# -*- coding: utf-8 -*-
"""E1 推理：两臂（D0 = 基础模型；ADAPTED = 基础 + e1_ckpt 适配器）× {pilot, refs, gate}。
正式读门须 --prereg-sha 与 E1_PREREG.sha256 一致。逐条落盘、可续跑；访问日志。
用法：python e1_infer.py --arm d0|adapted --split pilot|refs|gate [--prereg-sha <sha>] [--limit N]
（解释器 = conda pytorch）"""
import io, os, sys, json, hashlib, time, argparse, datetime, re
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, 'E1_ACCESS_LOG.txt')
PREREG_SHA = io.open(os.path.join(HERE, 'E1_PREREG.sha256'), encoding='utf-8').read().split()[0]
GUID = io.open(os.path.join(HERE, 'guideline_b0.md'), encoding='utf-8').read()
USER_TMPL = '请标注以下需求文档（共 {n} 句）：\n\n{body}\n\n按指南的行格式输出（E|类型|文本 与 R|头|尾|关系类型），不要输出其他内容。'


def log(action, detail):
    with io.open(LOG, 'a', encoding='utf-8', newline='\n') as f:
        f.write('%s | infer | %s | %s\n' % (datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), action, detail))


def build_user(d):
    body = '\n'.join('[%d] %s' % (i + 1, s) for i, s in enumerate(d['sentences']))
    return USER_TMPL.format(n=len(d['sentences']), body=body)


def parse_compact(text):
    ents = []
    for ln in text.splitlines():
        ln = ln.strip().strip('`').strip()
        parts = [x.strip() for x in ln.split('|')]
        if len(parts) == 3 and parts[0] == 'E' and parts[1] and parts[2]:
            ents.append({'text': parts[2], 'type': parts[1]})
    return ents


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--arm', required=True, choices=['d0', 'adapted'])
    ap.add_argument('--split', required=True, choices=['pilot', 'refs', 'gate'])
    ap.add_argument('--prereg-sha', default=None)
    ap.add_argument('--limit', type=int, default=None)
    a = ap.parse_args()
    if a.split == 'gate':
        assert a.prereg_sha == PREREG_SHA, 'prereg sha mismatch: gate is a formal read'
    torch = __import__('torch')
    from transformers import AutoModelForCausalLM, AutoTokenizer
    log('start', 'arm=%s split=%s prereg_ok=%s' % (a.arm, a.split, a.split != 'gate' or a.prereg_sha == PREREG_SHA))
    if a.split in ('pilot', 'gate'):
        splits = {}
        base = os.path.join(os.environ.get('C1_DATA') or r'<source-data>', 'scierc', 'processed_data', 'json')
        which = 'dev.json' if a.split == 'pilot' else 'test.json'
        split_rows = [json.loads(l) for l in io.open(os.path.join(base, which), encoding='utf-8') if l.strip()]
        doc_text = lambda r: '\n'.join(' '.join(toks) for toks in r['sentences'])
        if a.split == 'pilot':
            pick = json.load(io.open(os.path.join(HERE, 'e1_pilot_docs.json'), encoding='utf-8'))['pilot']
            docs = [{'id': 'PILOT-' + p['doc_key'], 'sentences': [' '.join(t) for t in split_rows[p['i']]['sentences']]} for p in pick]
            log('read dev text (pilot)', '3 docs')
        else:
            gate = json.load(io.open(os.path.join(HERE, 'e1_gate_split.json'), encoding='utf-8'))['gate']
            docs = []
            for p in gate:
                r = split_rows[p['i']]
                assert hashlib.sha256(doc_text(r).encode('utf-8')).hexdigest() == p['sha256_text'], 'gate doc hash drift'
                docs.append({'id': 'GATE-' + p['doc_key'], 'sentences': [' '.join(t) for t in r['sentences']]})
            log('read test text (formal gate inference; gold NOT read)', '%d docs' % len(docs))
    else:
        docs = [json.loads(l) for l in io.open(os.path.join(HERE, 'e1_refs.jsonl'), encoding='utf-8') if l.strip()]
        log('read refs (constructive gold in file; not shown to the model)', '%d docs' % len(docs))
    if a.limit:
        docs = docs[:a.limit]
    mid = 'Qwen/Qwen2.5-7B-Instruct'
    tok = AutoTokenizer.from_pretrained(mid)
    model = AutoModelForCausalLM.from_pretrained(mid, dtype=torch.bfloat16, device_map='cuda')
    if a.arm == 'adapted':
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, os.path.join(HERE, 'e1_ckpt'))
        log('adapter loaded', 'e1_ckpt')
    model.eval()
    out_path = os.path.join(HERE, 'outputs', 'e1_%s_%s.jsonl' % (a.arm, a.split))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    done = {}
    if os.path.isfile(out_path):
        for l in io.open(out_path, encoding='utf-8'):
            r = json.loads(l)
            done[r['id']] = r
    for d in docs:
        if d['id'] in done and done[d['id']].get('arm') == a.arm:
            continue
        msgs = [{'role': 'system', 'content': GUID}, {'role': 'user', 'content': build_user(d)}]
        prompt = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        t0 = time.time()
        ids = tok(prompt, return_tensors='pt').to('cuda')
        with torch.no_grad():
            out = model.generate(**ids, max_new_tokens=900, do_sample=False,
                                 pad_token_id=tok.eos_token_id)
        raw = tok.decode(out[0][ids['input_ids'].shape[1]:], skip_special_tokens=True)
        ents = parse_compact(raw)
        row = {'id': d['id'], 'arm': a.arm, 'split': a.split, 'raw_tail': raw[-400:], 'entities': ents,
               'n_out': len(ents), 'latency': round(time.time() - t0, 1)}
        done[d['id']] = row
        with io.open(out_path, 'a', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
        print('%-28s n=%3d %5.1fs' % (d['id'], len(ents), row['latency']), flush=True)
    log('done', 'arm=%s split=%s rows=%d out=%s' % (a.arm, a.split, len(done), out_path))
    print('done:', out_path)


if __name__ == '__main__':
    main()
