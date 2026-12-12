# -*- coding: utf-8 -*-
"""X1：冻结条件集（2026-11-29 分析计划：η ≤ 0.5、strict ≥ 0.85、方向份额 ρ ≤ 0.30 且不升、guard ≥ 0.7；(v) 在合成参照上不适用）
在新鲜参照上的判定 —— 完全由已发布操作数派生，无新标注、无新调用。
自检：同一谓词在选择集操作数上必须逐臂复现 CIV_ACCEPTANCE.json 的 pass_frozen。
输入（发布件，只读当数据读）：runs/CONCORD/CIV_ACCEPTANCE.json、runs/E9/E9_OPERANDS.json、runs/V18/V18_OPERANDS.json。
输出：X1_FROZENSET_DERIVED.json（同目录）。用法：python x1_frozen_derive.py"""
import io, json, os, sys, hashlib, datetime
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REL = os.environ.get('CARA_RELEASE') or os.path.abspath(os.path.join(HERE, '..', '..'))   # 包根：环境变量，或“本脚本位于 <包根>/runs/r15/”
assert os.path.isfile(os.path.join(REL, 'runs', 'CONCORD', 'CIV_ACCEPTANCE.json')), 'release root not found: set CARA_RELEASE'
rd = lambda rel: io.open(os.path.join(REL, *rel.split('/')), 'rb').read()
sha = lambda b: hashlib.sha256(b).hexdigest()
acc = json.loads(rd('runs/CONCORD/CIV_ACCEPTANCE.json'))
e9 = json.loads(rd('runs/E9/E9_OPERANDS.json'))
v18 = json.loads(rd('runs/V18/V18_OPERANDS.json'))
C = acc['conditions']
RHO_MAX = C['rho_max_frozen']
# E9 行键 → CIV_ACCEPTANCE.heldout 臂键 → 论文配置名（Table 10 / S52 的行名）
MAP = [('d0', 'proto', 'Unrevised (D0)'), ('gold_demo', 'rand_raw', 'Gold demos'), ('gold_demo_rule', 'rand_rules', 'Gold demos + rule (final)'),
       ('handwritten', 'b6_raw', 'Hand-written examples'), ('handwritten_rule', 'b6_rules', 'Hand-written examples + rule'),
       ('bootstrap', 'boot_raw', 'Bootstrap outputs'), ('bootstrap_rule', 'boot_rules', 'Bootstrap outputs + rule'),
       ('mindemo', 'zo_raw', 'Min-overlap demos'), ('mindemo_rule', 'zo_rules', 'Min-overlap demos + rule'),
       ('opro', 'opro_raw', 'Iterated spec.'), ('opro_rule', 'opro_rules', 'Iterated spec. + rule'),
       ('opro_rand', 'opro_rand_raw', 'Spec. + demos'), ('opro_rand_rule', 'opro_rand_rules', 'Spec. + demos + rule')]


def frozen(rho, rho_before, eta, strict, guard):
    """返回 (verdict, detail)。ρ 不可求值（分子分母皆为零，发布评分代码记 None）时，按发布验收记录（CIV_ACCEPTANCE.json 可交付臂：
    ok.iii = False）的约定，条件 (iii) 记为不满足、判决为拒，并在 detail 里标 iii_undefined。"""
    d = {'i': eta is not None and eta <= C['eta_max'], 'ii': strict is not None and strict >= C['strict_min'],
         'iv': guard is not None and guard >= C['guard_min'], 'iii_undefined': rho is None}
    if rho is None:
        d['iii'] = None
        return 'reject', d
    d['iii'] = rho <= RHO_MAX and (rho_before is None or rho <= rho_before)
    return ('CERTIFY' if all(d[k] for k in ('i', 'ii', 'iii', 'iv')) else 'reject'), d


