2026-12-09T14:47:06+08:00
GPU freed (274 MiB) - starting ND1 runbook from step 1 (main session)
2026-12-09T14:47:27+08:00
CPU gates passed: formal gate/selfcheck, sandbox gate/selfcheck, selftest, pools+guideline+rules ready
2026-12-09T14:47:35+08:00
GPU sandbox starting (6 calls, qwen2.5-7b, draft domain)
2026-12-09T14:48:04+08:00
fixed missing annotations dir in cmd_sandbox; rerunning GPU sandbox
2026-12-09T14:50:41+08:00
sandbox PASSED (6 calls, 0 parse fail, 0 trunc); prereg finalized and pinned
2026-12-09T14:50:41+08:00
formal pools demo+dev generated
2026-12-09T14:51:21+08:00
POST-PIN FIX: dedupe_report canonical key -> joined sentences (released shards carry sentences only); pipeline rebuilt, prereg hash unchanged, re-pinned; formal pools demo+dev generated
2026-12-09T14:51:35+08:00
dev annotation A0+A1 launched (50 docs x 4 models x 2 arms, ~3.3 GPU-h, background)
A0 exit 0
A1 exit 1
2026-12-09T16:20:20+08:00
formal build-guideline + derive-rules (ordering slip vs A1 start, no readings involved) + anchor items built
2026-12-09T16:20:32+08:00
A1 dev annotation relaunched (GPU) after formal build-guideline/derive-rules; anchor judge launched in parallel (API)
2026-12-09T16:24:37+08:00
anchor judge done: 294/294, 0 unparseable; served models ds:deepseek-flash / glm:glm-5.3-flash (routing change, recorded); injection precondition MET (D1 0.975, D3 1.00 >= 0.90); ctrl 0.056; kappa gold 0.495
A1 exit 0
2026-12-09T18:02:06+08:00
A1 done (200 rows, 0 parse fail); derive DONE - DEV READINGS EXIST
2026-12-09T18:26:51+08:00
AUTHOR SIGNED the convention statement (chat instruction, assistant-filled, provenance noted in the statement); freeze DONE; formal cert pool generated (50 docs, post-freeze)
2026-12-09T18:35:05+08:00
CERT batch annotation launched (A0+A1 arms x 50 docs x 4 models, ~1.5 GPU-h)
cert A0 exit 1
cert A1 exit 1
2026-12-09T18:37:00+08:00
CERT batch annotation relaunched (check_cert same-second guard fixed + errata route)
cert A0 exit 0
cert A1 exit 0
2026-12-09T21:34:27+08:00
CERT BATCH DONE; VERDICT = CERTIFY (A2 all six conditions pass; cert strict 0.9620 LB 0.9534 M/SE 48.9; A1 0.9586 also passes); pipeline errata disclosed in verdict
