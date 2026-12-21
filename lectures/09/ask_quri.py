"""第9回 宿題：手元で動かした open-quri の demo-api に質問を順に送り、回答を保存する。

使い方（demo-api を http://127.0.0.1:8001 で起動しておく）:
    python lectures/09/ask_quri.py            # QUESTIONS をすべて送る
    python lectures/09/ask_quri.py 3 5        # 3 番と 5 番だけ送る

画面（learning-app）は使わず、画面と同じ POST /v1/chat を呼ぶ。1 問ごとに新しいスレッドで送る。
回答は lectures/09/runs/qNN.txt に保存する。トレースは open-quri 側の data/traces.jsonl に残る。
Gemini の無料枠に合わせ、1 問ごとに WAIT 秒待つ。
"""

import json
import sys
import time
import urllib.request
import uuid
from pathlib import Path

API = "http://127.0.0.1:8001/v1/chat"
OUT = Path(__file__).resolve().parent / "runs"
WAIT = 35

QUESTIONS = [
    "宿題の「3レベル」とは何ですか？",
    "前の回までの作業が終わっていないとき、演習用のブランチを講座の開始時点から作り直すコマンドは？",
    "LoRAでは、何を固定して何を学習しますか？QLoRAは何を加えますか？",
    "第3回と第5回の演習の違いは？",
    "第7回でデプロイするチャットアプリで、画面の配信と利用者の認証に使うAWSのサービスは？",
    "第7回の片付けで、Terraformのstateを保存したS3バケットを削除するには何を実行しますか？",
    "第8回の品質ゲートの段階0と段階1は何が違いますか？",
    "MCPサーバーの設定ファイルで、commandを書く場合とurlを書く場合の違いは？",
    "LLM-as-a-Judgeで、採点が「要確認（unsure）」になるのはどういうときで、一致率の計算ではどう扱いますか？",
    "宿題の締切はいつまでですか？",
]


def ask(question: str) -> str:
    body = {
        "message": question,
        "request_token": str(uuid.uuid4()),
        "scope": {"type": "course", "course_slug": "aie-2026"},
    }
    req = urllib.request.Request(API, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "Accept": "text/event-stream"})
    text, events = [], []
    with urllib.request.urlopen(req, timeout=180) as res:
        for raw in res:
            line = raw.decode("utf-8").rstrip("\n")
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            try:
                ev = json.loads(payload)
            except json.JSONDecodeError:
                continue
            events.append(ev)
            delta = ev.get("delta") or ev.get("text") or (ev.get("data") or {}).get("delta") if isinstance(ev, dict) else None
            if isinstance(delta, str):
                text.append(delta)
    answer = "".join(text)
    if not answer:
        answer = json.dumps(events[-5:], ensure_ascii=False, indent=1)
    return answer


def main() -> None:
    OUT.mkdir(exist_ok=True)
    picks = [int(a) for a in sys.argv[1:]] or list(range(1, len(QUESTIONS) + 1))
    for n in picks:
        q = QUESTIONS[n - 1]
        print(f"[q{n:02d}] {q}", flush=True)
        t = time.time()
        try:
            a = ask(q)
        except Exception as e:  # noqa: BLE001
            a = f"ERROR: {e}"
        (OUT / f"q{n:02d}.txt").write_text(f"Q: {q}\n\n{a}\n", encoding="utf-8")
        print(f"  {time.time() - t:.1f}s / {len(a)}字: {a[:80]!r}", flush=True)
        if n != picks[-1]:
            time.sleep(WAIT)


if __name__ == "__main__":
    main()
