"""第6回 演習 STEP 1〜4 と宿題（基礎：get_lecture_summary を公開）をまとめて実行し、出力を保存する。

使い方（リポジトリ直下で）:
    python -m uv run --env-file .env python lectures/06/run_basic.py

出力は lectures/06/runs/ に 1 実行 1 ファイルで保存する。
STEP ごとに app/mcp_servers.json を書き足し、最後に app/mcp_server.py に宿題の 1 行を足す。
終了時はどちらも書き足した状態のまま残す。
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "runs"
CONFIG = ROOT / "app" / "mcp_servers.json"
SERVER = ROOT / "app" / "mcp_server.py"

GLOSSARY = {"command": "uv", "args": ["run", "python", "-m", "app.mcp_server"]}
FETCH = {"command": "uvx", "args": ["mcp-server-fetch==2026.11.11", "--no-readability-js"]}
AWS = {"url": "https://knowledge-mcp.global.api.aws"}

TODO_LINE = "# TODO(宿題・基礎): get_lecture_summary も公開しよう\n"
HOMEWORK_LINE = "server.tool()(tools.get_lecture_summary)\n"

WAIT = 10
RETRY_WAIT = 65
MAX_ATTEMPTS = 3
RETRYABLE = ("レート制限", "混み合って", "429", "503", "接続できませんでした")


def write_config(servers: dict) -> None:
    CONFIG.write_text(json.dumps({"mcpServers": servers}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def set_homework(enabled: bool) -> None:
    s = SERVER.read_text(encoding="utf-8")
    s = s.replace(TODO_LINE + HOMEWORK_LINE, TODO_LINE)
    if enabled:
        s = s.replace(TODO_LINE, TODO_LINE + HOMEWORK_LINE)
    SERVER.write_text(s, encoding="utf-8")


def run(name: str, args: list[str]) -> None:
    env = {**os.environ, "PYTHONUTF8": "1", "PYDANTIC_AI_NO_BANNER": "1"}
    for attempt in range(1, MAX_ATTEMPTS + 1):
        print(f"[{name}] {attempt}回目 ...", flush=True)
        p = subprocess.run([sys.executable, *args], cwd=ROOT, env=env,
                           capture_output=True, encoding="utf-8", errors="replace")
        text = p.stdout + ("\n--- stderr ---\n" + p.stderr if p.stderr.strip() else "")
        (OUT / f"{name}.txt").write_text(text, encoding="utf-8")
        if p.returncode == 0:
            calls = [l.strip() for l in p.stdout.splitlines() if "[tool call]" in l or l.startswith(("[usage]", "[server]"))]
            print("  OK " + " / ".join(calls[:6]), flush=True)
            return
        print(f"  失敗（終了コード {p.returncode}）: {(p.stdout + p.stderr).strip().splitlines()[-1:]}", flush=True)
        if attempt < MAX_ATTEMPTS and any(k in text for k in RETRYABLE):
            time.sleep(RETRY_WAIT)
        else:
            return


def main() -> None:
    OUT.mkdir(exist_ok=True)
    set_homework(False)

    # STEP 1・2：自分で作ったサーバー
    write_config({"glossary": GLOSSARY})
    run("01_agent_list_tools", ["-m", "app.agent", "--list-tools"])
    run("02_mcp_list_tools", ["-m", "app.mcp_agent", "--list-tools"])
    run("03_step2_3level", ["-m", "app.mcp_agent", "--trace", "AIE2026の講座の宿題にある「3レベル」とは何ですか？"])
    time.sleep(WAIT)

    # STEP 3：fetch サーバー
    write_config({"glossary": GLOSSARY, "fetch": FETCH})
    run("04_step3_list_tools", ["-m", "app.mcp_agent", "--list-tools"])
    run("05_step3_fetch", ["-m", "app.mcp_agent", "--trace", "https://modelcontextprotocol.io/ の冒頭を日本語で3行に要約して"])
    time.sleep(WAIT)

    # STEP 4：AWS Knowledge サーバー
    write_config({"glossary": GLOSSARY, "fetch": FETCH, "aws": AWS})
    run("06_step4_list_tools", ["-m", "app.mcp_agent", "--list-tools"])
    run("07_step4_aws", ["-m", "app.mcp_agent", "--trace", "AWSのドキュメントを検索して、Amazon S3 のバージョニングを2行で説明して"])
    time.sleep(WAIT)

    # 宿題（基礎）：サーバー側に 1 行だけ足す。エージェント側は変えない
    set_homework(True)
    run("08_hw_list_tools", ["-m", "app.mcp_agent", "--list-tools"])
    run("09_hw_lecture2", ["-m", "app.mcp_agent", "--trace", "第2回では何を学びますか？"])
    run("10_hw_pytest", ["-m", "pytest", "-q"])
    print(f"\n保存しました: {OUT}")


if __name__ == "__main__":
    main()
