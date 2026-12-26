# 06 · 环境、模型 ID 与命令速查

## 本机基线（实测）

- Python 3.13.x、uv 0.11.7 / 0.12.24（锁文件要求 `uv >=0.12.23,<0.13`）、git 2.54
- 第 1–4 章与第 6/7 章专题均纯 CPU + 模型 API，无需 GPU
- 本地检索模型：`BAAI/bge-small-zh-v1.5`（嵌入）、`cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`（重排），版本固定在 `retrieval.py`

## 环境变量两套命名

上篇（第 1–4 章）旅行助手系列用 `BOOK_*`，下篇（第 6/7 章）实验用 `LLM_*`。密钥只填本地 `.env` 或进程环境变量，不进脚本、笔记、聊天。

| 用途 | 上篇变量 | 下篇变量 |
|---|---|---|
| 接口地址 | `BOOK_BASE_URL` | `LLM_BASE_URL` |
| 模型 ID | `BOOK_MODEL` | `LLM_MODEL_ID` |
| API 密钥 | `BOOK_API_KEY` | `LLM_API_KEY` |
| 搜索服务 | `BOOK_TAVILY_API_KEY` | — |
| 地图服务 | `BOOK_AMAP_KEY` / MCP 通道 | — |

下篇可从上篇 `.env` 转设而来，例如在同一 shell 里把 `BOOK_BASE_URL` / `BOOK_MODEL` / `BOOK_API_KEY` 导出为 `LLM_BASE_URL` / `LLM_MODEL_ID` / `LLM_API_KEY`；密钥只在进程里，不落地新文件。

## Hugging Face 镜像

```bash
export HF_ENDPOINT=https://hf-mirror.com
export HF_HUB_DISABLE_XET=1
```

个别权重文件下载报 xet 403 时，给镜像 URL 补 `?download=1`。下载完成后用仓库自带的资产哈希脚本校验，不靠肉眼判断。

## 常用命令

```bash
# 初始化与依赖（uv 0.12.24 不认 --retries）
uv sync --locked
uv sync --locked --extra retrieval --extra mcp

# 之后直接跑已装好的解释器，避免多 uv 撞缓存锁
.venv/bin/python run.py --once
.venv/bin/python run.py --knowledge --once

# 本 skill 自带脚本
python3 scripts/check_env.py
python3 scripts/probe_llm.py --env-file /path/to/your/.env
```

## 模型探测前置检查清单

开跑任何长实验前，确认四件事：
1. `/models` 里目标模型 ID 确实存在（旧 ID 可能已下线）；
2. 基础对话返回非空 `content`；
3. `response_format: json_object` 返回合法 JSON 对象；
4. 带 `tools` 时模型能正常发工具调用，且不会被思维链吃满 `max_tokens`。

第 4 项若失败，优先换非推理模型重测，别急着改课件源码。

## 时间与口径

- 平台任务时间窗以网页显示的北京时间为准；接口带 `Z` 是 UTC，换算需 `+8`。
- 实验数字一律从产物文件（`messages.json`、`usage.jsonl`、`measurements.json`、`comparison.json`、`gate.json` 等）读出，不照抄课件示例值。
- 课件对照实验与本机实测的规律可以一致，但具体数值、模型和配置未必相同，引用时必须分开标注。
