#!/usr/bin/env python3
"""模型接口兼容性探测（纯标准库）：模型 ID、基础对话、JSON 模式、Function Calling、思维链风险。

用法示例：
  python3 scripts/probe_llm.py --env-file /path/to/.env
  python3 scripts/probe_llm.py --base-url https://.../v1 --api-key "$KEY" --model deepseek-v4-pro

绝不打印 API 密钥值；只输出检测结论与必要数字。
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

KEY_LINE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$")


def load_env(path):
    values = {}
    for raw in Path_read_lines(path):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = KEY_LINE.match(line)
        if m:
            values[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return values


def Path_read_lines(path):
    from pathlib import Path
    return Path(path).read_text(encoding="utf-8").splitlines()


def post_json(url, payload, headers, timeout):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_json(url, headers, timeout):
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    ap = argparse.ArgumentParser(description="检查模型 ID、JSON 模式、工具调用与思维链风险")
    ap.add_argument("--env-file", help="从 .env 读取 LLM_*（缺失时回退 BOOK_*）")
    ap.add_argument("--base-url")
    ap.add_argument("--api-key")
    ap.add_argument("--model")
    ap.add_argument("--max-tokens", type=int, default=1600)
    ap.add_argument("--timeout", type=int, default=30)
    args = ap.parse_args()

    env = load_env(args.env_file) if args.env_file else {}
    base = args.base_url or os.getenv("LLM_BASE_URL") or env.get("LLM_BASE_URL") or env.get("BOOK_BASE_URL")
    key = args.api_key or os.getenv("LLM_API_KEY") or env.get("LLM_API_KEY") or env.get("BOOK_API_KEY")
    model = args.model or os.getenv("LLM_MODEL_ID") or env.get("LLM_MODEL_ID") or env.get("BOOK_MODEL")

    if not (base and key and model):
        print("[FAIL] 缺少 base_url / api_key / model，请传参或提供 --env-file")
        return 2
    base = base.rstrip("/")
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {key}"}
    print(f"探测目标: {base} | 模型: {model} | max_tokens: {args.max_tokens}")
    results = []

    # 1) /models 列表
    try:
        data = get_json(base + "/models", headers, args.timeout)
        ids = [m.get("id") for m in data.get("data", []) if isinstance(m, dict)]
        if model in ids:
            results.append(("PASS", f"/models 含目标 ID（共 {len(ids)} 个模型）"))
        else:
            results.append(("FAIL", f"/models 不含 {model}（共 {len(ids)} 个，可能已下线）"))
    except Exception as e:
        results.append(("WARN", f"/models 不可查或不支持: {type(e).__name__}"))

    chat_url = base + "/chat/completions"

    # 2) 基础对话 + 思维链风险
    try:
        resp = post_json(chat_url, {
            "model": model,
            "messages": [{"role": "user", "content": "只回复 OK 两个字母。"}],
            "max_tokens": args.max_tokens,
        }, headers, args.timeout)
        choice = (resp.get("choices") or [{}])[0]
        msg = choice.get("message") or {}
        content = (msg.get("content") or "").strip()
        usage = resp.get("usage") or {}
        finish = choice.get("finish_reason")
        c_tokens = usage.get("completion_tokens", 0)
        r_tokens = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0)
        if content and finish != "length":
            results.append(("PASS", f"基础对话 content={content[:20]!r}, finish={finish}, completion_tokens={c_tokens}"))
        else:
            results.append(("FAIL", f"基础对话异常: finish={finish}, content 长度={len(content)}, reasoning_tokens={r_tokens}"))
        if r_tokens and r_tokens >= c_tokens * 0.6:
            results.append(("WARN", f"思维链占 completion_tokens 约 {r_tokens}/{c_tokens}，长任务可能吃满 max_tokens={args.max_tokens}，建议换非推理模型"))
    except Exception as e:
        results.append(("FAIL", f"基础对话失败: {type(e).__name__}: {str(e)[:120]}"))

    # 3) JSON 对象模式
    try:
        resp = post_json(chat_url, {
            "model": model,
            "messages": [{"role": "user", "content": "严格只输出 JSON 对象：{\"ok\": true}"}],
            "max_tokens": args.max_tokens,
            "response_format": {"type": "json_object"},
        }, headers, args.timeout)
        text = ((resp.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        parsed = json.loads(text)
        if isinstance(parsed, dict) and parsed.get("ok") is True:
            results.append(("PASS", "JSON 对象模式可用"))
        else:
            results.append(("WARN", f"JSON 模式返回结构异常: {text[:80]!r}"))
    except Exception as e:
        results.append(("WARN", f"JSON 对象模式不可用: {type(e).__name__}: {str(e)[:100]}"))

    # 4) Function Calling
    tools = [{
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询指定城市天气",
            "parameters": {
                "type": "object",
                "properties": {"city": {"type": "string"}},
                "required": ["city"],
            },
        },
    }]
    try:
        resp = post_json(chat_url, {
            "model": model,
            "messages": [{"role": "user", "content": "北京今天天气怎么样？请调用工具。"}],
            "max_tokens": args.max_tokens,
            "tools": tools,
        }, headers, args.timeout)
        msg = (resp.get("choices") or [{}])[0].get("message") or {}
        calls = msg.get("tool_calls") or []
        if calls and calls[0].get("function", {}).get("name") == "get_weather":
            results.append(("PASS", "原生 Function Calling 可用"))
        else:
            results.append(("FAIL", "未发出 get_weather 工具调用，模型可能不支持 tools 参数"))
    except Exception as e:
        results.append(("FAIL", f"Function Calling 失败: {type(e).__name__}: {str(e)[:100]}"))

    print("=== 模型探测结果 ===")
    for tag, text in results:
        print(f"[{tag}] {text}")
    fails = sum(1 for t, _ in results if t == "FAIL")
    print(f"--- 汇总: {len(results) - fails} 项通过/警告, {fails} 项失败 ---")
    return 1 if fails else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except urllib.error.HTTPError as e:
        print(f"[FAIL] HTTP {e.code}: {e.reason}（常见原因：模型 ID 下线或密钥无效）")
        raise SystemExit(1)
