# -*- coding: utf-8 -*-
"""稳定性条款评估（R18 / A1′；预注册 STABILITY_PREREG.md，sha256 4cc12b45…）。
只用已发布操作数，零 GPU、零新标注。条款 (vi)：任一可评操作数 |边际|/SE ≤ 2 → sample-dependent，不发证书。
评估范围（预注册 §3）：
  · 选择集 14 臂：runs/r16/A1_SELECTION_SE.json（strict 对 0.85 的边际 / 自助 SE）
  · E9 14 臂：runs/E9/E9_OPERANDS.json 各行 borderline.margins / borderline.se（η、strict、guard）
  · V18 批次 A、B：runs/V18/V18_OPERANDS.json 的 strict（主读数 SE = 记录的 95% bootstrap 区间半宽 / 1.96；
    敏感性读数 = 逐文档 SD/√n，取自 runs/r18/V18_POOLED.json；预注册写的是“由逐文档读数算”，见 STABILITY_DEVIATIONS.md D1）
  · run 11：runs/real_gold/screening/V17_VERDICT.json 的门读数（SE = SD/√k）
原判定（预注册 §4）：选择集取 runs/CONCORD/CIV_ACCEPTANCE.json 的 pass_revised；E9 取 runs/E9/E9_VERDICT.json 的 prospective；
  V18 取 cmp_R_vs_U / cmp_F_r_vs_F_u 的 all_pass，未修复臂按地板判。原判定 CERTIFY 且 sample_dependent → withheld；原判定 reject → reject。
第 2 版（2026-12-08，发布前修正；首版输出留档 STABILITY_first_run.json，首版脚本留档 stability_eval_v1.py.txt，
偏离见 STABILITY_DEVIATIONS.md）：补原判定 / withheld 字段、汇总里的 withheld 数与三份已发证书的比值，V18 臂名改为显式名；
默认的发布包根路径改为仓库根目录（本文件位于 <仓库根>/runs/r18/，在发布包内可直接运行；读数不变）。
用法：CARA_RELEASE=<发布包根> python stability_eval.py --prereg-sha <sha> [--write]     （未设 CARA_RELEASE 时取仓库根目录）
输出：STABILITY.json（--write）。"""
import io, os, sys, json, hashlib, argparse, datetime, math
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REL = os.environ.get('CARA_RELEASE') or os.path.abspath(os.path.join(HERE, '..', '..'))
K = 2.0
FLOOR = 0.85
ap = argparse.ArgumentParser()
ap.add_argument('--prereg-sha', required=True)
ap.add_argument('--write', action='store_true')
a = ap.parse_args()
assert hashlib.sha256(open(os.path.join(HERE, 'STABILITY_PREREG.md'), 'rb').read()).hexdigest() == a.prereg_sha, 'prereg sha mismatch'


def J(*rel):
    return json.load(open(os.path.join(REL, *rel), encoding='utf-8'))


def ratio(margin, se):
    return abs(margin) / se if se else None


def stab(r):
    return 'stable' if r is not None and r > K else 'sample_dependent'


def under_vi(verdict, stability):
    """原判定叠加稳定性：reject 不变；CERTIFY 且 sample-dependent → withheld（不发证书）。"""
    if verdict != 'CERTIFY':
        return 'reject'
    return 'CERTIFY' if stability == 'stable' else 'withheld'


rec = {'record': 'STABILITY', 'created': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
       'prereg_sha256': a.prereg_sha, 'k': K,
       'clause': "(vi) Stability. A verdict is issued only where every acceptance operand's margin to its threshold exceeds twice that operand's bootstrap standard error; within that band the verdict is recorded as sample-dependent and no certificate is issued.",
       'note': 'post hoc evaluation on released operands; the clause was added on 2026-12-08 after the readings and changes no issued certificate; '
               'original verdicts: selection set from runs/CONCORD/CIV_ACCEPTANCE.json (pass_revised), E9 from runs/E9/E9_VERDICT.json (prospective), '
               'V18 from V18_OPERANDS.json (cmp_*.all_pass, unrepaired arms by the floor), run 11 from V17_VERDICT.json',
       'samples': {}}

# ---------- 1. selection set (A1): operand (ii), strict against the 0.85 floor ----------
a1 = J('runs', 'r16', 'A1_SELECTION_SE.json')
held = J('runs', 'CONCORD', 'CIV_ACCEPTANCE.json')['arms']['heldout']
ACC_NAME = {'fused': 'deployable', 'd0': 'proto'}      # A1 record name -> acceptance record name
sel = {}
for arm, v in a1['arms'].items():
    r = ratio(v['margin_to_floor_085'], v['se'])
    verdict = 'CERTIFY' if held[ACC_NAME.get(arm, arm)]['pass_revised'] else 'reject'
    s = stab(r)
    sel[arm] = {'strict': v['printed_strict'], 'operand': 'ii_strict', 'threshold': FLOOR, 'margin_ii': v['margin_to_floor_085'],
                'se_ii': v['se'], 'ratio_ii': round(r, 4), 'verdict_original': verdict, 'stability': s, 'verdict_under_vi': under_vi(verdict, s)}
