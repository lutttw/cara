# -*- coding: utf-8 -*-
r"""语料再生成比对（内容级，按文档 id）：把生成器再生成的合成语料与发布包里的分片文件逐文档比对。
比对对象（文档与其金标均须逐字段相同）：
  data/synth_civilian/documents.jsonl + gold.jsonl  ↔  data/CONCORD/civ_{induction,heldout,pool}.jsonl（280 篇）
  data/synth_en/documents_en.jsonl + gold_en.jsonl  ↔  data/CONCORD/civ_en_{induction,heldout}.jsonl（84 篇；再生成集更大，按 id 取子集）
用法：python generator/compare_corpora.py <仓库根目录>   （先运行两个生成器；只读；全部相同则退出码 0）"""
import io, json, os, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'


def load(rel):
    p = os.path.join(ROOT, *rel.split('/'))
    return [json.loads(l) for l in io.open(p, encoding='utf-8') if l.strip()]


def by_id(rows):
    d = {}
    for r in rows:
        k = r.get('id', r.get('doc_id'))          # 文档文件用 id，金标文件用 doc_id
        assert k not in d, ('duplicate id', k)
        d[k] = r
    return d


def compare(name, docs_rel, gold_rel, released):
    docs, gold = by_id(load(docs_rel)), by_id(load(gold_rel))
    n = same = 0
    missing, differing, uncovered = [], [], set()
    for rel in released:
        for r in load(rel):
            n += 1
            d, g = docs.get(r['id']), gold.get(r['id'])
            if d is None or g is None:
                missing.append(r['id'])
                continue
            # 发布记录是生成器输出的派生形式：句子原样；金标实体按 (text, type) 去重并记首次出现句；关系取 (h, t, type)。
            # 比对规则 = 句子逐字相同、实体集与关系集相同、first_sent 等于该实体各出现位置的最小句号。
            ok = r['sentences'] == d['sentences'] and r['domain'] == d['domain'] == g['domain']
            if ok:
                ent = {}
                for s in g['entities']:
                    ent.setdefault((s['text'], s['type']), []).append(s['sent'])
                ok = (sorted((e['text'], e['type']) for e in r['gold_entities']) == sorted(ent)
                      and all(e['first_sent'] == min(ent[(e['text'], e['type'])]) for e in r['gold_entities'])
                      and sorted((x['h'], x['t'], x['type']) for x in r['gold_relations']) == sorted((x['h'], x['t'], x['type']) for x in g['relations']))
            same += ok
            if not ok:
                differing.append(r['id'])
    print('%s: released %d documents | identical (sentences, entity set with first sentence, relation set) %d | missing %d | differing %d'
          % (name, n, same, len(missing), len(differing)))
    return {'corpus': name, 'released': n, 'identical': same, 'missing': missing[:10], 'differing': differing[:10],
            'regenerated_documents': len(docs)}


res = [compare('CONCORD', 'data/synth_civilian/documents.jsonl', 'data/synth_civilian/gold.jsonl',
               ['data/CONCORD/civ_induction.jsonl', 'data/CONCORD/civ_heldout.jsonl', 'data/CONCORD/civ_pool.jsonl']),
       compare('CONCORD-EN', 'data/synth_en/documents_en.jsonl', 'data/synth_en/gold_en.jsonl',
               ['data/CONCORD/civ_en_induction.jsonl', 'data/CONCORD/civ_en_heldout.jsonl'])]
ok = all(r['identical'] == r['released'] for r in res)
print('CORPUS COMPARISON %s' % ('PASS' if ok else 'FAIL'))
sys.exit(0 if ok else 1)
