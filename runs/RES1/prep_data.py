# -*- coding: utf-8 -*-
"""RES1 data prep: ChineseResume (ResumeNER) dev split -> demo docs (2) + gate docs (60).

Selection rule (frozen BEFORE any annotation run):
  seed = 'RES1-20261212'
  order = sorted(ids, key = sha256(seed + id) hex)
  demos = first 2 docs in order with >= 3 gold entities   (worked examples in the guideline)
  gate  = next 60 docs in order with >= 1 gold entity     (calibration-gate sample, k = 60)
Gate docs and demo docs are disjoint by construction.

Outputs (experiments/RES1/):
  resume_docs.jsonl   {id, text} for the gate docs (annotation input)
  resume_gold.jsonl   {id, spans:[{type,text}]} reference for scoring
  demos.json          the two demonstration documents with gold JSON (for the guideline)
"""
import json, os, sys, hashlib

D = r'data/resume_dev.jsonl'
OUT = r'.'
os.makedirs(OUT, exist_ok=True)
SEED = 'RES1-20261212'

docs = [json.loads(l) for l in open(D, encoding='utf-8')]
byid = {d['id']: d for d in docs}
ordered = sorted(byid, key=lambda i: hashlib.sha256((SEED + i).encode()).hexdigest())

demos, gate = [], []
for i in ordered:
    d = byid[i]
    n = len(d['spans'])
    if len(demos) < 2:
        if n >= 3:
            demos.append(i)
        continue
    if n >= 1 and i not in demos:
        gate.append(i)
    if len(gate) == 60:
        break

def spans_text(d):
    out = []
    for s in d['spans']:
        t = d['text'][s['start']:s['end']]
        out.append({'type': s['type'], 'text': t})
    return out

with open(os.path.join(OUT, 'resume_docs.jsonl'), 'w', encoding='utf-8') as f:
    for i in gate:
        f.write(json.dumps({'id': i, 'text': byid[i]['text']}, ensure_ascii=False) + '\n')
with open(os.path.join(OUT, 'resume_gold.jsonl'), 'w', encoding='utf-8') as f:
    for i in gate + demos:
        f.write(json.dumps({'id': i, 'spans': spans_text(byid[i])}, ensure_ascii=False) + '\n')
json.dump({'seed': SEED, 'demo_ids': demos, 'gate_ids': gate,
           'demo_docs': [{'id': i, 'text': byid[i]['text'], 'spans': spans_text(byid[i])} for i in demos]},
          open(os.path.join(OUT, 'demos.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

print('docs total:', len(docs), '| demos:', demos, '| gate:', len(gate))
print('demo entity counts:', [len(byid[i]['spans']) for i in demos])
print('gate entity count min/median/max:',
      min(len(byid[i]['spans']) for i in gate),
      sorted(len(byid[i]['spans']) for i in gate)[30],
      max(len(byid[i]['spans']) for i in gate))
