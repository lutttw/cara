# -*- coding: utf-8 -*-
"""G1 调用（两裁判重判）。请求构造逐字对应原函数：
  DeepSeek — <source-tree>/src/api_baselines.py::call（deepseek-chat，temperature 0，max_tokens 400，超时 180 s，至多 6 次、间隔 4·(k+1) s）
  GLM      — <source-tree>/src/run_zhipu.py::zcall（glm-4.6，temperature 0，max_tokens 2000，thinking disabled，超时 180 s，至多 5 次、间隔 3·(k+1) s；
             content 为空时取 reasoning_content）
  强化重试 — <source-tree>/src/civ_validity_anchor.py::judge_pair（原样）
密钥只从环境变量 DEEPSEEK_API_KEY / ZHIPU_API_KEY 读入；本文件与输出文件都不含密钥。
用法：python g1_run.py [--limit N] [--workers 4]    断点续跑：已完成条目跳过。"""
import io, os, sys, json, time, datetime, threading, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import g1_prompts as P

DS_URL = 'https://api.deepseek.com/v1/chat/completions'
GLM_URL = 'https://open.bigmodel.cn/api/paas/v4/chat/completions'
DS_KEY = os.environ.get('DEEPSEEK_API_KEY')
GLM_KEY = os.environ.get('ZHIPU_API_KEY')
assert DS_KEY and GLM_KEY, 'DEEPSEEK_API_KEY / ZHIPU_API_KEY 未设置'
OUT = os.path.join(HERE, 'g1_judge.jsonl')
LOCK = threading.Lock()
STATS = {'ds_calls': 0, 'glm_calls': 0, 'ptok': 0, 'ctok': 0, 'models': {}}


def log(msg):
    with open(os.path.join(HERE, 'G1_ACCESS_LOG.txt'), 'a', encoding='utf-8', newline='\n') as f:
        f.write('%s %s\n' % (datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), msg))


def _post(url, key, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode('utf-8'),
                                 headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode('utf-8'))


def _bump(which, d):
    u = d.get('usage', {}) or {}
    STATS[which] += 1
    STATS['ptok'] += u.get('prompt_tokens', 0) or 0
    STATS['ctok'] += u.get('completion_tokens', 0) or 0
    m = d.get('model', '') or '?'
    STATS['models'][which + ':' + m] = STATS['models'].get(which + ':' + m, 0) + 1


def ds_call(messages, max_tokens=400, tries=6):
    last = ''
    for k in range(tries):
        try:
            d = _post(DS_URL, DS_KEY, {'model': 'deepseek-chat', 'messages': messages, 'temperature': 0, 'max_tokens': max_tokens})
            _bump('ds_calls', d)
            return (d['choices'][0]['message']['content'] or ''), k, ''
        except Exception as e:
            last = repr(e)[:160]
            time.sleep(4 * (k + 1))
    return None, tries, last


def glm_call(messages, max_tokens=2000, tries=5, thinking='disabled'):
    last = ''
    for k in range(tries):
        try:
            b = {'model': 'glm-4.6', 'messages': messages, 'temperature': 0, 'max_tokens': max_tokens}
            if thinking:
                b['thinking'] = {'type': thinking}
            d = _post(GLM_URL, GLM_KEY, b)
            _bump('glm_calls', d)
            msg = d['choices'][0]['message']
            content = msg.get('content') or ''
            if not content and msg.get('reasoning_content'):
                content = msg['reasoning_content']
            return content, k, ''
        except Exception as e:
            last = repr(e)[:160]
            time.sleep(3 * (k + 1))
    return None, tries, last


