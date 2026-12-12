# -*- coding: utf-8 -*-
"""试跑期共用：包根与模型快照的路径解析（环境变量优先，否则按包内相对位置），供 _pilot/ 下的调试脚本使用。
这些调试脚本只为检查提示词与作答格式而写，其输出永不入读数；随包发布时同样不依赖任何本机路径。"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
RELEASE = os.environ.get('CARA_RELEASE') or os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
HUB = os.path.join(os.environ.get('HF_HOME', os.path.expanduser(os.path.join('~', '.cache', 'huggingface'))), 'hub')
PATHS = {'minicpm': os.path.join(HUB, 'models--OpenBMB--MiniCPM4-8B', 'snapshots', 'bb2ae14cf59d4ca769c4e42ece54cc3b82a58ef7'),
         'yi': os.path.join(HUB, 'models--01-ai--Yi-1.5-9B-Chat', 'snapshots', '1a0fc698cf883c4f5c325f026ca79f0ebd9955a5')}
