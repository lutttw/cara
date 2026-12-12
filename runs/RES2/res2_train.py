# -*- coding: utf-8 -*-
"""RES2 training: Qwen2.5-7B-Instruct + LoRA on ChineseResume dev (mirrors run 11's E1 trainer).

Same protocol as runs/r16/e1_train.py: chat template with the guideline as system message,
completion-only loss, LoRA r=32/alpha=64 on all linear projections, lr 1e-4, cosine schedule,
batch 1 x accum 16, 3 epochs, greedy inference afterwards.
Usage: python res2_train.py [--pilot]
"""
import io, os, sys, json, random, argparse, datetime
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
RES1 = os.path.join(os.path.dirname(HERE), 'RES1')
GUID = io.open(os.path.join(RES1, 'g_resume.md'), encoding='utf-8').read()
DATA = r'data/resume_dev.jsonl'
MAXLEN = 1024
SEED = 20261212


def build_user(text):
    return f'请标注以下中文简历文本中的命名实体：\n\n{text}\n\n按指南输出 JSON（entities），不要输出其他内容。'


def gold_json(d):
    ents = [{'text': d['text'][s['start']:s['end']], 'type': s['type']} for s in d['spans']]
    return json.dumps({'entities': ents}, ensure_ascii=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pilot', action='store_true')
    a = ap.parse_args()
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, get_cosine_schedule_with_warmup
    from peft import LoraConfig, get_peft_model
    random.seed(SEED); torch.manual_seed(SEED)

    rows = [json.loads(l) for l in io.open(DATA, encoding='utf-8')]
    if a.pilot:
        rows = rows[:16]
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
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()

    def encode(d):
        msgs = [{'role': 'system', 'content': GUID},
                {'role': 'user', 'content': build_user(d['text'])}]
        prompt_ids = tok.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True)
        full = tok.apply_chat_template(msgs + [{'role': 'assistant', 'content': gold_json(d)}],
                                       tokenize=True, add_generation_prompt=False)
        ids = full[:MAXLEN]
        labels = [-100] * min(len(prompt_ids), len(ids)) + ids[min(len(prompt_ids), len(ids)):]
        return {'input_ids': ids, 'labels': labels}

    enc = [encode(r) for r in rows]
    enc.sort(key=lambda x: len(x['input_ids']))
    BS, ACC = 1, 16
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=1e-4)
    epochs = 1 if a.pilot else 3
    total_steps = (len(enc) // (BS * ACC) + 1) * epochs
    sched = get_cosine_schedule_with_warmup(opt, 0 if a.pilot else 10, total_steps)
    model.train()
    step = 0
    losses = []
    outdir = os.path.join(HERE, 'res2_ckpt')
    os.makedirs(outdir, exist_ok=True)
    t0 = datetime.datetime.now()
    for ep in range(epochs):
        random.shuffle(enc)
        for i in range(0, len(enc), BS):
            batch = enc[i:i+BS]
            pad = tok.pad_token_id
            L = max(len(b['input_ids']) for b in batch)
            input_ids = torch.tensor([[pad]*(L-len(b['input_ids'])) + b['input_ids'] for b in batch]).cuda()
            labels = torch.tensor([[-100]*(L-len(b['labels'])) + b['labels'] for b in batch]).cuda()
            attn = (input_ids != pad).long()
            loss = model(input_ids=input_ids, attention_mask=attn, labels=labels).loss / ACC
            loss.backward()
            losses.append(float(loss) * ACC)
            if (i // BS + 1) % ACC == 0 or i + BS >= len(enc):
                torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad], 1.0)
                opt.step(); sched.step(); opt.zero_grad()
                step += 1
                if step % 10 == 0:
                    print(f'ep{ep+1} step {step} loss {sum(losses[-10:])/len(losses[-10:]):.4f} '
                          f'{(datetime.datetime.now()-t0).seconds}s', flush=True)
    model.save_pretrained(outdir)
    tok.save_pretrained(outdir)
    json.dump({'rows': len(rows), 'epochs': epochs, 'steps': step, 'loss_tail': losses[-20:],
               'pilot': a.pilot, 'seed': SEED},
              open(os.path.join(HERE, 'RES2_TRAIN_LOG.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('RES2 TRAIN DONE', 'steps', step)


if __name__ == '__main__':
    main()
