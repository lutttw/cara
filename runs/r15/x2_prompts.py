# -*- coding: utf-8 -*-
"""X2 提示词（逐字冻结；预注册记本文件的 sha256）。两个组件：
X2a 独立抽取探针（probe）：只给实体类型定义与文档，不给任何示例、约定条款或示范；
X2b 盲判（judge）：只给类型定义、所在句与两个候选，候选顺序随机并在第二轮互换。
类型定义逐字取自未修订指南 g_civ_zo.md 的定义表（去掉示例行与输出格式示例）。"""

TYPE_DEFS = [
    ('Capability', '系统应具备/支持/实现/提供的能力'),
    ('Object', '能力作用的数据或目标'),
    ('Platform', '执行能力的平台单元/载体'),
    ('Metric', '性能指标要求（时延、准确率、容量、精度等）'),
    ('Condition', '环境或触发条件'),
    ('Domain', '任务域'),
]

TYPE_DEFS_TEXT = '实体类型定义：\n' + '\n'.join('- %s：%s' % (t, d) for t, d in TYPE_DEFS)

PROBE_SYSTEM = '你是一名软件需求文档的信息抽取标注员。严格按要求作答，只输出要求的内容。'
PROBE_USER = (
    '下面是一份软件需求文档，由若干句组成。\n'
    '{TYPE_DEFS}\n'
    '任务：依据上述实体类型定义，从文档中抽取全部实体。\n'
    '要求：\n'
    '1. 每个实体给出它在原文中连续出现的原文字符串（不得增、删、改任何字符）以及它的类型；\n'
    '2. 只输出一个 JSON 数组，每个元素形如 {"type": "<类型名>", "text": "<原文字符串>"}；不要输出任何解释或其他内容。\n'
    '文档：\n{DOC}\n'
    '实体（JSON 数组）：'
)

JUDGE_SYSTEM = '你是一名软件需求文档的信息抽取标注员。严格按要求作答，只输出要求的内容。'
JUDGE_USER_SPAN = (
    '{TYPE_DEFS}\n'
    '句子：{SENT}\n'
    '问题：按照类型定义，这句话里应抽取为一个【{TYPE}】实体的，是下面哪一项？\n'
    '候选一：{A}\n'
    '候选二：{B}\n'
    '只回答“候选一”或“候选二”。'
)
JUDGE_USER_EXTRACT = (
    '{TYPE_DEFS}\n'
    '句子：{SENT}\n'
    '问题：按照类型定义，这句话里“{A}”是否应抽取为一个【{TYPE}】实体？\n'
    '候选一：应抽取为【{TYPE}】实体\n'
    '候选二：不应抽取为【{TYPE}】实体\n'
    '只回答“候选一”或“候选二”。'
)


def doc_text(sentences):
    return '\n'.join('[%d] %s' % (i, s) for i, s in enumerate(sentences))


def probe_messages(sentences):
    return [{'role': 'system', 'content': PROBE_SYSTEM},
            {'role': 'user', 'content': PROBE_USER.replace('{TYPE_DEFS}', TYPE_DEFS_TEXT).replace('{DOC}', doc_text(sentences))}]


def judge_messages(item, alt_first):
    """item: items.json 的一条；alt_first: True 表示候选一 = 备选约定一侧。"""
    base = {'TYPE_DEFS': TYPE_DEFS_TEXT, 'SENT': item['sentence'], 'TYPE': item['type']}
    if item['stratum'] == 'span':
        a, b = (item['alt_text'], item['decl_text']) if alt_first else (item['decl_text'], item['alt_text'])
        user = JUDGE_USER_SPAN.replace('{A}', a).replace('{B}', b)
    else:
        user = JUDGE_USER_EXTRACT
    for k, v in base.items():
        user = user.replace('{%s}' % k, v)
    return [{'role': 'system', 'content': JUDGE_SYSTEM}, {'role': 'user', 'content': user}]
