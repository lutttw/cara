# -*- coding: utf-8 -*-
"""G1（有效性锚缺陷注入分析）：裁判提示词与判定解析——逐字拷贝自原锚定脚本
（<source-tree>/src/civ_validity_anchor.py，只读源码后文本拷贝，未 import、未执行原模块）。
任何改动都会使 G1_ITEMS_SPEC.json 里记下的提示词哈希失配。"""
import re

SYS_TMPL = ('你是标注质量审查员。依据下述类型定义判断给定实体是否应当从文档中抽取。\n'
            '类型定义：Capability=系统应具备的能力（动作名词短语）；Metric=含数值的指标要求；Object=业务对象；'
            'Condition=业务条件/环境；Domain=业务域；System=系统名；Platform=平台名。\n'
            '注意本语料的约定：Capability 金标为裸动作名词短语（不含"系统应提供"等引导语）；'
            'Metric 金标含比较词+数值+单位。判定只看该实体是否为文档中真实出现且类型恰当的一个标注项。\n'
            '最后必须以一行「判定：应当抽取」或「判定：不应当抽取」或「判定：歧义」结尾。')

TYPES = ['Capability', 'Metric', 'Object', 'Condition', 'Domain', 'System', 'Platform']


def build_prompt(d, text, typ):
    sents = '\n'.join(f'[{i+1}] {s}' for i, s in enumerate(d['sentences']))
    return f'需求文档：\n{sents}\n\n待判实体：「{text}」（标注类型：{typ}）\n\n请给出判定。'


def parse_verdict(t):
    if not t:
        return None
    t = re.sub(r'\s', '', str(t))
    if '不应当' in t or '不应抽取' in t:
        return '不应当'
    if '歧义' in t:
        return '歧义'
    if '应当' in t or '应抽取' in t:
        return '应当抽取'
    return None