def rho_of(d):
    """方向份额直接由计数算出：cap_spur / (cap_spur + cap_miss)；分母为零时与发布评分代码一致记 None。
    与记录里存储的四位值核对（容差 0.00005），核对不上即中止。"""
    cs, cm = d.get('cap_spur'), d.get('cap_miss')
    if cs is None or cm is None:
        return d.get('rho')
    if cs + cm == 0:
        assert d.get('rho') is None, ('stored rho for a zero denominator', d.get('rho'))
        return None
    v = cs / (cs + cm)
    assert d.get('rho') is None or abs(round(v, 4) - d['rho']) < 1e-9, ('stored rho differs from the counts', d.get('rho'), v)
    return v


rows, selfcheck_ok, selfcheck_bad = [], 0, []
H = acc['arms']['heldout']
proto_rho = rho_of(H['proto'])
for ek, ak, name in MAP:
    a = H[ak]
    v_sel, d_sel = frozen(rho_of(a), proto_rho, a['i'], a['ii'], a['iv'])
    printed = 'CERTIFY' if a['pass_frozen'] else 'reject'
    if v_sel == printed:
        selfcheck_ok += 1
    else:
        selfcheck_bad.append((name, v_sel, printed))
    r = e9['rows'][ek]
    before = e9['rows']['d0']['prospective']
    v_e9, d_e9 = frozen(rho_of(r['prospective']), rho_of(before), r['cmp']['i'], r['cmp']['ii'], r['cmp']['iv'])
    v_e9_retro, _ = frozen(rho_of(r['retro']), rho_of(e9['rows']['d0']['retro']), (r['retro']['dev'] / e9['rows']['d0']['retro']['dev']) if e9['rows']['d0']['retro']['dev'] else None, r['retro']['strict'], r['retro']['guard'])
    rows.append({'config': name, 'e9_key': ek, 'acc_key': ak,
                 'selection': {'rho': rho_of(a), 'rho_before': proto_rho if ek != 'd0' else None, 'cap_spur': a['cap_spur'], 'cap_miss': a['cap_miss'], 'frozen': v_sel, 'printed_frozen': printed},
                 'e9_prospective': {'rho': rho_of(r['prospective']), 'rho_before': rho_of(before), 'cap_spur': r['prospective']['cap_spur'], 'cap_miss': r['prospective']['cap_miss'],
                                    'frozen': v_e9, 'conditions': {k: d_e9[k] for k in ('i', 'ii', 'iii', 'iv')}, 'revised_verdict_as_released': None},
                 'e9_retro_recheck': v_e9_retro})
dep = H['deployable']
v_dep_sel, _ = frozen(rho_of(dep), proto_rho, dep['i'], dep['ii'], dep['iv'])
dep_printed = 'CERTIFY' if dep['pass_frozen'] else 'reject'
if v_dep_sel == dep_printed:
    selfcheck_ok += 1
else:
    selfcheck_bad.append(('Deployable (fused)', v_dep_sel, dep_printed))
v18rows = []
for b in ('A', 'B'):
    x = v18['batches'][b]
    c = x['cmp_R_vs_U']
    v, d = frozen(rho_of(x['R']), rho_of(x['U']), c['i'], c['ii'], c['iv'])
    cf = x['cmp_F_r_vs_F_u']
    vf, df = frozen(rho_of(x['F_r']), rho_of(x['F_u']), cf['i'], cf['ii'], cf['iv'])
    v18rows.append({'batch': b, 'final': {'rho': rho_of(x['R']), 'rho_before': rho_of(x['U']), 'cap_spur': x['R']['cap_spur'], 'cap_miss': x['R']['cap_miss'], 'frozen': v, 'conditions': {k: d[k] for k in ('i', 'ii', 'iii', 'iv')}},
                    'deployable_fused': {'rho': rho_of(x['F_r']), 'cap_spur': x['F_r']['cap_spur'], 'cap_miss': x['F_r']['cap_miss'], 'frozen': vf, 'conditions': {k: df[k] for k in ('i', 'ii', 'iii', 'iv')}}})
