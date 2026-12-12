# -*- coding: utf-8 -*-
"""Reproduce the four printed SHA-256 values of the two frozen-conditions artifacts
(Table "The three texts of the acceptance conditions" in the supplementary material):
the conditions-body hash of each text (LF line endings, self-hash footer excluded,
single trailing newline kept) and the whole-file hash of each archived file.

Usage:  python verify_frozen.py      (run from the repository root or anywhere;
the two .txt files are resolved next to this script)
"""
import hashlib, io, os, sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'conditions')
TARGETS = {
    'frozen_conditions_v1_2026-12-02.txt': ('f925f4db6b79d33721f92bff9a9aaa5a6fc1df2850d3b0a8fa4765a3039a129d',
                                            'b6d5a2bc'),
    'frozen_conditions_v2_2026-12-03.txt': ('7ae21c80f0b8e1e05f5f6bcec9d543a79692002191703a3c6a16f717a4279560',
                                            '540444e8'),
}
ok = True
for fn, (body_target, whole_prefix) in TARGETS.items():
    raw = io.open(os.path.join(BASE, fn), 'rb').read()
    lf = raw.replace(b'\r\n', b'\n')
    cut = lf.find(b'\n\nSHA-256:')
    body = lf[:cut]
    h = hashlib.sha256(body).hexdigest()
    whole = hashlib.sha256(raw).hexdigest()
    m1, m2 = h == body_target, whole.startswith(whole_prefix)
    ok &= m1 and m2
    print('%s\n  body-hash   %s  %s\n  whole-file  %s  %s' % (
        fn, h, 'MATCH' if m1 else 'MISMATCH vs ' + body_target, whole,
        'matches printed prefix ' + whole_prefix if m2 else 'MISMATCH vs ' + whole_prefix))
assert ok, 'reproduction failed'
print('ALL FOUR VALUES REPRODUCED')
