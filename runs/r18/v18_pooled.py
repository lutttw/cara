# -*- coding: utf-8 -*-
"""V18 合并 100 篇读数（R18 / A2′）：由发布件 outputs/V18 的逐文档标注 + data/V18 文档 + 发布评分函数重算。
臂映射（V18_PREREG.md §：R = 指南 + 验证规则 vcap = 最终配置；F = 多数投票融合 τ=0.3；发布件 scoring/apply_validation_rule.py
  的表头：v18_{A,B}_R.jsonl -> v18_{A,B}_R_rules.jsonl 是“对 R 臂输出应用验证规则”）
  U = v18_{A,B}_U.jsonl（未修复）；R = v18_{A,B}_R_rules.jsonl（最终配置 = 指南 + 规则后臂，记录 V18_OPERANDS.R）
  F_r = mv_fused(R)；F_u = mv_fused(U)；v18_{A,B}_R.jsonl = 规则前臂（模型按指南示范自写的输出；记录里无对应操作数，不入稿）。
自检门：批次 A、B 的 U / R / F_u / F_r 须复现 runs/V18/V18_OPERANDS.json 的 strict（4 位），否则终止不写记录。
合并读数给未舍入均值、样本 SD、单侧 95% 下界（t）。配对差给文档级 bootstrap 95% CI（种子 20261208，B=2000）。
用法：CARA_RELEASE=<发布包根> python v18_pooled.py [--write]   （未设 CARA_RELEASE 时取仓库根目录；需要 numpy / scipy / scikit-learn，
      与 verify_readings.py 同一环境）"""
import io, os, sys, json, math, datetime, random
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REL = os.environ.get('CARA_RELEASE') or os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(REL, 'scoring'))
sys.path.insert(0, REL)
import verify_readings as VR
from analyze_c1 import norm
from eval_v2 import dedup, match_count, f1_of
from scipy import stats

A_docs, B_docs, ok = VR.v18_batches()
assert ok and len(A_docs) == 50 and len(B_docs) == 50, 'V18 batches do not rebuild to the manifest'


def load_out(fn):
    D = {}
    for l in open(os.path.join(REL, 'outputs', 'V18', fn), encoding='utf-8'):
        if l.strip():
            r = json.loads(l)
            D.setdefault(r['model'], {})[r['qid']] = r
    return D


def merge(*arms):
    out = {}
    for a in arms:
        for m, rows in a.items():
            out.setdefault(m, {}).update(rows)
    return out


def doc_f1(meta, A):
    o = {}
    for d in meta:
        q = d['id']
        g = dedup([(norm(e['text']), e['type']) for e in d['gold_entities']])
        fs = []
        for m in VR.M4:
            if q in A.get(m, {}):
                p = dedup([(norm(e['text']), e['type']) for e in A[m][q]['entities']])
                fs.append(f1_of(match_count(p, g, 'strict'), len(p), len(g)))
        if fs:
            o[q] = sum(fs) / len(fs)
    return o


def stats_of(per, docs):
    xs = [per[d['id']] for d in docs if d['id'] in per]
    n = len(xs)
    mu = sum(xs) / n
    sd = math.sqrt(sum((x - mu) ** 2 for x in xs) / (n - 1))
    tc = stats.t.ppf(0.95, n - 1)
    return {'n': n, 'mean': mu, 'sd': sd, 'lb95': mu - tc * sd / math.sqrt(n), 't_crit': tc}


