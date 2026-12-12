# -*- coding: utf-8 -*-
r"""runs/r25 (added in revision). The exact (Clopper-Pearson) 95% interval of the real-gold gate
program's pass proportion, 1 pass in 8 gate exercises (Section 3.4 of the article; the nine
pre-registered exercises of Section S7.1 are runs 2-6, 8, 9, 10, of which run 8 passed under its
declared category-unit rule). Run from anywhere:  python gate_pass_rate_interval.py
Writes runs/r25/PASS_RATE_INTERVAL.json next to this script."""
import json, os, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from scipy.stats import beta

k, n = 1, 8
lo = float(beta.ppf(0.025, k, n - k + 1))
hi = float(beta.ppf(0.975, k + 1, n - k))
out = {'record': 'PASS_RATE_INTERVAL', 'passes': k, 'exercises': n,
       'definition': 'gate exercises = the pre-registered runs of the real-gold program that read the '
                     'calibration gate (runs 2-6, 8, 9, 10; the screening probe run 7 and the certificate '
                     'run 11 are not gate exercises)',
       'method': 'exact Clopper-Pearson interval, scipy.stats.beta quantiles at 0.025 / 0.975',
       'scipy_version': __import__('importlib.metadata', fromlist=['version']).version('scipy'),
       'interval': [lo, hi]}
d = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(d, 'PASS_RATE_INTERVAL.json')
json.dump(out, open(p, 'w', encoding='utf-8'), indent=1)
print('written', p, '| 1/8 = %.4f, exact 95%% interval [%.6f, %.6f]' % (k / n, lo, hi))
