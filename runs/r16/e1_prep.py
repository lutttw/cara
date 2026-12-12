# -*- coding: utf-8 -*-
"""E1 prep：构建训练样本、门划分与参照副本；写数据清单。只读 <source-tree> 与迁移批次的输入；产物写本目录。
用法：python e1_prep.py   （解释器随意；只读文本，不触模型）"""
import io, os, sys, json, hashlib, shutil, datetime
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get('C1_DATA') or r'<source-data>'
SC = os.path.join(DATA, 'scierc', 'processed_data', 'json')
MIXED = os.path.join(DATA, 'docs_scierc_mixed.jsonl')
GUID_SRC = os.path.join(DATA, '..', 'src', 'g_scierc_b0.md')
LOG = os.path.join(HERE, 'E1_ACCESS_LOG.txt')


def log(action, detail):
    with io.open(LOG, 'a', encoding='utf-8', newline='\n') as f:
        f.write('%s | prep | %s | %s\n' % (datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), action, detail))


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def doc_text(r):
    return '\n'.join(' '.join(toks) for toks in r['sentences'])


def gold_lines(r):
    out, seen = [], set()
    for si, toks in enumerate(r['sentences']):
        for s, e, ty in r['ner'][si]:
            tx = ' '.join(toks[s:e + 1]).strip()
            key = (tx.lower(), ty)
            if tx and key not in seen:
                seen.add(key)
                out.append('E|%s|%s' % (ty, tx))
    return '\n'.join(out)


def main():
    for f in ('train.json', 'dev.json', 'test.json'):
        assert os.path.isfile(os.path.join(SC, f)), os.path.join(SC, f)
    splits = {}
    for f in ('train.json', 'dev.json', 'test.json'):
        splits[f[:-5]] = [json.loads(l) for l in io.open(os.path.join(SC, f), encoding='utf-8') if l.strip()]
    print('splits:', {k: len(v) for k, v in splits.items()})
    log('read train/dev/test text+ner', 'split sizes %s' % {k: len(v) for k, v in splits.items()})

    # 1) 训练样本（train split 金标 → E|行）
    n_ent = 0
    with io.open(os.path.join(HERE, 'e1_train.jsonl'), 'w', encoding='utf-8', newline='\n') as f:
        for r in splits['train']:
            sents = [' '.join(toks) for toks in r['sentences']]
            gl = gold_lines(r)
            n_ent += len(gl.split('\n')) if gl else 0
            f.write(json.dumps({'doc_key': r.get('doc_key', ''), 'sentences': sents, 'gold_lines': gl}, ensure_ascii=False) + '\n')
    print('train samples written | gold entity lines', n_ent)

    # 2) 门划分：test 按 sha256(text) 升序前 20（金标不读；文本哈希在先）
    rows = []
    for i, r in enumerate(splits['test']):
        t = doc_text(r)
        rows.append({'i': i, 'doc_key': r.get('doc_key', ''), 'sha256_text': hashlib.sha256(t.encode('utf-8')).hexdigest()})
    rows.sort(key=lambda x: (x['sha256_text'], x['i']))
    gate = rows[:20]
    man = {'rule': 'test split sorted by sha256 of doc_text (\'\\n\'.join of single-space-joined sentence tokens); first 20 = gate; gold ner NOT read at this step',
           'test_docs': len(splits['test']), 'gate': gate}
    io.open(os.path.join(HERE, 'e1_gate_split.json'), 'w', encoding='utf-8', newline='\n').write(json.dumps(man, ensure_ascii=False, indent=1) + '\n')
    print('gate split written: 20 of', len(splits['test']), '| first gate doc:', gate[0]['doc_key'], gate[0]['sha256_text'][:12])

    # 3) 试跑文档：dev 按 sha256 前 3
    rows = []
    for i, r in enumerate(splits['dev']):
        t = doc_text(r)
        rows.append({'i': i, 'doc_key': r.get('doc_key', ''), 'sha256_text': hashlib.sha256(t.encode('utf-8')).hexdigest()})
    rows.sort(key=lambda x: (x['sha256_text'], x['i']))
    pilot = rows[:3]
    io.open(os.path.join(HERE, 'e1_pilot_docs.json'), 'w', encoding='utf-8', newline='\n').write(json.dumps({'pilot': pilot}, ensure_ascii=False, indent=1) + '\n')

    # 4) 参照副本（迁移批次的 20 篇合成参照，构造金标随行）
    mixed = [json.loads(l) for l in io.open(MIXED, encoding='utf-8') if l.strip()]
    refs = [r for r in mixed if r.get('real') is False]
    assert len(refs) == 20, len(refs)
    with io.open(os.path.join(HERE, 'e1_refs.jsonl'), 'w', encoding='utf-8', newline='\n') as f:
        for r in refs:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('refs written:', len(refs), '| ids', sorted(r['id'] for r in refs)[:3], '...')

    # 5) 指南副本
    shutil.copyfile(GUID_SRC, os.path.join(HERE, 'guideline_b0.md'))

    # 6) 清单
    rec = {'created': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
           'inputs_sha256': {f: sha(os.path.join(SC, f)) for f in ('train.json', 'dev.json', 'test.json')} |
                            {'docs_scierc_mixed.jsonl': sha(MIXED), 'g_scierc_b0.md': sha(GUID_SRC)},
           'outputs_sha256': {fn: sha(os.path.join(HERE, fn)) for fn in
                              ('e1_train.jsonl', 'e1_gate_split.json', 'e1_refs.jsonl', 'guideline_b0.md')},
           'counts': {'train': len(splits['train']), 'dev': len(splits['dev']), 'test': len(splits['test']),
                      'train_gold_entity_lines': n_ent, 'refs': len(refs), 'gate': 20}}
    io.open(os.path.join(HERE, 'E1_DATA_MANIFEST.json'), 'w', encoding='utf-8', newline='\n').write(json.dumps(rec, ensure_ascii=False, indent=1) + '\n')
    print('manifest written')


if __name__ == '__main__':
    main()