def judge(item, doc):
    msgs = [{'role': 'system', 'content': P.SYS_TMPL},
            {'role': 'user', 'content': P.build_prompt(doc, item['text'], item['typ'])}]
    t1, r1, e1 = ds_call(msgs, max_tokens=400)
    t2, r2, e2 = glm_call(msgs, max_tokens=2000, thinking='disabled')
    v1, v2 = P.parse_verdict(t1), P.parse_verdict(t2)
    retry = []
    if v1 is None:                                   # 一次强化重试（原样）
        t1b, r1b, e1 = ds_call(msgs + [{'role': 'assistant', 'content': ''},
                                       {'role': 'user', 'content': '只输出一行：判定：应当抽取 / 判定：不应当抽取 / 判定：歧义'}], max_tokens=20)
        retry.append('ds')
        v1 = P.parse_verdict(t1b) or v1
        t1 = (t1 or '') + ' || ' + (t1b or '')
        r1 += r1b
    if v2 is None:
        t2b, r2b, e2 = glm_call([{'role': 'user', 'content': msgs[-1]['content'] + '\n\n只输出一行「判定：X」，X ∈ {应当抽取, 不应当抽取, 歧义}。'}], max_tokens=2000)
        retry.append('glm')
        v2 = P.parse_verdict(t2b) or v2
        t2 = (t2 or '') + ' || ' + (t2b or '')
        r2 += r2b
    time.sleep(0.3)
    return {'item_id': item['item_id'], 'arm': item['arm'], 'defect': item['defect'], 'rule': item['rule'], 'qid': item['qid'],
            'text': item['text'], 'typ': item['typ'], 'order': item['order'],
            'ds': v1, 'glm': v2, 'raw_ds': (t1 or '')[-160:], 'raw_glm': (t2 or '')[-160:],
            'retry': retry, 'http_retries': [r1, r2], 'err': ';'.join(x for x in (e1, e2) if x),
            'ts': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}


def main():
    limit = None; workers = 4
    a = sys.argv[1:]
    if '--limit' in a:
        limit = int(a[a.index('--limit') + 1])
    if '--workers' in a:
        workers = int(a[a.index('--workers') + 1])
    items = sorted((json.loads(l) for l in io.open(os.path.join(HERE, 'g1_items.jsonl'), encoding='utf-8')), key=lambda x: x['order'])
    docs = {}
    for l in io.open(os.path.join(R12DOCS, 'civ_heldout.jsonl'), encoding='utf-8'):
        d = json.loads(l)
        docs[d['id']] = d
    done = set()
    if os.path.exists(OUT):
        for l in io.open(OUT, encoding='utf-8'):
            done.add(json.loads(l)['item_id'])
    todo = [x for x in items if x['item_id'] not in done]
    if limit is not None:
        todo = todo[:limit]
    log('run start: done %d, todo %d (limit %s, workers %d)' % (len(done), len(todo), limit, workers))
    print('[G1] done %d | todo %d' % (len(done), len(todo)), flush=True)
    n = [0]

    def work(x):
        try:
            rec = judge(x, docs[x['qid']])
        except Exception as e:
            rec = {'item_id': x['item_id'], 'arm': x['arm'], 'defect': x['defect'], 'rule': x['rule'], 'qid': x['qid'], 'text': x['text'],
                   'typ': x['typ'], 'order': x['order'], 'ds': None, 'glm': None, 'raw_ds': '', 'raw_glm': '', 'retry': [], 'http_retries': [0, 0],
                   'err': 'EXC ' + repr(e)[:160], 'ts': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        with LOCK:
            with open(OUT, 'a', encoding='utf-8', newline='\n') as f:
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
            n[0] += 1
            if n[0] % 20 == 0 or n[0] == len(todo):
                print('[G1] %d/%d | calls ds %d glm %d | tokens %d/%d | models %s' % (
                    n[0], len(todo), STATS['ds_calls'], STATS['glm_calls'], STATS['ptok'], STATS['ctok'], STATS['models']), flush=True)
        return rec

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        recs = list(ex.map(work, todo))
    nones = sum(1 for r in recs for j in ('ds', 'glm') if r[j] is None)
    errs = sum(1 for r in recs if r['err'])
    msg = 'run end: %d judged in %.0f s | unparseable verdicts %d | items with http errors %d | calls ds %d glm %d | tokens %d/%d | served models %s' % (
        len(recs), time.time() - t0, nones, errs, STATS['ds_calls'], STATS['glm_calls'], STATS['ptok'], STATS['ctok'], json.dumps(STATS['models']))
    log(msg)
    print(msg)
    for r in recs:
        if r['ds'] is None or r['glm'] is None or r['err']:
            print('  CHECK', r['item_id'], r['defect'], r['ds'], r['glm'], r['retry'], r['err'], '|', r['raw_ds'][-70:], '|', r['raw_glm'][-70:])


ROOT = os.path.dirname(os.path.dirname(HERE))          # repository root (this file sits two levels below it)
R12DOCS = os.path.join(ROOT, 'data', 'CONCORD')
if __name__ == '__main__':
    main()
