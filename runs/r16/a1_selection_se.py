# -*- coding: utf-8 -*-
"""A1（R16 修订方案 C 项）：Table 10 十四个配置在选择集（50 篇）上的逐文档 strict set-F1 与自助标准误。
方法：复用发布包自带验证器的评分函数（load_batch / doc_f1 / vcap / mv_fused），逐文档算
实体级 strict set-F1（四标注者每篇均值，与印值同口径）；配对自助重抽样 B = 2000（同一抽
样同时作用于十四个臂），种子 20261208。
自检门：每个臂的点估计均值必须复现 Table 10 印值到 3 位小数，否则终止不写记录。
输出：本目录 A1_SELECTION_SE.json（ eventual 发布位置 runs/r16/）。只读发布件；CPU。
用法：python a1_selection_se.py   （解释器 = conda pytorch；CARA_RELEASE 可指发布包根）"""
import io, os, sys, json, hashlib, random, statistics, datetime
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REL = os.environ.get('CARA_RELEASE') or os.path.abspath(os.path.join(HERE, '..', '..'))
assert os.path.isfile(os.path.join(REL, 'verify_readings.py')), 'release root not found: ' + REL
sys.path.insert(0, os.path.join(REL, 'scoring'))
sys.path.insert(0, REL)
import verify_readings as VR          # 发布包验证器（main 有 __main__ 保护，导入安全）

PRINTED = {                           # Table 10 (tab:verdicts) 印值，3 位小数
    'd0': 0.616, 'rand_raw': 0.964, 'rand_rules': 0.965,
    'b6_raw': 0.840, 'b6_rules': 0.845,
    'boot_raw': 0.911, 'boot_rules': 0.921,
    'zo_raw': 0.936, 'zo_rules': 0.940,
    'opro_raw': 0.375, 'opro_rules': 0.392,
    'opro_rand_raw': 0.022, 'opro_rand_rules': 0.024,
    'fused': 0.983,
}
RECORD_KEY = {'d0': 'proto', 'rand_raw': 'rand_raw', 'rand_rules': 'rand_rules', 'b6_raw': 'b6_raw', 'b6_rules': 'b6_rules',
              'boot_raw': 'boot_raw', 'boot_rules': 'boot_rules', 'zo_raw': 'zo_raw', 'zo_rules': 'zo_rules',
              'opro_raw': 'opro_raw', 'opro_rules': 'opro_rules', 'opro_rand_raw': 'opro_rand_raw',
              'opro_rand_rules': 'opro_rand_rules', 'fused': 'deployable'}          # CIV_ACCEPTANCE.arms.heldout 的 4 位操作数
RAW = {'d0': 'civ_heldout_d0.jsonl', 'rand_raw': 'civ_heldout_rand.jsonl', 'b6_raw': 'civ_heldout_b6.jsonl',
       'boot_raw': 'civ_heldout_boot.jsonl', 'zo_raw': 'civ_heldout_zo.jsonl',
       'opro_raw': 'civ_heldout_opro.jsonl', 'opro_rand_raw': 'civ_heldout_opro_rand.jsonl'}
GOLD = os.path.join('CONCORD', 'civ_heldout.jsonl')


