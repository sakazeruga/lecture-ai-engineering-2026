# 第7回 解答

## 演習

<!-- アカウント ID・メールアドレス・トークン・パスワード・画面の URL は書かないでください。`aws sts get-caller-identity` の `Arn` にはメールアドレスが含まれるので貼りません。plan は、problem.md の STEP 3 の手順 5 のコマンド（`terraform show -no-color day7.tfplan | sed ...`）の結果から貼ります。終わらなかった STEP は、空欄のままでかまいません。 -->

Codespaces で実行し、各コマンドの出力をアカウント ID・メールアドレス・URL の ID を伏せ字にして `lectures/07/runs/` に保存した。

- STEP 3 の plan の最後の行：`Plan: 36 to add, 0 to change, 0 to destroy.`
- STEP 3 の plan のうち、`aws_lambda_function.chat` のブロック（`# aws_lambda_function.chat will be created` の行から、対応する `}` まで）：

```text
  # aws_lambda_function.chat will be created
  + resource "aws_lambda_function" "chat" {
      + architectures                  = (known after apply)
      + arn                            = (known after apply)
      + code_sha256                    = (known after apply)
      + filename                       = "./.build/chat_lambda.zip"
      + function_name                  = "simplechat-chat"
      + handler                        = "index.lambda_handler"
      + id                             = (known after apply)
      + invoke_arn                     = (known after apply)
      + last_modified                  = (known after apply)
      + memory_size                    = 128
      + package_type                   = "Zip"
      + publish                        = false
      + qualified_arn                  = (known after apply)
      + qualified_invoke_arn           = (known after apply)
      + region                         = "us-east-1"
      + reserved_concurrent_executions = -1
      + response_streaming_invoke_arn  = (known after apply)
      + role                           = (known after apply)
      + runtime                        = "python3.14"
      + signing_job_arn                = (known after apply)
      + signing_profile_version_arn    = (known after apply)
      + skip_destroy                   = false
      + source_code_hash               = "97za2F2JQ5p2DkQFhVZZKgsRebHPG5rElraaqnXIPoM="
      + source_code_size               = (known after apply)
      + tags_all                       = {
          + "Environment" = "Dev"
          + "ManagedBy"   = "Terraform"
          + "Project"     = "simplechat"
        }
      + timeout                        = 30
      + version                        = (known after apply)

      + environment {
          + variables = {
              + "MODEL_ID"                = "us.amazon.nova-lite-v1:0"
              + "SHARED_BEDROCK_ROLE_ARN" = "arn:aws:iam::<ACCOUNT_ID>:role/simplechat-shared-bedrock"
            }
        }

      + ephemeral_storage (known after apply)

      + logging_config (known after apply)

      + tracing_config (known after apply)
    }
```

- STEP 4 の apply の最後の行：`Apply complete! Resources: 36 added, 0 changed, 0 destroyed.`（約 3 分）
- STEP 4 の `cloudfront_distribution_id`：`E34PPUW9HJ6LAO`
- STEP 5 のログイン前の API の結果（`curl` の 1 行目）：`HTTP/2 401`（本文は `{"message":"Unauthorized"}`）
- STEP 5 の Lambda のログ（STEP 5 の手順 7 のコマンドで表示された行）：

```text
2026-12-07T06:45:58.879000+00:00 2026/12/07/[$LATEST]cae7f68506714844aaec0cd32a1cb068 Using model: us.amazon.nova-lite-v1:0
2026-12-07T06:46:04.683000+00:00 2026/12/07/[$LATEST]cae7f68506714844aaec0cd32a1cb068 Bedrock response: {"output": {"message": {"content": [{"text": "豚肉を生で食べることは、一般的には推奨されません。…（略）"}], "role": "assistant"}}, "stopReason": "end_turn", "usage": {"inputTokens": 12, "outputTokens": 330, "totalTokens": 342, "cacheReadInputTokenCount": 0, "cacheWriteInputTokenCount": 0}}
2026-12-07T06:46:04.686000+00:00 2026/12/07/[$LATEST]cae7f68506714844aaec0cd32a1cb068 REPORT RequestId: 4473d150-ce5e-483c-857c-6ab2cf2a5d92	Duration: 7533.45 ms	Billed Duration: 7877 ms	Memory Size: 128 MB	Max Memory Used: 92 MB	Init Duration: 343.52 ms
```

