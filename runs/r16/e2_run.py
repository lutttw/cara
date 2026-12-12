# -*- coding: utf-8 -*-
"""E2 运行器：Yi-1.5-9B-Chat / MiniCPM4-8B，单候选是非判定，贪心；逐条落盘可续跑；访问日志。
正式（不带 --pilot）须 --prereg-sha。用法：python e2_run.py --model yi|minicpm [--pilot] [--prereg-sha <sha>]
（解释器 = conda pytorch）"""
import io, os, sys, json, hashlib, time, argparse, datetime
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, 'E2_ACCESS_LOG.txt')
PREREG_SHA = io.open(os.path.join(HERE, 'E2_PREREG.sha256'), encoding='utf-8').read().split()[0]
MODELS = {'yi': '01-ai/Yi-1.5-9B-Chat', 'minicpm': 'openbmb/MiniCPM4-8B'}
SYSTEM = '你是一名软件需求文档的信息抽取标注员。严格按要求作答，只输出要求的内容。'
TYPE_DEFS = [
    ('Capability', '系统应具备/支持/实现/提供的能力'),
    ('Object', '能力作用的数据或目标'),
    ('Platform', '执行能力的平台单元/载体'),
    ('Metric', '性能指标要求（时延、准确率、容量、精度等）'),
    ('Condition', '环境或触发条件'),
    ('Domain', '任务域'),
]
TYPE_DEFS_TEXT = '实体类型定义：\n' + '\n'.join('- %s：%s' % (t, d) for t, d in TYPE_DEFS)
USER_TMPL = ('{TYPE_DEFS}\n句子：{SENT}\n问题：按照类型定义，这句话里的「{SPAN}」是否应抽取为一个【{TYPE}】实体？\n只回答“是”或“否”。')


def log(action, detail):
    with io.open(LOG, 'a', encoding='utf-8', newline='\n') as f:
        f.write('%s | run | %s | %s\n' % (datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), action, detail))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True, choices=sorted(MODELS))
    ap.add_argument('--pilot', action='store_true')
    ap.add_argument('--prereg-sha', default=None)
    a = ap.parse_args()
    if not a.pilot:
        assert a.prereg_sha == PREREG_SHA, 'prereg sha mismatch'
    torch = __import__('torch')
    from transformers import AutoModelForCausalLM, AutoTokenizer
    calls = [json.loads(l) for l in io.open(os.path.join(HERE, 'e2_calls.jsonl'), encoding='utf-8') if l.strip()]
    if a.pilot:
        pick = [c for c in calls if c['kind'] == 'distractor'][:3] + [c for c in calls if c['kind'] == 'decl'][:2] + [c for c in calls if c['kind'] == 'alt'][:1]
        calls = pick
    log('start', 'model=%s pilot=%s calls=%d prereg_ok=%s' % (a.model, a.pilot, len(calls), a.pilot or a.prereg_sha == PREREG_SHA))
    mid = MODELS[a.model]
    tok = AutoTokenizer.from_pretrained(mid, trust_remote_code=(mid.startswith('openbmb')))
    model = AutoModelForCausalLM.from_pretrained(mid, dtype=torch.bfloat16, device_map='cuda',
                                                 trust_remote_code=(mid.startswith('openbmb')))
    _gc = model.generation_config.eos_token_id
    EOS_IDS = sorted({int(tok.eos_token_id)} | {int(x) for x in (_gc if isinstance(_gc, list) else [_gc])})
    PAD_ID = tok.pad_token_id if tok.pad_token_id is not None else EOS_IDS[0]
    print('stop token ids:', EOS_IDS, '| pad id:', PAD_ID)
    model.eval()
    out_path = os.path.join(HERE, 'outputs', 'e2_%s.jsonl' % a.model)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    done = {}
    if os.path.isfile(out_path):
        for l in io.open(out_path, encoding='utf-8'):
            r = json.loads(l)
            done[r['key']] = r
    for c in calls:
        if c['key'] in done:
            continue
        user = USER_TMPL.replace('{TYPE_DEFS}', TYPE_DEFS_TEXT).replace('{SENT}', c['sent']).replace('{SPAN}', c['span']).replace('{TYPE}', c['etype'])
        msgs = [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': user}]
        prompt = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        t0 = time.time()
        ids = tok(prompt, return_tensors='pt').to('cuda')
        with torch.no_grad():
            out = model.generate(**ids, max_new_tokens=16, do_sample=False, eos_token_id=EOS_IDS, pad_token_id=PAD_ID)
        raw = tok.decode(out[0][ids['input_ids'].shape[1]:], skip_special_tokens=True)
        ans = None
        for ch in ('是', '否'):
            if ch in raw:
                ans = ch
                break
        row = {'key': c['key'], 'kind': c['kind'], 'item': c['item'], 'etype': c['etype'], 'model': a.model,
               'answer': ans, 'raw': raw[:60], 'latency': round(time.time() - t0, 1)}
        done[c['key']] = row
        with io.open(out_path, 'a', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
    log('done', 'model=%s pilot=%s rows=%d' % (a.model, a.pilot, len(done)))
    print('done:', out_path, len(done), 'rows')


if __name__ == '__main__':
    main()
