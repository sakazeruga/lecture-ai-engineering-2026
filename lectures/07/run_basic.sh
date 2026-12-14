#!/usr/bin/env bash
# 第7回 演習 STEP 2〜5 と宿題（基礎）を、段階ごとに実行して記録する。Codespaces で使う。
#
# 前提：STEP 1 の aws configure sso / aws sso login を済ませ、次を実行してあること
#   export AWS_PROFILE=lecture-practical-ai-engineering
#
# 使い方（リポジトリ直下で、上から順に）:
#   bash lectures/07/run_basic.sh plan <自分のメールアドレス>   # STEP 2・3：state 用バケット、ビルド、plan
#   bash lectures/07/run_basic.sh apply                          # STEP 4・5：apply、output、ログイン前の curl
#   （ブラウザでログインして、短い質問を 1 つ送る）
#   bash lectures/07/run_basic.sh check                          # STEP 5 のログ、宿題の構成（state list）
#   bash lectures/07/run_basic.sh destroy                        # 片付け（提出のあと）
#
# 記録は lectures/07/runs/ に保存する。アカウント ID・メールアドレス・URL の ID は伏せ字にしてから書く。

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
TF="${ROOT}/simplechat/terraform"
OUT="${ROOT}/lectures/07/runs"
mkdir -p "${OUT}"

mask() {
  sed -E \
    -e 's/\b[0-9]{12}\b/<ACCOUNT_ID>/g' \
    -e 's/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]+/<EMAIL>/g' \
    -e 's#https://[a-z0-9]+\.cloudfront\.net#https://<CLOUDFRONT>.cloudfront.net#g' \
    -e 's#https://[a-z0-9]+\.execute-api#https://<API_ID>.execute-api#g' \
    -e 's/us-east-1_[A-Za-z0-9]+/us-east-1_<POOL_ID>/g'
}

need_profile() {
  if [ -z "${AWS_PROFILE:-}" ]; then
    echo "AWS_PROFILE が未設定です。export AWS_PROFILE=lecture-practical-ai-engineering を実行してください" >&2
    exit 1
  fi
  aws sts get-caller-identity --query Account --output text >/dev/null
}

cmd_plan() {
  local email="${1:?メールアドレスを引数に渡してください（例: bash lectures/07/run_basic.sh plan you@example.ac.jp）}"
  need_profile
  local account
  account="$(aws sts get-caller-identity --query Account --output text)"
  echo "== 実行先のアカウント（末尾4桁）: ****${account: -4}"
  arn="$(aws sts get-caller-identity --query Arn --output text)"
  case "${arn}" in *AWSReservedSSO_Student_*) echo "== ロール: Student（OK）";; *) echo "想定外のロールです。止めます" >&2; exit 1;; esac

  echo "== STEP 1 の手順 5：Bedrock を呼べるか（失敗しても続ける）"
  aws bedrock-runtime converse --model-id us.amazon.nova-lite-v1:0 \
    --messages '[{"role":"user","content":[{"text":"Hello"}]}]' \
    --query 'output.message.content[0].text' --output text 2>&1 | mask | tee "${OUT}/00_bedrock_check.txt" || true

  echo "== STEP 2：state 用バケット"
  "${ROOT}/simplechat/scripts/setup-state-bucket.sh" 2>&1 | mask | tee "${OUT}/01_state_bucket.txt"

  echo "== STEP 2：画面のビルド"
  (cd "${ROOT}/simplechat/frontend" && npm ci && npm run build) > "${OUT}/02_build.txt" 2>&1
  tail -n 5 "${OUT}/02_build.txt"

  echo "== STEP 3：terraform.tfvars を作る"
  cd "${TF}"
  if [ ! -f terraform.tfvars ]; then
    cp terraform.tfvars.example terraform.tfvars
  fi
  sed -i -E "s|^# allowed_account_ids = .*|allowed_account_ids = [\"${account}\"]|" terraform.tfvars
  sed -i -E "s|^allowed_emails *= .*|allowed_emails = [\"${email}\"]|" terraform.tfvars

  echo "== STEP 3：init / fmt / validate / plan"
  terraform init -input=false -backend-config=backend.hcl 2>&1 | mask > "${OUT}/03_init.txt"
  tail -n 3 "${OUT}/03_init.txt"
  terraform fmt -check && echo "fmt -check: OK"
  terraform validate
  terraform plan -input=false -out=day7.tfplan > /dev/null
  terraform show -no-color day7.tfplan | mask > "${OUT}/04_plan.txt"
  grep -E '^Plan:' "${OUT}/04_plan.txt"
  echo
  echo "== Lambda に許可される操作"
  grep -oE '"(bedrock|sts):[A-Za-z]+"' "${OUT}/04_plan.txt" | sort -u
  echo
  echo "plan を lectures/07/runs/04_plan.txt に保存しました（伏せ字済み）。"
  echo "作成（add）だけで、削除・置き換えがないことを確かめたら、次を実行してください:"
  echo "  bash lectures/07/run_basic.sh apply"
}