- 気づき・疑問：
  - STEP 1 の Bedrock の確認では `ThrottlingException`（`Too many tokens per day`）が出た。自分のアカウントにはまだ Bedrock の枠がなく、Lambda のログにも `Switching to the shared Bedrock role (temporary, for lecture 7)` の行が出ていて、回答は運営の共有の Bedrock から返っていた。
  - plan の Lambda の権限は `bedrock:InvokeModel`・`bedrock:InvokeModelWithResponseStream`・`sts:AssumeRole` の 3 つだけで、削除・置き換えは 0 件だった。apply の前に、この 2 点と作られるリソースの種類を確かめた。
  - 1 回の質問で Lambda の実行時間は約 7.5 秒で、ほとんどが Bedrock の応答待ちだった。タイムアウト 30 秒・API Gateway の上限 29 秒に対して、長い回答や混雑時の余裕はあまり大きくない。
  - ログイン前の API は 401 で、API Gateway が Cognito のトークンを確かめて止めているので、Lambda のログには出なかった。

## 宿題

<!-- 基礎・実装・発展1・発展2の順に進め、できたところまで書いて提出します。 -->

- どこまで進んだか：基礎
- やったこと：演習の STEP 5 までを終え、ログ・公開範囲・構成（`terraform state list`）を確かめ、推論の月額を試算した。
- 基礎の記録（動作・公開範囲・構成・月額試算。実装・発展1・発展2 は下の欄に書きます）：
  - **動作**：2026-12-07 06:45:58（UTC）に画面から質問 1 回。使ったモデルは `us.amazon.nova-lite-v1:0`（共有の Bedrock に切り替えて実行）。トークン数は入力 12・出力 330（`stopReason` は `end_turn`）。Lambda の実行時間は 7,533 ms（課金 7,877 ms、コールドスタートの `Init Duration` 344 ms を含む）、メモリは 128 MB 中 92 MB。
  - **公開範囲**：
    - 画面の URL（CloudFront）は誰でも開けるが、表示されるのはログイン画面だけ。画面ファイルの S3 バケットは一般公開を禁止していて、CloudFront からだけ読める（Origin Access Control）。
    - サインアップはできない（画面に Create Account がなく、Cognito で管理者だけがユーザーを作る設定）。ログインできるのは `allowed_emails` に書いた 1 アドレスだけ。
    - API（API Gateway の `/chat`）は URL を知っていれば誰でも呼べるが、Cognito のトークンがないと 401 で止まり、Lambda も Bedrock も呼ばれない。ログインしないと、質問を送ることも回答を得ることもできない。
  - **構成**（`terraform state list` は 44 行。うち data が 8、リソースが 36）：

    | 役割 | 対応するリソース |
    |---|---|
    | 画面の配信（CDN） | `aws_cloudfront_distribution.website`、`aws_cloudfront_origin_access_control.website` |
    | 画面ファイルの保存 | `aws_s3_bucket.website` と、その `_policy`・`_public_access_block`・`_cors_configuration`、`aws_s3_object.index_html`・`config_js`・`frontend["assets/…"]`（2 つ） |
    | 利用者の認証 | `aws_cognito_user_pool.chatbot`、`aws_cognito_user_pool_client.chatbot`、`aws_cognito_user.allowed[0]` |
    | API の入口 | `aws_api_gateway_rest_api.chatbot`、`_resource.chat`、`_method`（3）、`_integration`（3）、`_authorizer.cognito`、`_deployment.chatbot`、`_stage.prod`、CORS の応答など |
    | アプリの処理 | `aws_lambda_function.chat`、`aws_lambda_permission.api_gateway`、`aws_iam_role.chat_lambda` |
    | 回答の生成（権限） | `aws_iam_role_policy.chat_lambda_bedrock`（Bedrock の呼び出しと共有ロールの引き受け） |
    | ログ | `aws_cloudwatch_log_group.chat_lambda`、`aws_iam_role_policy_attachment.chat_lambda_basic` |

  - **月額試算（推論）**：
    - 前提：利用者 100 人 × 1 日 10 回 × 20 日 = 月 20,000 回。1 回あたりは今回のログの入力 12・出力 330 トークン。
    - 単価：Amazon Nova Lite、us-east-1、オンデマンドで、入力 $0.00006／1K トークン、出力 $0.00024／1K トークン（AWS の料金データ `AmazonBedrock` の us-east-1 の価格表、2026-12-04 公開版で確認）。
    - 1 回あたり = 12 × 0.00006/1000 + 330 × 0.00024/1000 = $0.0000007 + $0.0000792 ≒ $0.00008
    - **月額 ≒ 20,000 × $0.00008 ≒ $1.60**（出力が 99% を占める）
    - 会話を続けると、それまでの会話が入力に足される。仮に 1 回あたりの入力が平均 1,000 トークンになっても、入力分は月 $1.20 増えて約 $2.8 にとどまる。費用は、入力より回答の長さ（出力）で決まる。
    - 推論以外：Lambda は 1 回あたり 0.125 GB × 約 7.9 秒 ≒ 1 GB 秒で、月 20,000 GB 秒ほど。Lambda・API Gateway・CloudFront・S3・CloudWatch Logs の単価は今回は確かめておらず、無料利用枠を引く前の金額は計算していない。
