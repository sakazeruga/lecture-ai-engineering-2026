# 第6回 解答

## 演習

<!-- [tool call] の行は、表示された行をそのまま貼り付けてください。終わらなかった STEP は、空欄のままでかまいません。 -->

実行は `lectures/06/run_basic.py` で行い、各回の出力をそのまま `lectures/06/runs/` に保存した。モデルは `gemini-3.5-flash-lite`。

- STEP 1 のツールの名前：`glossary_search_glossary`（第5回までのエージェント `app.agent` では `search_materials`）
- STEP 2 の [tool call]：`glossary_search_glossary({'query': '3レベル'})`
- STEP 3 の [tool call]：`fetch_fetch({'url': 'https://modelcontextprotocol.io/'})`
- STEP 4 の [tool call]：
  - `aws_aws___search_documentation({'search_phrase': 'Amazon S3 バージョニング 概要', 'topics': ['general']})`
  - `aws_aws___search_documentation({'topics': ['general'], 'search_phrase': 'Using versioning Amazon S3 overview'})`
- 気づき・疑問：
  - 設定ファイルに書き足すたびに、モデルに見えるツールは 1 → 2（fetch）→ 7 個（aws で 5 個増える）と増えた。aws の 5 個は `aws_aws___…` と、サーバー名 `aws` のあとに提供元側の名前が続く形だった。
  - ツールが増えると、モデルに毎回渡す説明文も増える。STEP 2 はツール 1 個で入力 715 トークンだったが、宿題の質問（ツール 8 個）は入力 5,942 トークンになった。使わないサーバーをつないでおくだけでも費用が増える。
  - STEP 4 では、1 回目に日本語で検索して目的のページが出ず、モデルが英語の検索語（`Using versioning Amazon S3 overview`）に変えて 2 回目を検索した。2 回目で S3 の FAQ の「What is Versioning?」が取れ、それをもとに答えた（モデル応答 3 回、入力 11,117 トークン）。
  - fetch と aws の説明文は英語で、引数の説明も細かい（`max_length` や `topics` の候補など）。作者が書いた説明文がそのままモデルに渡るので、どのツールを選ぶかは、ほかの人が書いた文に左右される。
  - STEP 3 は 1・2 回目が終了コード 1 で失敗し、3 回目で成功した。失敗した回の出力は上書きされて残っておらず、原因は確かめられていない。

## 宿題

<!-- 基礎・実装・発展のどれか1つに取り組めば完了です。 -->

- 取り組んだレベル：基礎
- やったこと：
  サーバー側の `app/mcp_server.py` の `TODO` の下に `server.tool()(tools.get_lecture_summary)` の 1 行を書き足した。エージェント側の `app/mcp_servers.json` と `app/mcp_agent.py` は変えていない（設定ファイルは演習 STEP 4 の状態のまま）。
- 結果：
  - `--list-tools` のツールが 7 個から 8 個に増え、`glossary_get_lecture_summary`（引数 `{"lecture": {"title": "Lecture", "type": "integer"}}`）が表示された。
  - 「第2回では何を学びますか？」の [tool call]：`glossary_get_lecture_summary({'lecture': 2})`。返った第2回の要点（ファインチューニングと LoRA、SFT、PEFT、Colab での演習）をもとに答えた。モデル応答 2 回、入力 5,942 トークン。
  - `uv run pytest -q`：21 passed。
- 気づき・疑問：
  - エージェントは起動のたびにサーバーへツールの一覧を問い合わせるので、サーバー側に 1 行足すだけで、エージェント側を変えずにツールが使えるようになった。第3回のように `agent.py` に登録し直す必要がない。
  - 同じ質問に `search_glossary` もあり得たが、モデルは「第2回」という回の指定から `get_lecture_summary` を選んだ。docstring の「『第3回では何を学ぶ？』のように、回の内容や関係を聞かれたときに使う」という説明が、選択に効いていると考える。
  - 逆に言うと、サーバー側が勝手にツールを増やしたり説明文を変えたりしても、エージェント側では気づかない。外部のサーバーでは版を固定する（`==2026.11.11`）理由がよく分かった。
  - AI ツールとして Claude Code を使い、実行スクリプト（`lectures/06/run_basic.py`）の作成、結果の集計と、この文章の下書きを行った。実行は自分の PC で行った。