cmd_apply() {
  need_profile
  cd "${TF}"
  echo "== STEP 4：apply（3〜5 分かかります）"
  terraform apply -input=false day7.tfplan 2>&1 | mask > "${OUT}/05_apply.txt"
  grep -E '^Apply complete' "${OUT}/05_apply.txt"
  terraform output -no-color | mask > "${OUT}/06_output.txt"
  grep -E 'cloudfront_distribution_id|model_id|chat_lambda_function_name' "${OUT}/06_output.txt"

  echo "== STEP 5：ログインせずに API を呼ぶ（401 になるはず）"
  curl -s -i -X POST "$(terraform output -raw chat_api_endpoint)" \
    -H 'Content-Type: application/json' \
    -d '{"message":"hello","conversationHistory":[]}' | mask > "${OUT}/07_curl_401.txt" || true
  head -n 1 "${OUT}/07_curl_401.txt"

  echo
  echo "公開 URL（answer.md やチャットには貼らない）:"
  terraform output -raw cloudfront_url; echo
  echo "メールの仮パスワードでログインし、新しいパスワードを決めて、短い質問を 1 つ送ってください。"
  echo "回答が返ったら、次を実行してください:"
  echo "  bash lectures/07/run_basic.sh check"
}

cmd_check() {
  need_profile
  cd "${TF}"
  local fn
  fn="$(terraform output -raw chat_lambda_function_name)"
  echo "== STEP 5：直近 30 分の Lambda のログ"
  aws logs tail "/aws/lambda/${fn}" --since 30m \
    --filter-pattern '?"Using model" ?"Bedrock response" ?REPORT ?Switching ?Error' 2>&1 | mask | tee "${OUT}/08_logs.txt"
  echo "== 宿題（構成）：terraform state list"
  terraform state list | mask | tee "${OUT}/09_state_list.txt" | wc -l
  echo
  echo "記録を lectures/07/runs/ に保存しました。伏せ字になっていることを確かめてから commit・push してください:"
  echo "  git add lectures/07/runs lectures/07/run_basic.sh && git commit -m '第7回 実行記録' && git push -u origin lec07"
}

cmd_destroy() {
  need_profile
  cd "${TF}"
  echo "== 片付け：削除される対象"
  terraform plan -destroy -input=false -no-color | grep -E '^Plan:'
  # 確認の yes は自分で入力する（-auto-approve は使わない）
  terraform destroy
  echo "Destroy の最後の行を answer.md に書いてください（上の表示から）"
  cd "${ROOT}"
  echo "== state 用バケットの削除（バケット名の入力を求められます）"
  ./simplechat/scripts/delete-state-bucket.sh
}

case "${1:-}" in
  plan) shift; cmd_plan "$@" ;;
  apply) cmd_apply ;;
  check) cmd_check ;;
  destroy) cmd_destroy ;;
  *) sed -n '2,16p' "$0"; exit 1 ;;
esac