n_cert_sel = sum(1 for r in rows if r['selection']['frozen'] == 'CERTIFY')
n_cert_e9 = sum(1 for r in rows if r['e9_prospective']['frozen'] == 'CERTIFY')
flips = [{'config': r['config'], 'selection': r['selection']['frozen'], 'e9': r['e9_prospective']['frozen']} for r in rows if r['selection']['frozen'] != r['e9_prospective']['frozen']]
final = next(r for r in rows if r['e9_key'] == 'gold_demo_rule')
out = {
    'run': 'X1', 'generated_at': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    'purpose': 'Verdicts of the 2026-11-29 analysis-plan condition set (direction-share condition iii) on fresh references, derived from released operands; no new annotation.',
    'predicate': {'i': 'residual ratio <= %s' % C['eta_max'], 'ii': 'strict set-F1 >= %s' % C['strict_min'], 'iii': 'direction share rho = cap_spur/(cap_spur+cap_miss) <= %s and not above the unrevised configuration on the same sample; when rho is undefined (zero denominator, None in the released scorer) the condition is not satisfied, as in the released acceptance record (deployable arm: ok.iii = False)' % RHO_MAX, 'iv': 'guard >= %s' % C['guard_min'], 'v': 'not applicable on synthetic references'},
    'inputs_sha256': {k: sha(rd(k)) for k in ('runs/CONCORD/CIV_ACCEPTANCE.json', 'runs/E9/E9_OPERANDS.json', 'runs/V18/V18_OPERANDS.json')},
    'self_check_selection_frozen_reproduced': {'ok': selfcheck_ok, 'of': len(MAP) + 1, 'mismatches': selfcheck_bad},
    'rows': rows,
    'deployable_selection': {'rho': rho_of(dep), 'rho_undefined': rho_of(dep) is None, 'cap_spur': dep['cap_spur'], 'cap_miss': dep['cap_miss'], 'frozen': v_dep_sel, 'printed_frozen': dep_printed},
    'v18': v18rows,
    'summary': {
        'n_configurations': len(rows),
        'frozen_certified_selection_set': n_cert_sel, 'frozen_certified_selection_set_names': [r['config'] for r in rows if r['selection']['frozen'] == 'CERTIFY'],
        'frozen_certified_e9_fresh': n_cert_e9, 'frozen_certified_e9_names': [r['config'] for r in rows if r['e9_prospective']['frozen'] == 'CERTIFY'],
        'verdict_changes_selection_to_e9': flips,
        'final_configuration': {'rho_selection': final['selection']['rho'], 'frozen_selection': final['selection']['frozen'],
                                'rho_v18_A': v18rows[0]['final']['rho'], 'frozen_v18_A': v18rows[0]['final']['frozen'],
                                'rho_v18_B': v18rows[1]['final']['rho'], 'frozen_v18_B': v18rows[1]['final']['frozen'],
                                'rho_e9': final['e9_prospective']['rho'], 'frozen_e9': final['e9_prospective']['frozen']},
        'deployable_fused_v18': [b['deployable_fused'] for b in v18rows],
    },
}
assert selfcheck_ok == len(MAP) + 1, selfcheck_bad
p = os.path.join(HERE, 'X1_FROZENSET_DERIVED.json')
json.dump(out, io.open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('self-check: selection-set frozen verdicts reproduced for %d/%d arms (13 configurations + deployable)' % (selfcheck_ok, len(MAP) + 1))
for r in rows:
    print('  %-30s rho sel %.4f -> %-7s | rho E9 %.4f -> %-7s %s' % (r['config'], r['selection']['rho'], r['selection']['frozen'], r['e9_prospective']['rho'], r['e9_prospective']['frozen'],
                                                              '' if r['selection']['frozen'] == r['e9_prospective']['frozen'] else '  <-- changes'))
print('deployable: rho sel %s (cap %s/%s) -> %s | V18 fused: %s' % (rho_of(dep), dep['cap_spur'], dep['cap_miss'], v_dep_sel, [(b['batch'], b['deployable_fused']['rho'], b['deployable_fused']['frozen']) for b in v18rows]))
for b in v18rows:
    print('V18 %s final: rho %s cap %s/%s -> %s %s' % (b['batch'], b['final']['rho'], b['final']['cap_spur'], b['final']['cap_miss'], b['final']['frozen'], b['final']['conditions']))
print('summary:', json.dumps(out['summary'], ensure_ascii=False)[:900])
print('written', p)
