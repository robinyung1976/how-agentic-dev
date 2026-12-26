#!/usr/bin/env python3
"""How-Agentic 本地环境自检（纯标准库，只报告键名与状态，绝不打印密钥值）。"""

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

KEY_LINE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$")
UPPER_KEYS = {
    "BOOK_BASE_URL", "BOOK_MODEL", "BOOK_API_KEY", "BOOK_TAVILY_API_KEY", "BOOK_AMAP_KEY",
    "LLM_BASE_URL", "LLM_MODEL_ID", "LLM_API_KEY",
}


def parse_env(path):
    """返回 (键名 -> 值, 格式错误行列表)。"""
    values, errors = {}, []
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = KEY_LINE.match(line)
        if not m:
            errors.append((lineno, "不是 KEY=VALUE 格式"))
            continue
        key, val = m.group(1), m.group(2).strip().strip('"').strip("'")
        values[key] = val
        if "\r" in raw:
            errors.append((lineno, "含 Windows 换行符 ^M，建议清理"))
    return values, errors


def run_version(cmd):
    exe = shutil.which(cmd)
    if not exe:
        return None
    try:
        out = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=8)
        return (out.stdout or out.stderr).strip().splitlines()[0]
    except Exception:
        return "unknown"


def main():
    ap = argparse.ArgumentParser(description="本地环境与 .env 键名自检（不输出任何密钥值）")
    ap.add_argument("--env-file", default=".env", help=".env 路径，默认当前目录 .env")
    ap.add_argument("--project-dir", default=".", help="课程代码目录，用于检查 .venv")
    args = ap.parse_args()

    ok, warn, bad = [], [], []
    py = sys.version_info
    if py >= (3, 10):
        ok.append(f"Python {py.major}.{py.minor}.{py.micro}")
    else:
        bad.append(f"Python {py.major}.{py.minor} 过低，建议 3.10+")

    uv_ver = run_version("uv")
    if uv_ver:
        ok.append(f"uv: {uv_ver}")
        if "0.12." in uv_ver and not any(x in uv_ver for x in ("0.12.23", "0.12.24", "0.12.25")):
            warn.append("uv 版本与锁文件要求 >=0.12.23,<0.13 可能不符")
    else:
        warn.append("未找到 uv")

    venv = Path(args.project_dir) / ".venv"
    if venv.is_dir():
        ok.append(f"虚拟环境已存在: {venv}")
    else:
        warn.append(f"未找到虚拟环境 {venv}（可先 uv sync --locked）")

    env_path = Path(args.env_file)
    if not env_path.is_file():
        warn.append(f"未找到 {env_path}（可从 assets/env.template 复制后自行填写）")
    else:
        values, errors = parse_env(env_path)
        ok.append(f"已读取 {env_path}，共 {len(values)} 个键")
        for lineno, reason in errors:
            bad.append(f"{env_path}:{lineno} {reason}")
        relevant = [k for k in UPPER_KEYS if k in values]
        for k in relevant:
            v = values[k]
            if not v:
                bad.append(f"{k} 为空")
            elif "replace-with" in v or "your-" in v:
                warn.append(f"{k} 仍是占位符")
            else:
                ok.append(f"{k} 已填写（值不显示）")
        if not relevant:
            warn.append("未发现 BOOK_* 或 LLM_* 键")
        if "BOOK_BASE_URL" in values and not values["BOOK_BASE_URL"].startswith("https://"):
            bad.append("BOOK_BASE_URL 必须以 https:// 开头")
        if "LLM_BASE_URL" in values and not values["LLM_BASE_URL"].startswith("https://"):
            bad.append("LLM_BASE_URL 必须以 https:// 开头")
        if "BOOK_BASE_URL" in values and "BOOK_MODEL" in values and "BOOK_API_KEY" in values:
            if all(values[k] and "replace-with" not in values[k] and "your-" not in values[k]
                   for k in ("BOOK_BASE_URL", "BOOK_MODEL", "BOOK_API_KEY")):
                ok.append("上篇 BOOK_* 三要素齐备")

    if os.getenv("HF_ENDPOINT"):
        ok.append(f"HF_ENDPOINT 已设为 {os.getenv('HF_ENDPOINT')}")
    else:
        warn.append("未设 HF_ENDPOINT（HF 下载不稳时设 https://hf-mirror.com）")

    print("=== 环境自检结果 ===")
    for tag, items in (("OK", ok), ("WARN", warn), ("FAIL", bad)):
        for item in items:
            print(f"[{tag}] {item}")
    print(f"--- 汇总: OK {len(ok)} / WARN {len(warn)} / FAIL {len(bad)} ---")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
