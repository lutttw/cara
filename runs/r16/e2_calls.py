# -*- coding: utf-8 -*-
"""E2 调用构建：48 个 span 项 × 两候选 + 12 条干扰项 = 108 次/模型；种子 20261208 打乱调用顺序。
输出 e2_calls.jsonl（含 order 字段）。只读 items.json。用法：python e2_calls.py"""
import io, os, sys, json, random, datetime
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
ITEMS = os.path.join(HERE, 'items.json')
SEED = 20261208
calls = []
src = os.path.join(HERE, 'items.json')            # 本地副本（逐字拷贝自 X2 的 items.json；发布布局 = runs/r16/e2_items.json）
if not os.path.isfile(src):
    src = os.path.join(HERE, 'e2_items.json')
if not os.path.isfile(src):
    src = os.environ.get('X2_ITEMS', 'items.json')
assert os.path.isfile(src), 'items.json not found: set X2_ITEMS'
d = json.load(io.open(src, encoding='utf-8'))
spans = [i for i in d['items'] if i['stratum'] == 'span']
assert len(spans) == 48, len(spans)
for it in spans:
    calls.append({'key': '%s:decl' % it['id'], 'kind': 'decl', 'item': it['id'], 'sent': it['sentence'],
                  'span': it['decl_text'], 'etype': it['type']})
    calls.append({'key': '%s:alt' % it['id'], 'kind': 'alt', 'item': it['id'], 'sent': it['sentence'],
                  'span': it['alt_text'], 'etype': it['type']})
for it in spans[:12]:
    tp = 'Domain' if it['type'] != 'Domain' else 'Metric'
    calls.append({'key': '%s:dist' % it['id'], 'kind': 'distractor', 'item': it['id'], 'sent': it['sentence'],
                  'span': it['decl_text'], 'etype': tp})
rng = random.Random(SEED)
rng.shuffle(calls)
for i, c in enumerate(calls):
    c['order'] = i
with io.open(os.path.join(HERE, 'e2_calls.jsonl'), 'w', encoding='utf-8', newline='\n') as f:
    for c in calls:
        f.write(json.dumps(c, ensure_ascii=False) + '\n')
cnt = {}
for c in calls:
    cnt[c['kind']] = cnt.get(c['kind'], 0) + 1
print('calls written:', len(calls), cnt, '| seed', SEED, '|', datetime.datetime.now().strftime('%H:%M:%S'))
