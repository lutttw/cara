# -*- coding: utf-8 -*-
"""RES2 data prep: convert ChineseResume test split, select k=100 gate docs (seed RES2-20261212)."""
import json, os, hashlib

D = r'data/chineseresume_raw'
OUT = r'.'
os.makedirs(OUT, exist_ok=True)
SEED = 'RES2-20261212'


def conv(path):
    rows = []
    raw = open(path, encoding='utf-8').read()
    blocks = [b for b in raw.split('\n\n') if b.strip()]
    for bi, b in enumerate(blocks):
        chars, tags = [], []
        for ln in b.split('\n'):
            p = ln.split()
            if len(p) != 2:
                continue
            chars.append(p[0]); tags.append(p[1])
        text = ''.join(chars); spans = []; i = 0
        while i < len(tags):
            t = tags[i]
            if t == 'O':
                i += 1; continue
            kind, typ = t.split('-', 1)
            if kind == 'S':
                spans.append({'type': typ, 'start': i, 'end': i + 1}); i += 1
            elif kind == 'B':
                j = i + 1
                while j < len(tags) and tags[j] == 'M-' + typ:
                    j += 1
                if j < len(tags) and tags[j] == 'E-' + typ:
                    j += 1
                spans.append({'type': typ, 'start': i, 'end': j}); i = j
            else:
                i += 1
        rows.append({'id': 'test-%d' % bi, 'text': text, 'spans': spans})
    return rows


def main():
    rows = conv(os.path.join(D, 'resume_test.char.bmes'))
    byid = {r['id']: r for r in rows}
    ordered = sorted(byid, key=lambda i: hashlib.sha256((SEED + i).encode()).hexdigest())
    gate = [i for i in ordered if len(byid[i]['spans']) >= 1][:100]

    def spans_text(d):
        return [{'type': s['type'], 'text': d['text'][s['start']:s['end']]} for s in d['spans']]

    with open(os.path.join(OUT, 'test_docs.jsonl'), 'w', encoding='utf-8') as f:
        for i in gate:
            f.write(json.dumps({'id': i, 'text': byid[i]['text']}, ensure_ascii=False) + '\n')
    with open(os.path.join(OUT, 'test_gold.jsonl'), 'w', encoding='utf-8') as f:
        for i in gate:
            f.write(json.dumps({'id': i, 'spans': spans_text(byid[i])}, ensure_ascii=False) + '\n')
    json.dump({'seed': SEED, 'gate_ids': gate, 'split': 'test', 'k': len(gate)},
              open(os.path.join(OUT, 'gate_selection.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('test docs:', len(rows), '| gate k:', len(gate),
          '| ents/doc min/median/max:', min(len(byid[i]['spans']) for i in gate),
          sorted(len(byid[i]['spans']) for i in gate)[50], max(len(byid[i]['spans']) for i in gate))


if __name__ == '__main__':
    main()