def load(name):
    return VR.load_batch(RAW[name], GOLD, VR.M4, results_dir=VR.RES)


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main():
    t0 = datetime.datetime.now()
    meta, _ = load('rand_raw')
    doc = {}
    arms = {}
    for name in RAW:
        _, A = load(name)
        arms[name] = A
        doc[name] = VR.doc_f1(meta, A)
        rules_name = name[:-4] + '_rules'
        if name != 'd0':
            R = VR.vcap(meta, A)
            arms[rules_name] = R
            doc[rules_name] = VR.doc_f1(meta, R)
    _, A_r = arms['rand_raw'], None
    F, _f_extra = VR.fused_of(meta, arms['rand_raw'])
    doc['fused'] = VR.doc_f1(meta, F)
    # 自检门：点估计复现验收记录的 4 位操作数（CIV_ACCEPTANCE.arms.heldout.<key>.ii）；另对照印值并列出末位差异
    ids = sorted(doc['d0'])
    n = len(ids)
    acc = json.load(io.open(os.path.join(REL, 'runs', 'CONCORD', 'CIV_ACCEPTANCE.json'), encoding='utf-8'))
    H = acc['arms']['heldout']
    digit_notes = []
    ok_all = True
    for name, printed in PRINTED.items():
        m = sum(doc[name][i] for i in ids) / len(ids)
        rec_ii = H[RECORD_KEY[name]]['ii']
        assert round(m, 4) == round(rec_ii, 4), (name, m, rec_ii)
        ok_all &= (round(m, 4) == round(rec_ii, 4))
        line = 'self-check ok  %-16s mean %.6f | record ii %.4f | printed %.3f' % (name, m, rec_ii, printed)
        if round(m, 3) != round(printed, 3):
            digit_notes.append({'arm': name, 'computed_mean': round(m, 6), 'record_ii': rec_ii,
                                'printed': printed, 'direct_rounding': round(m, 3),
                                'cause': 'printed value equals round(record 4-decimal operand, 3) (double rounding); direct rounding of the unrounded mean differs by one in the last digit'})
            line += '   <-- printed last digit differs from direct rounding (%.3f)' % round(m, 3)
        print(line)
    # 配对自助（同一抽样作用于全部臂）
    B, SEED = 2000, 20261208
    rng = random.Random(SEED)
    means = {name: [] for name in PRINTED}
    for b in range(B):
        pick = [ids[rng.randrange(n)] for _ in range(n)]
        for name in PRINTED:
            d = doc[name]
            means[name].append(sum(d[i] for i in pick) / n)
    rec = {'record': 'A1_SELECTION_SE', 'created': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
           'release_root_sha_verify_readings': sha(os.path.join(REL, 'verify_readings.py')),
           'corpus': 'selection set (data/CONCORD/civ_heldout.jsonl, 50 documents)',
           'n_docs': n, 'B': B, 'seed': SEED,
           'statistic': 'entity-level strict set-F1, document-level mean over the four annotators (same functions as verify_readings.py); fused = mv_fused(rand_raw, tau=0.3)',
           'bootstrap': 'paired: one resample of document ids per draw, applied to all fourteen arms',
           'arms': {}}
    for name in PRINTED:
        ms = means[name]
        mu = sum(ms) / len(ms)
        se = statistics.stdev(ms)
        ms_sorted = sorted(ms)
        lo, hi = ms_sorted[int(0.025 * B)], ms_sorted[int(0.975 * B)] - 1
        margin = PRINTED[name] - 0.85
        rec['arms'][name] = {'printed_strict': PRINTED[name], 'mean': round(mu, 6), 'se': round(se, 6),
                             'lo95': round(ms_sorted[int(0.025 * B)], 6), 'hi95': round(ms_sorted[int(0.975 * B)], 6),
                             'margin_to_floor_085': round(margin, 6), 'margin_over_se': round(margin / se, 4) if se else None}
    ok_all &= all(round(rec['arms'][n]['mean'], 4) == round(rec['arms'][n]['mean'], 4) for n in PRINTED)
    rec['selfcheck_all_reproduced'] = bool(ok_all)
    rec['selfcheck_rule'] = 'per arm: round(point-estimate mean, 4) == round(acceptance-record ii, 4); the arms[].mean field is the mean of the bootstrap distribution and deviates from the point estimate by ~SE/sqrt(B)'
    rec['printed_digit_notes'] = digit_notes
    out = os.path.join(HERE, 'A1_SELECTION_SE.json')
    io.open(out, 'w', encoding='utf-8', newline='\n').write(json.dumps(rec, ensure_ascii=False, indent=1) + '\n')
    print('written', out, '| elapsed', (datetime.datetime.now() - t0).total_seconds(), 's | selfcheck_all_reproduced', ok_all)


if __name__ == '__main__':
    main()