- AI ツールを使った箇所と、自分で確かめた範囲：
  - Claude Code に、記録用のスクリプト（`lectures/07/run_basic.sh`）の作成、Codespaces でのコマンド実行（state 用バケットの作成・ビルド・plan・apply・ログと state の取得）、料金データからの単価の取り出し、この文章の下書きをさせた。
  - 自分で行ったこと：AWS へのログインの承認、plan の内容（作成 36・削除 0、Lambda の権限）を確かめたうえでの apply の承認、招待メールの仮パスワードでの画面へのログインと新しいパスワードの設定、画面からの質問と回答の確認。
- 気づき・疑問：
  - 月額で見ると、推論の費用はとても小さかった。モデルの単価より、回答の長さと Lambda の待ち時間（Bedrock の応答を待つ間も Lambda は課金される）の方が効きそうだと感じた。
  - 自分のアカウントで Bedrock を使えないとき、共有のロールに自動で切り替わる仕組みは便利だが、ログを見ないと切り替わったことに気づかない。本番では、切り替えたことを監視で分かるようにする必要があると思う。

### 実装 の記録

<!-- 実装まで進んだら書きます。 -->

- 変更したところと理由：
- plan の差分（最後の行と、変わるリソース）：
- 変更の前後の結果（同じ質問での違い）：
- 戻し方と、戻した結果：

### 発展1 の記録

<!-- 発展1 まで進んだら書きます。API キーは書きません。 -->

- 接続先と、使ったモデル：
- API の仕様（認証・リクエストとレスポンスの形）：
- API キーの渡し方：
- 観測した失敗と、その原因・修正の根拠：
- 動作の結果（Lambda のログなど）：
- 元に戻した結果（発展2 に進む場合。plan の最後の行と、ログの `Using model:`）：

### 発展2 の記録

<!-- 発展2 まで進んだら書きます。plan やログは、必要な部分を貼り付けてかまいません（アカウント ID・メールアドレスは伏せます。plan は STEP 3 の手順 5 のコマンドの結果から貼ります）。 -->

- 2-1 判断の基準（Green を出す前に決めたもの）：
- 2-1 Green の変更：
- 2-1 各段階の plan の最後の行（エイリアス化・カナリア・切り替え・切り戻し）：
- 2-1 カナリアの結果（バージョンごとの回数、ログで見た違い）：
- 2-1 切り替えたか、切り戻したか、その理由：
- 2-1 切り戻しにかかった時間：
- 2-1 Terraform を通さずに切り戻したときの plan と、どちらにそろえたか：
- 2-2 使った AI と、指示（貼り付け）：
- 2-2 ① デプロイの報告と、自分の判断：
- 2-2 ② カナリアの状況の報告と、自分の判断：
- 2-2 ③ 切り替えの報告と、自分の判断：
- 2-2 AI の誤り・ルールに反した動き、自分で行った 2-1 との違い：

## 片付け

<!-- 宿題まで書き終え、もう AWS を使わないと決めたときに片付けて、この欄を書いて push します。
     期限を過ぎても発展を続ける場合は「後で行う」を選んで予定の時期を書き、片付けたらこの欄を書き直して push します。 -->

- 片付けの状況：済（2026-12-07）
- `terraform destroy` の最後の行：`terraform plan -destroy -out=destroy.tfplan` で `Plan: 0 to add, 0 to change, 36 to destroy.` を確かめてから、その計画を適用した。最後の行は `Apply complete! Resources: 0 added, 0 changed, 36 destroyed.`（約 3 分 20 秒）。`terraform state list` は 0 件。
- state 用のバケットの削除（`delete-state-bucket.sh` の最後の行。バケット名に含まれるアカウント ID は伏せます）：`バケット simplechat-tfstate-<ACCOUNT_ID>-us-east-1 を削除しました。`
- 残っていないことの確認：AWS CLI で、名前が `simplechat` で始まる S3 バケット・Lambda 関数・API Gateway・Cognito のユーザープール・CloudWatch Logs のロググループと、CloudFront の配信がどれも 0 件であることを確かめた（マネジメントコンソールでは見ていない）。