A_U, A_R, A_Rr = load_out('v18_A_U.jsonl'), load_out('v18_A_R.jsonl'), load_out('v18_A_R_rules.jsonl')
B_U, B_R, B_Rr = load_out('v18_B_U.jsonl'), load_out('v18_B_R.jsonl'), load_out('v18_B_R_rules.jsonl')
V = json.load(open(os.path.join(REL, 'runs', 'V18', 'V18_OPERANDS.json'), encoding='utf-8'))
out = {}
for tag, docs, U, R, Rpre in (('A', A_docs, A_U, A_Rr, A_R), ('B', B_docs, B_U, B_Rr, B_R),
                            ('A+B', A_docs + B_docs, merge(A_U, B_U), merge(A_Rr, B_Rr), merge(A_R, B_R))):
    f_u, dFu = VR.mv_fused(docs, U, 0.3)
    f_r, dFr = VR.mv_fused(docs, R, 0.3)
    rec = {'U_unrevised': stats_of(doc_f1(docs, U), docs), 'R_final': stats_of(doc_f1(docs, R), docs),
           'F_u_fused_unrevised': stats_of(dFu, docs), 'F_r_fused_final': stats_of(dFr, docs),
           'R_pre_rule_reference_only': stats_of(doc_f1(docs, Rpre), docs)}
    rec['_per_doc'] = {'U': doc_f1(docs, U), 'R': doc_f1(docs, R), 'F_u': dFu, 'F_r': dFr}
    # 条件 (i) 残差比与 (iv) guard：用发布评分模块 r4_common.ent_stats（与操作数记录同函数）；
    # 批次 A / B 的 η 与 guard 须复现 V18_OPERANDS 的 cmp_R_vs_U / cmp_F_r_vs_F_u（4 位）
    from r4_common import ent_stats
    sU, sR, sFu, sFr = ent_stats(docs, U)[0], ent_stats(docs, R)[0], ent_stats(docs, f_u)[0], ent_stats(docs, f_r)[0]
    rec['operands'] = {'R_vs_U': {'eta': sR['dev'] / sU['dev'], 'guard': sR['guard'], 'cap_spur': sR['cap_spur'], 'cap_miss': sR['cap_miss'],
                                  'cap_spur_unrevised': sU['cap_spur'], 'cap_miss_unrevised': sU['cap_miss']},
                       'F_r_vs_F_u': {'eta': sFr['dev'] / sFu['dev'], 'guard': sFr['guard'], 'cap_spur': sFr['cap_spur'], 'cap_miss': sFr['cap_miss']}}
    out[tag] = rec
    if tag in ('A', 'B'):
        b = V['batches'][tag]
        for arm, ref in (('U_unrevised', b['U']), ('R_final', b['R']), ('F_u_fused_unrevised', b['F_u']), ('F_r_fused_final', b['F_r'])):
            assert ref is not None and round(rec[arm]['mean'], 4) == round(ref['strict'], 4), (tag, arm, rec[arm]['mean'], ref['strict'])
        assert round(rec['operands']['R_vs_U']['eta'], 4) == round(b['cmp_R_vs_U']['i'], 4), (tag, 'eta R', rec['operands']['R_vs_U']['eta'], b['cmp_R_vs_U']['i'])
        assert round(rec['operands']['F_r_vs_F_u']['eta'], 4) == round(b['cmp_F_r_vs_F_u']['i'], 4), (tag, 'eta F', rec['operands']['F_r_vs_F_u']['eta'], b['cmp_F_r_vs_F_u']['i'])
        assert round(rec['operands']['R_vs_U']['guard'], 4) == round(b['cmp_R_vs_U']['iv'], 4), (tag, 'guard R', rec['operands']['R_vs_U']['guard'], b['cmp_R_vs_U']['iv'])
    print('%-4s n=%3d | U %.6f (LB %.4f) | R %.6f (LB %.4f) | F_u %.6f | F_r %.6f (LB %.4f) | R pre-rule(ref) %.6f' % (
        tag, rec['U_unrevised']['n'], rec['U_unrevised']['mean'], rec['U_unrevised']['lb95'], rec['R_final']['mean'], rec['R_final']['lb95'],
        rec['F_u_fused_unrevised']['mean'], rec['F_r_fused_final']['mean'], rec['F_r_fused_final']['lb95'], rec['R_pre_rule_reference_only']['mean']))

P = out['A+B']
ids = [d['id'] for d in A_docs + B_docs]
rng = random.Random(20261208)


def paired(x, y, B=2000):
    diffs = [x[i] - y[i] for i in ids]
    mu = sum(diffs) / len(diffs)
    bs = []
    for _ in range(B):
        pick = [diffs[rng.randrange(len(diffs))] for _ in diffs]
        bs.append(sum(pick) / len(pick))
    bs.sort()
    return {'mean': mu, 'lo95': bs[int(0.025 * B)], 'hi95': bs[int(0.975 * B) - 1], 'B': B, 'seed': 20261208}


g_r = paired(P['_per_doc']['R'], P['_per_doc']['U'])
g_f = paired(P['_per_doc']['F_r'], P['_per_doc']['F_u'])
print('pooled paired gain R - U: %+.4f [%+.4f, %+.4f] | F_r - F_u: %+.4f [%+.4f, %+.4f]' % (
    g_r['mean'], g_r['lo95'], g_r['hi95'], g_f['mean'], g_f['lo95'], g_f['hi95']))
if '--write' in sys.argv:
    for t in out:
        out[t].pop('_per_doc', None)
    rec = {'record': 'V18_POOLED', 'created': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
           'note': 'readings of the V18 confirmation run on the certificate batch (A), the replication batch (B) and both pooled (100 documents); U = unrevised, R = final configuration (guideline + validation rule), F = majority-vote fusion at tau = 0.3; strict set-F1, four 7B-8B annotators, document-level mean; LB95 = one-sided 95% lower bound (t); recomputed from the released per-document outputs with the released scoring functions; batch readings reproduce runs/V18/V18_OPERANDS.json',
           'batches': out, 'paired_gain_pooled': {'R_minus_U': g_r, 'F_r_minus_F_u': g_f}}
    io.open(os.path.join(HERE, 'V18_POOLED.json'), 'w', encoding='utf-8', newline='\n').write(json.dumps(rec, ensure_ascii=False, indent=1) + '\n')
    print('written V18_POOLED.json')