rec['samples']['selection_set'] = {'source': 'runs/r16/A1_SELECTION_SE.json', 'operands_evaluated': ['ii_strict'], 'arms': sel}

# ---------- 2. E9: operands (i) eta, (ii) strict, (iv) guard ----------
e9 = J('runs', 'E9', 'E9_OPERANDS.json')
e9v = J('runs', 'E9', 'E9_VERDICT.json')['per_row_agreement']
TH = {'i_eta': 0.5, 'ii_strict': FLOOR, 'iv_guard': 0.7}
e9r = {}
for key, row in e9['rows'].items():
    mg, se = row['borderline']['margins'], row['borderline']['se']
    reading = {'i_eta': row['cmp'].get('i'), 'ii_strict': row['prospective']['strict'], 'iv_guard': row['prospective'].get('guard')}
    ops, worst = {}, None
    for op in ('i_eta', 'ii_strict', 'iv_guard'):
        if op not in mg:
            continue
        if not se.get(op):
            ops[op] = {'reading': reading[op], 'threshold': TH[op], 'margin': mg[op], 'se': se.get(op), 'ratio': None, 'evaluated': False,
                       'reason': 'no standard error in the record (unrepaired arm: no residual ratio)'}
            continue
        rt = ratio(mg[op], se[op])
        ops[op] = {'reading': reading[op], 'threshold': TH[op], 'margin': mg[op], 'se': se[op], 'ratio': round(rt, 4), 'evaluated': True}
        if worst is None or rt < worst:
            worst = rt
    verdict = e9v[key]['prospective']
    s = stab(worst)
    e9r[key] = {'prospective_strict': row['prospective']['strict'], 'operands': ops, 'min_ratio': round(worst, 4) if worst is not None else None,
                'borderline_prereg': row['borderline']['borderline'], 'verdict_original': verdict, 'stability': s, 'verdict_under_vi': under_vi(verdict, s)}
rec['samples']['e9'] = {'source': 'runs/E9/E9_OPERANDS.json + runs/E9/E9_VERDICT.json', 'operands_evaluated': ['i_eta', 'ii_strict', 'iv_guard'], 'arms': e9r}

# ---------- 3. V18 batches A, B: operand (ii), strict against the floor ----------
v18 = J('runs', 'V18', 'V18_OPERANDS.json')
pooled_sd = {}
for cand in (os.path.join(REL, 'runs', 'r18', 'V18_POOLED.json'), os.path.join(HERE, 'V18_POOLED.json'),
             os.path.join(HERE, '..', 'V18_POOLED', 'V18_POOLED.json')):
    if os.path.exists(cand):
        po = json.load(open(cand, encoding='utf-8'))
        pooled_sd = {(t, arm): st['sd'] for t, b in po['batches'].items() for arm, st in b.items() if isinstance(st, dict) and 'sd' in st}
        print('per-document SD from', cand)
        break
if not pooled_sd:
    print('warning: per-document SD not available; sensitivity ratios omitted')   # 敏感性读数缺失不终止评估；主读数不依赖它
v18r = {}
for tag in ('A', 'B'):
    b = v18['batches'][tag]
    n = b['n_docs']
    for name, arm, sd_arm, passed in (('unrevised', b['U'], 'U_unrevised', None), ('final_configuration', b['R'], 'R_final', b['cmp_R_vs_U']['all_pass']),
                                      ('deployable_fused', b['F_r'], 'F_r_fused_final', b['cmp_F_r_vs_F_u']['all_pass']),
                                      ('unrevised_fused', b['F_u'], 'F_u_fused_unrevised', None)):
        if arm is None or not isinstance(arm, dict) or 'strict' not in arm or arm.get('lo') is None:
            v18r['%s:%s' % (tag, name)] = {'stability': 'not_evaluated', 'reason': 'no interval in the record'}
            continue
        se = (arm['hi'] - arm['lo']) / (2 * 1.959964)
        mg = arm['strict'] - FLOOR
        rt = ratio(mg, se)
        verdict = 'CERTIFY' if (passed if passed is not None else arm['strict'] >= FLOOR) else 'reject'
        s = stab(rt)
        row = {'strict': arm['strict'], 'operand': 'ii_strict', 'threshold': FLOOR, 'n_docs': n, 'margin_ii': round(mg, 4),
               'se_ii_derived': round(se, 6), 'ratio_ii': round(rt, 3), 'se_source': 'derived: half-width of the recorded 95% bootstrap interval over 1.96',
               'verdict_original': verdict, 'stability': s, 'verdict_under_vi': under_vi(verdict, s)}
        if (tag, sd_arm) in pooled_sd:
            se_doc = pooled_sd[(tag, sd_arm)] / math.sqrt(n)
            row['se_ii_per_document'] = round(se_doc, 6)
            row['ratio_ii_per_document'] = round(ratio(mg, se_doc), 3)
        v18r['%s:%s' % (tag, name)] = row
