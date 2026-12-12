# -*- coding: utf-8 -*-
"""E1 训练：Qwen2.5-7B-Instruct + LoRA（预注册 §5；正式须 --prereg-sha）。试跑用 --pilot。
用法：python e1_train.py [--pilot] [--prereg-sha <sha>]   （解释器 = conda pytorch）"""
import io, os, sys, json, hashlib, random, datetime, argparse
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, 'E1_ACCESS_LOG.txt')
PREREG = os.path.join(HERE, 'E1_PREREG.md')
GUID = io.open(os.path.join(HERE, 'guideline_b0.md'), encoding='utf-8').read()
USER_TMPL = '请标注以下需求文档（共 {n} 句）：\n\n{body}\n\n按指南的行格式输出（E|类型|文本 与 R|头|尾|关系类型），不要输出其他内容。'
MAXLEN = 1600
SEED = 20261208


def log(action, detail):
    with io.open(LOG, 'a', encoding='utf-8', newline='\n') as f:
        f.write('%s | train | %s | %s\n' % (datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), action, detail))


def build_user(d):
    body = '\n'.join('[%d] %s' % (i + 1, s) for i, s in enumerate(d['sentences']))
    return USER_TMPL.format(n=len(d['sentences']), body=body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pilot', action='store_true')
    ap.add_argument('--prereg-sha', default=None)
    a = ap.parse_args()
    if not a.pilot:
        assert a.prereg_sha == hashlib.sha256(io.open(PREREG, 'rb').read()).hexdigest(), 'prereg sha mismatch'
    torch, transformers = __import__('torch'), __import__('transformers')
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import LoraConfig, get_peft_model
    log('start', 'pilot=%s' % a.pilot)
    random.seed(SEED)
    torch.manual_seed(SEED)
    rows = [json.loads(l) for l in io.open(os.path.join(HERE, 'e1_train.jsonl'), encoding='utf-8') if l.strip()]
    if a.pilot:
        rows = rows[:20]
    steps_cap = 6 if a.pilot else None
    outdir = os.path.join(HERE, '_pilot', 'ckpt') if a.pilot else os.path.join(HERE, 'e1_ckpt')
    os.makedirs(outdir, exist_ok=True)
    mid = 'Qwen/Qwen2.5-7B-Instruct'
    tok = AutoTokenizer.from_pretrained(mid)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(mid, torch_dtype=torch.bfloat16, device_map='cuda')
    model.config.use_cache = False
    lcfg = LoraConfig(r=32, lora_alpha=64, lora_dropout=0.05, bias='none', task_type='CAUSAL_LM',
                      target_modules=['q_proj', 'k_proj', 'v_proj', 'o_proj', 'gate_proj', 'up_proj', 'down_proj'])
    model = get_peft_model(model, lcfg)
    model.print_trainable_parameters()
    # 显存优化（数学上梯度不变）：梯度检查点；bs 1 × accum 16（有效批 16 与预注册一致）。见 E1_DEVIATIONS.md
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()

    def encode(r):
        msgs = [{'role': 'system', 'content': GUID}, {'role': 'user', 'content': build_user(r)},
                {'role': 'assistant', 'content': r['gold_lines']}]
        full = tok.apply_chat_template(msgs, tokenize=True, add_generation_prompt=False)
        # completion-only loss：找 assistant 段起点（最后一条 add_generation_prompt 边界）
        prompt_msgs = msgs[:2]
        prompt_len = len(tok.apply_chat_template(prompt_msgs, tokenize=True, add_generation_prompt=True))
        ids = full[:MAXLEN]
        labels = [-100] * min(prompt_len, len(ids)) + ids[min(prompt_len, len(ids)):]
        return {'input_ids': ids, 'labels': labels}

    enc = [encode(r) for r in rows]
    enc.sort(key=lambda x: len(x['input_ids']))                    # 长度分桶减少 padding
    BS, ACC = 1, 16
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=1e-4)
    ep_total = (1 if a.pilot else 3)
    total_steps = (len(enc) // (BS * ACC) + 1) * ep_total
    from transformers import get_cosine_schedule_with_warmup
    sched = get_cosine_schedule_with_warmup(opt, 10 if not a.pilot else 0, total_steps)
    model.train()
    step = 0
    losses = []
    for ep in range(ep_total):
        order = list(range(len(enc)))
        random.Random(SEED + ep).shuffle(order)
        for i in range(0, len(order), BS):
            batch = [enc[j] for j in order[i:i + BS]]
            L = max(len(x['input_ids']) for x in batch)
            input_ids = torch.full((len(batch), L), tok.pad_token_id, dtype=torch.long)
            labels = torch.full((len(batch), L), -100, dtype=torch.long)
            attn = torch.zeros((len(batch), L), dtype=torch.long)
            for k, x in enumerate(batch):
                n = len(x['input_ids'])
                input_ids[k, :n] = torch.tensor(x['input_ids'])
                labels[k, :n] = torch.tensor(x['labels'])
                attn[k, :n] = 1
            out = model(input_ids=input_ids.cuda(), attention_mask=attn.cuda(), labels=labels.cuda())
            loss = out.loss / ACC
            loss.backward()
            if (i // BS + 1) % ACC == 0 or i + BS >= len(order):
                torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad], 1.0)
                opt.step(); sched.step(); opt.zero_grad()
                step += 1
                losses.append(round(float(out.loss), 4))
                if step % 10 == 0 or a.pilot:
                    print('ep%d step%d loss %.4f lr %.2e' % (ep, step, out.loss, sched.get_last_lr()[0]), flush=True)
                if steps_cap and step >= steps_cap:
                    break
        if steps_cap and step >= steps_cap:
            break
    model.save_pretrained(outdir)
    tok.save_pretrained(outdir)
    io.open(os.path.join(outdir, 'TRAIN_LOG.json'), 'w', encoding='utf-8', newline='\n').write(json.dumps(
        {'pilot': a.pilot, 'rows': len(rows), 'epochs': ep_total, 'steps': step, 'losses_head': losses[:8],
         'losses_tail': losses[-8:], 'finished': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}, ensure_ascii=False, indent=1) + '\n')
    log('done', 'pilot=%s steps=%d out=%s' % (a.pilot, step, outdir))
    print('saved', outdir)


if __name__ == '__main__':
    main()
