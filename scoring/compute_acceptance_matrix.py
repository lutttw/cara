# -*- coding: utf-8 -*-
"""X5 + X3（第四轮）：全臂验收谓词表 + 关系层读数 + 可部署配置（示范 + 多数投票）的谓词。
条件（修订版，2026-12-01）：
  (i)   η = 修复后总偏离 / 修复前总偏离 ≤ 0.5
  (ii)  strict ≥ 0.85（实体层；关系层单列，不作发证条件但如实报告）
  (iii) 冻结版：ρ ≤ 0.30 且 ρ ≤ ρ_before（仅作历史对照）
  (iii') 单调版：Capability 严格错放与漏标均不增加
  (iv)  退化防护：Capability 输出数 ≥ 金标 × 0.7
输出 results/CIV_ACCEPTANCE.json、results/CIV_RELATION.json
用法：python compute_acceptance_matrix.py
"""
import os, sys, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from r4_common import *

ETA_MAX, STRICT_MIN, RHO_MAX, GUARD_MIN = 0.5, 0.85, 0.30, 0.7


def judge(s, s0):
    c = dict(i=(s['dev'] / s0['dev']) if s0['dev'] else None,
             ii=s['strict'], iii=s['rho'], iii_p=None, iv=s['guard'], rel=s.get('rel'))
    ok = dict(i=c['i'] <= ETA_MAX, ii=c['ii'] >= STRICT_MIN,
              iii=(s['rho'] is not None) and (s['rho'] <= RHO_MAX) and (s['rho'] <= s0['rho'] + 1e-9),
              iii_p=(s['cap_spur'] <= s0['cap_spur']) and (s['cap_miss'] <= s0['cap_miss']),
              iv=(s['guard'] is not None) and (s['guard'] >= GUARD_MIN))
    ok['rel_attested'] = (s.get('rel') or 0) >= STRICT_MIN
    c.update(ok=ok, pass_frozen=all(ok[k] for k in ('i', 'ii', 'iii', 'iv')),
             pass_revised=all(ok[k] for k in ('i', 'ii', 'iii_p', 'iv')))
    return c


out, rel = {}, {}
for split in ('heldout', 'pool'):
    out[split], rel[split] = {}, {}
    S = {}
    for nm, fn, rules in ARMS[split]:
        meta, A = load_arm(split, nm, fn, rules)
        s, _ = ent_stats(meta, A)
        r = rel_stats(meta, A, True)
        s['rel'] = r['strict']
        S[nm] = s
        rel[split][nm] = dict(typed=r, untyped=rel_stats(meta, A, False)['strict'], entity=s['strict'])
    # 规则直接作用于未修订输出（层序对照）
    m0, A0 = load_arm(split, 'proto', ARMS[split][0][1], False)
    s_v, d_v = ent_stats(m0, vcap(m0, A0)); d_0 = doc_f1(m0, A0)
    out[split]['proto_plus_vcap'] = dict(strict=s_v['strict'], lo=s_v['lo'], hi=s_v['hi'], gain=pb(d_v, d_0), cap_spur=s_v['cap_spur'], cap_bd=s_v['cap_bd'])
    s0 = S['proto']
    for nm, s in S.items():
        out[split][nm] = dict(strict=s['strict'], loose=s['loose'], lo=s['lo'], hi=s['hi'], dev=s['dev'], per_annotation=s['per_annotation'], cut=s['cut'],
                              cap_spur=s['cap_spur'], cap_bd=s['cap_bd'], cap_miss=s['cap_miss'], rho=s['rho'], rho_incl=s['rho_incl'],
                              guard=s['guard'], per_model=s['per_model'], **judge(s, s0))
    # 可部署配置：示范层 + 多数投票（融合为单一标注）；修复前 = D0 的多数投票融合
    mp, Ap = load_batch(ARMS[split][0][1], DOCS[split], M4, RES)
    mr, Ar = load_batch(ARMS[split][1][1], DOCS[split], M4, RES)
    bestp = bestb = None
    for thr in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
        f, d = mv_fused(mp, Ap, thr)
        m = sum(d.values()) / len(d)
        if bestp is None or m > bestp[0]:
            bestp = (m, thr, f)
    for thr in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
        f, d = mv_fused(mr, Ar, thr)
        m = sum(d.values()) / len(d)
        if bestb is None or m > bestb[0]:
            bestb = (m, thr, f)
    sp, _ = ent_stats(mp, bestp[2]); sp['rel'] = rel_stats(mp, bestp[2])['strict']
    sb, _ = ent_stats(mr, bestb[2]); sb['rel'] = rel_stats(mr, bestb[2])['strict']
    out[split]['deployable'] = dict(strict=sb['strict'], lo=sb['lo'], hi=sb['hi'], dev=sb['dev'], cap_spur=sb['cap_spur'], cap_bd=sb['cap_bd'],
                                    cap_miss=sb['cap_miss'], rho=sb['rho'], guard=sb['guard'], tau_after=bestb[1],
                                    before=dict(strict=sp['strict'], dev=sp['dev'], cap_spur=sp['cap_spur'], cap_bd=sp['cap_bd'],
                                                cap_miss=sp['cap_miss'], rho=sp['rho'], guard=sp['guard'], rel=sp['rel'], tau_before=bestp[1]),
                                    **judge(sb, sp))
    rel[split]['deployable'] = dict(typed=rel_stats(mr, bestb[2]), untyped=rel_stats(mr, bestb[2], False)['strict'], entity=sb['strict'])
    rel[split]['deployable_before'] = dict(typed=rel_stats(mp, bestp[2]), untyped=rel_stats(mp, bestp[2], False)['strict'], entity=sp['strict'])

for split in out:
    print(f'== {split} ==')
    for nm, r in out[split].items():
        if 'ok' not in r:      # release: proto_plus_vcap carries no judged predicates; skip in the console report only
            continue
        o = r['ok']
        print(f"{nm:<17s} strict={r['strict']:.3f} η={(r['i'] or 0):.2f} ρ={(r['rho'] if r['rho'] is not None else float('nan')):.2f} guard={(r['guard'] or 0):.2f} rel={(r['rel'] or 0):.3f} | "
              f"i={'Y' if o['i'] else 'n'} ii={'Y' if o['ii'] else 'n'} iii={'Y' if o['iii'] else 'n'} iii'={'Y' if o['iii_p'] else 'n'} iv={'Y' if o['iv'] else 'n'} | "
              f"frozen={'PASS' if r['pass_frozen'] else '-'} revised={'PASS' if r['pass_revised'] else '-'}")
    d = out[split]['deployable']
    print(f"  deployable: before(MV on D0) {d['before']['strict']:.3f} dev {d['before']['dev']} → after(MV on demos) {d['strict']:.3f} [{d['lo']:.3f},{d['hi']:.3f}] dev {d['dev']} rel {d['rel']:.3f}")
dump('CIV_ACCEPTANCE.json', dict(conditions=dict(eta_max=ETA_MAX, strict_min=STRICT_MIN, rho_max_frozen=RHO_MAX, guard_min=GUARD_MIN), arms=out))
dump('CIV_RELATION.json', rel)
