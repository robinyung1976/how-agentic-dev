# how-agentic-dev

Datawhale 87 期《How-Agentic：从零开始设计智能体》优秀学习者加分项产出：一份**给 AI 加载用的 Agent 开发实操 skill**，把上篇四章与下篇专题的知识点、真实踩坑记录和可运行自检脚本打包在一起。

## 这不是一份笔记

笔记记"我学了什么"，这个 skill 解决"下次动手时 AI 该怎么少踩坑"。装进 WorkBuddy 的 skills 目录后，只要涉及搭 Agent Loop、接工具/MCP/Skill、控上下文预算、做 RAG 与记忆、跑对照实验或排查环境故障，AI 就会按里面的流程与排障表执行。

## 目录

```
how-agentic-dev/
├── SKILL.md                          # 主入口：心智模型、6 步开发流程、排障速查
├── references/
│   ├── 01-loop-and-harness.md        # 第 1–2 章：Loop / Harness / 工具 / MCP / Skill
│   ├── 02-context-budget.md          # 第 3 章：预算 / 压缩回读 / KV / 前缀缓存
│   ├── 03-knowledge-and-memory.md    # 第 4 章：RAG 检索 / 有据回答 / 跨会话记忆
│   ├── 04-advanced-topics.md         # 第 6–7 章：自进化 / 多智能体对照实验
│   ├── 05-pitfalls.md                # 真实踩坑全集（症状 → 根因 → 规避）
│   └── 06-env-and-api.md             # 环境 / 模型 ID / 环境变量 / 命令速查
├── scripts/
│   ├── check_env.py                  # 本机环境自检（只报键名，不打印密钥）
│   └── probe_llm.py                  # 模型 ID / JSON / 工具调用 / 思维链风险探测
└── assets/
    └── env.template                  # 环境变量占位模板，不含任何密钥
```

## 安装

把本仓库放到 WorkBuddy 的用户级 skills 目录即可：

```bash
git clone <本仓库地址> ~/.workbuddy/skills/how-agentic-dev
```

也可以直接下载打包好的 `how-agentic-dev.zip` 解压到 `~/.workbuddy/skills/`。

## 快速试用

```bash
# 1. 环境自检（不显示密钥值）
python3 scripts/check_env.py --env-file assets/env.template

# 2. 模型探测（填入你自己的 .env，密钥不经过聊天）
python3 scripts/probe_llm.py --env-file /path/to/your/.env
```

`probe_llm.py` 在本机实测能直接抓出"推理模型思维链占满输出预算"的风险：以 `deepseek-v4-pro` 探测时，一句"只回复 OK"用了 36 个 completion token，其中 34 个是 reasoning token，对应下篇实验里 `max_tokens=1600` 被吃光导致 `empty_response` 的真实故障。

## 素材来源与边界

- 知识点为公开教程内容的转述与实测总结，未复制课程原文；课程版权归 Datawhale 及教程作者所有。
  - 在线教程：https://datawhalechina.github.io/how-agentic/zh/
  - 课程仓库：https://github.com/datawhalechina/how-agentic
- 踩坑记录来自本机真实运行，只保留技术现象、根因与规避方法；所有 API 密钥、账号与私人信息均未写入本仓库。
- 脚本只依赖 Python 标准库，不修改课程源码。