rec['samples']['v18'] = {'source': 'runs/V18/V18_OPERANDS.json', 'operands_evaluated': ['ii_strict (SE derived from the recorded 95% interval)'], 'arms': v18r}

# ---------- 4. run 11 gate: operand (v), gate mean against the floor ----------
v17 = J('runs', 'real_gold', 'screening', 'V17_VERDICT.json')
g = v17['gate']
se11 = g['sd'] / math.sqrt(g['k'])
rt11 = ratio(g['mean'] - g['floor'], se11)
assert v17['certificate_issued'] is True and v17['verdict'] == 'CERTIFY' and g['cond_v_pass'] is True, 'run 11 record is not a certificate'
s11 = stab(rt11)
rec['samples']['run11_gate'] = {'source': 'runs/real_gold/screening/V17_VERDICT.json', 'operand': 'v_gate_mean', 'threshold': g['floor'],
                                'mean': g['mean'], 'sd': g['sd'], 'k': g['k'], 'se': round(se11, 6), 'margin': round(g['mean'] - g['floor'], 4),
                                'ratio': round(rt11, 3), 'verdict_original': 'CERTIFY', 'stability': s11, 'verdict_under_vi': under_vi('CERTIFY', s11)}

# ---------- summary (pre-registration §4) ----------
summ = {}
for sname, s in rec['samples'].items():
    if 'arms' in s:
        st = {k: v['stability'] for k, v in s['arms'].items()}
        summ[sname] = {'n': len(st), 'stable': sum(1 for x in st.values() if x == 'stable'),
                       'sample_dependent': sorted(k for k, x in st.items() if x == 'sample_dependent'),
                       'not_evaluated': sorted(k for k, x in st.items() if x == 'not_evaluated'),
                       'withheld': sorted(k for k, v in s['arms'].items() if v.get('verdict_under_vi') == 'withheld'),
                       'verdicts_changed': sorted(k for k, v in s['arms'].items() if v.get('verdict_under_vi') != v.get('verdict_original'))}
summ['run11_gate'] = rec['samples']['run11_gate']['stability']
summ['withheld_total'] = sum(len(summ[s]['withheld']) for s in ('selection_set', 'e9', 'v18'))
summ['issued_certificates'] = {
    'v18_batch_A_final_configuration': v18r['A:final_configuration']['ratio_ii'],
    'v18_batch_A_deployable_configuration': v18r['A:deployable_fused']['ratio_ii'],
    'run11_gate': rec['samples']['run11_gate']['ratio']}
summ['issued_certificates_stable'] = all(x > K for x in summ['issued_certificates'].values())
rec['summary'] = summ
print(json.dumps(summ, ensure_ascii=False, indent=1))
for sname in ('selection_set', 'e9', 'v18'):
    print('---', sname)
    for k, v in rec['samples'][sname]['arms'].items():
        if 'min_ratio' in v:
            print('   %-18s min|margin|/SE = %6s  %-16s %s -> %s  %s' % (k, v['min_ratio'], v['stability'], v['verdict_original'], v['verdict_under_vi'],
                                                                      {o: x['ratio'] for o, x in v['operands'].items()}))
        elif 'ratio_ii' in v:
            print('   %-28s |margin|/SE = %6s  %-16s %s -> %s%s' % (k, v['ratio_ii'], v['stability'], v['verdict_original'], v['verdict_under_vi'],
                                                                 '  (per-document SE: %s)' % v['ratio_ii_per_document'] if 'ratio_ii_per_document' in v else ''))
        else:
            print('   %-18s %s' % (k, v))
print('--- run11 gate:', rec['samples']['run11_gate'])
if a.write:
    io.open(os.path.join(HERE, 'STABILITY.json'), 'w', encoding='utf-8', newline='\n').write(json.dumps(rec, ensure_ascii=False, indent=1) + '\n')
    print('written STABILITY.json')
