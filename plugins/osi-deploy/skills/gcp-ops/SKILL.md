---
name: gcp-ops
description: |
  Claude から GCP を REST 経由で操作する（gcp_health_check / gcp_api / bq_query）。
  BigQuery 検証・Cloud Run デプロイ・API 有効化・IAM・Resource Manager などを CLI
  不要で実行する。「BigQuery を叩いて」「Cloud Run にデプロイ」「API を有効化して」
  「gcloud 相当のことをして」「Google Cloud をつないで」「GCP の設定も任せたい」で発動。
  つなぐのは鍵なし（gcp_connect・AI 用のフォルダの中だけ）。消す・止める呼び出しは本人がポータルで承認したときだけ動く（1 回目はリンクが返る）、bq は既定 read-only。
requires_connectors:
  - server: AI_OSI_URI_Deploy
# 手元が要る準備（get_skill が「手元の準備」の節を出す。導入手順は osi-core:local-setup）
local_setup: [ext-deploy]
# スキルの一覧（つないだときに Claude に渡す）に出す短い用途
label: GCP・BigQueryの操作
---

# GCP 操作（atomic・REST / CLI 不要）

「AI OSI URI Deploy」拡張（v1.11.0 以降）が提供する GCP ツールで、Claude から GCP を直接操作する。
拡張内で SA 鍵から OAuth トークンを発行し **REST API を直接叩く**ため、gcloud/bq/terraform の
インストールは不要。GitHub/Vercel と同じ「鍵を入れたら即動く」運用。

> つながりは **鍵なし（IDフェデレーション・道具 `gcp_connect`）が先**、無ければ鍵（JSON）。
> 未設定・初回設定の権限が足りないときは「つなぐ（初回だけ）」節へ。鍵はチャットに貼らない。

---

## 使えるツール（拡張が提供）

| ツール | 用途 | 安全ゲート |
| --- | --- | --- |
| `gcp_health_check` | 認証疎通・SA・既定プロジェクト確認 | 読み取りのみ |
| `gcp_api` | 任意の Google REST API を直接呼ぶ汎用ツール（Cloud Run / Service Usage / IAM / Resource Manager 等） | DELETE・`:delete`/`:stop`/`:disable` は、1 回目に本人の承認リンクが返る。本人が押したあと同じ引数で呼び直すと 1 回動く |
| `bq_query` | BigQuery クエリ（集計・数字一致の検証） | 既定 read-only。DML/DDL は `allow_write:true` |
| `gcp_secret_put`（URL のコネクタのみ） | 鍵設定に預けた AI の鍵（anthropic / openai / typesafe）を、値を会話に出さずに Secret Manager へ入れる。`accessor` に Cloud Run の実行アカウントを渡すと読む権限も付ける | 値は返さない。AI の鍵以外は入れられない |

MCP 名は `mcp__AI_OSI_URI_Deploy__gcp_health_check` / `gcp_api` / `bq_query`。

---

## 標準ワークフロー

```
1. gcp_health_check で認証とプロジェクトを確認（未設定ならセットアップへ誘導）
2. 目的に応じて:
   - データ検証     → bq_query（SELECT で数字一致を確認）
   - 単発の REST 操作 → gcp_api（API 有効化 / Cloud Run デプロイ / リソース取得）
3. 消す・止める操作（DELETE 等）は対象を本人に見せ、道具が返す承認のリンクを本人に開いて押してもらう → 押したと言われたら同じ引数で呼び直す
4. 結果（URL・件数・レスポンス）を要約して返す
```

---

## gcp_api の使い方（汎用なので「叩き先」を知っておく）

`gcp_api` は URL を指定して任意の Google REST API を呼ぶ。`{project}` は GCP_PROJECT に置換される。
よく使う代表エンドポイント:

**API を有効化する（Service Usage）**
```
gcp_api(method="POST",
  url="https://serviceusage.googleapis.com/v1/projects/{project}/services/run.googleapis.com:enable")
```
（BigQuery=bigquery.googleapis.com、Cloud Run=run.googleapis.com、Vertex=aiplatform.googleapis.com 等）

**Cloud Run のアプリに AI の鍵を渡す（Secret Manager）**
```
gcp_secret_put(secret_id="my-app-ANTHROPIC_API_KEY", from_key="anthropic", project="<project>",
  accessor="my-app@<project>.iam.gserviceaccount.com")
```
→ Cloud Run 側は環境変数 `ANTHROPIC_API_KEY` をこのシークレットの `latest` から読む設定にする。鍵の値を本人に貼ってもらわない。
（Vercel なら `vercel_set_env` の `from_extension` が同じ役目）

**Cloud Run サービス一覧 / 取得（Run Admin v2）**
```
gcp_api(url="https://run.googleapis.com/v2/projects/{project}/locations/asia-northeast1/services")
```

**Cloud Run にデプロイ（イメージ指定で作成・更新）**
```
gcp_api(method="POST",
  url="https://run.googleapis.com/v2/projects/{project}/locations/asia-northeast1/services",
  query={ "serviceId": "my-api" },
  body={ "template": { "containers": [ { "image": "asia-northeast1-docker.pkg.dev/{project}/repo/my-api:latest" } ] } })
```
（更新は同 URL の services/my-api に PATCH。最上位の項目は `updateMask` でその項目だけを送る。外から誰でも開けるようにするには `invokerIamDisabled: true`（gcloud なら `--no-invoker-iam-check`）。会社の決まりで `allUsers` への `run.invoker` 付与はできない）

**BigQuery データセット作成**
```
gcp_api(method="POST",
  url="https://bigquery.googleapis.com/bigquery/v2/projects/{project}/datasets",
  body={ "datasetReference": { "datasetId": "my_dataset" }, "location": "asia-northeast1" })
```

**プロジェクト確認（Resource Manager）**
```
gcp_api(url="https://cloudresourcemanager.googleapis.com/v1/projects/{project}")
```

> 迷ったら「GET で一覧/取得 → 中身を見て → POST/PATCH で作成/更新」。削除は最後、必ず本人のポータルでの承認のあと。

**アプリを Cloud Run に移す・新しく載せるとき**は、先に `references/cloud-run-move-checklist.md` を読む（環境変数の抜け、設定の丸ごと書き換えで 403、`/healthz` が Google 側で 404、前のホストの自動反映が残る、などの防ぎ方と、反映のたびに設定のずれを確かめる型）。

**常時動く・重い処理をするアプリ（録画・動画加工・定期処理）を Cloud Run に載せる／他のホストから移すとき**は、
先に `references/cloud-run-long-running.md` を読む（メモリ超過で落ち続ける、マウント先に動画が書けない、
32MiB を超える応答が返らない、移した後に保存先がずれる、大きさの取りすぎで費用が倍になる、の防ぎ方）。

---

## bq_query の使い方

```
bq_query(sql="SELECT SUM(revenue) AS sales FROM `{project}.my_dataset.kpi_weekly`")
```
- 既定 **read-only**。集計・検証はこれで足りる。
- 書き込み/DDL（CREATE VIEW 等）は `allow_write:true` を明示し、理由を述べてから。
- `max_bytes_billed` で課金スキャン量に上限（既定 1GB）。

---

## ガードレール（絶対厳守）

- **破壊的呼び出し（DELETE / `:delete` / `:stop` / `:disable`）は対象を列挙し、道具が返す承認のリンクで本人に押してもらう**。AI が代わりに承認することはできない。
- **bq_query は既定 read-only**。書き込みは `allow_write:true` を明示し最小限。
- **本番データは機密として扱う**。生データを丸ごとチャットに展開しない。スキーマ＋集計結果で扱う。
- **最小権限の SA**。AI が触れるのは AI 用のフォルダの中だけ（上の「つなぐ」）。広すぎる権限を付けない。
- **つながりの持ち主を区別する**。会社のつながりか個人のつながりかを、返事で必ず分けて伝える。
- 認証鍵は拡張（キーチェーン）経由のみ。チャット・ログに出さない。

---

## 当てはめ例：データ分析基盤プロジェクト

| 作業 | このスキルでの叩き方 |
| --- | --- |
| API 有効化（前準備） | `gcp_api` で BigQuery / Run / Vertex の各 API を `:enable` |
| 共通データセット（セマンティック層） | `gcp_api` で BigQuery データセット/ビューを作成 → `bq_query` で「定義通りの数字が出るか」検証 |
| 集計 API（Cloud Run） | コンテナを Artifact Registry に push 後、`gcp_api` で Cloud Run へデプロイ |
| BI フロント本番接続 | フロントを集計 API に結線し `gcp_api` で Cloud Run 配信 |
| 複数データソースの写像 | 各データセットを `bq_query` で確認し、写像 SQL を適用（allow_write は最小限） |

---

## つなぐ（初回だけ）— 鍵なし・AI 用のフォルダの中だけ（2026-12-04〜）

**おすすめは鍵なし。** サービスアカウントの鍵（JSON）を作らせない。鍵は漏れると長く使えてしまい、新しい組織では発行がはじめから止まっていることも多い。

1. 本人が「Google Cloud をつないで」「GCP の設定も任せたい」と言ったら、どのプロジェクトを任せるかを聞き、
   道具 `gcp_connect` に `project` を渡して呼ぶ。
2. 返ってきたコマンドを、**その Google Cloud の管理者（本人）が Cloud Shell に一度だけ貼る**。AI は IAM を変えない。
   コマンドがすること：
   - AI 用のフォルダ `ai-workspace` を作り（今の親の下。上の権限はそのまま）、プロジェクトを入れる
   - AI 用のアカウントに、**そのフォルダの中だけ**で次の権限を付ける（組み合わせの正本は道具側 `AI_WORKSPACE_ROLES`）
     - API の有効化（Service Usage 管理者）
     - サービスアカウントを作る・つなぎを設定する（サービスアカウント管理者。鍵は作れない）
     - つなぎ先を作る（Workload Identity プール管理者）
     - 読むだけ（参照者・権限の読み取り）
   - 道具のサーバーを、**この会社（この人）からの呼び出しのときだけ**信頼するつなぎ（IDフェデレーション。条件は sub に固定）
   - フォルダの中に強いアカウント（オーナー・編集者・Firebase 管理など）があると、AI がそれを借りられてしまうので、
     そのときはアカウントの管理を外し、作る・見るだけにする（`SA=create-only` とそのアカウントが出る）
3. 最後に出る `GCP_WIF_PROVIDER=…` と `GCP_WIF_SERVICE_ACCOUNT=…` を送ってもらい、`gcp_connect` に `provider`・`service_account`・`project` を渡す。
   道具が実際にトークンを出して確かめ、通ったときだけ預ける。
4. 返事では、**会社のつながりか個人のつながりかを必ず分けて伝える**（道具の返事の言い方のまま）。

**AI に渡さないもの（ガードレール）**：オーナー・編集者のような何でもできる権限／プロジェクト全体の権限の付与／
サービスアカウントの鍵の発行／プロジェクトの作成・削除／課金／組織のポリシー／監査ログの設定／フォルダの外。
これが要る操作は、管理者に頼む（AI が代わりの道を探さない）。

**別のプロジェクトも任せたいとき**：`gcp_connect` に別の `project` を渡す。同じコマンドがそのプロジェクトを `ai-workspace` に入れる。
入れる前に、そのプロジェクトに強いアカウントが無いかをコマンドが確かめる。

`gcp_health_check` が、つなぎ方（鍵なし／鍵）・持ち主（会社／個人）と、初回設定ができるか（`setup.can` / `setup.missing`）、
広すぎる権限が無いか（`setup.too_wide`）を返す。足りなければ `gcp_connect` のコマンドに戻る。

### 鍵（JSON）でつなぐ場合（以前の形）

手元の「AI OSI URI Deploy」拡張の設定、またはポータルの「鍵設定」に入力（値はチャットに貼らない）。

| 欄 | 取得元 |
| --- | --- |
| `GCP サービスアカウント JSON` | GCP IAM でサービスアカウントを作成 → JSON 鍵を発行し丸ごと貼る |
| `GCP プロジェクト ID` | 対象プロジェクト ID（例: my-gcp-project） |

権限は上の「AI 用のフォルダ」と同じ考え方で絞る（オーナー・編集者は付けない）。
データの仕事だけなら、プロジェクト限定で `roles/bigquery.dataEditor`・`roles/bigquery.jobUser`、Cloud Run なら `roles/run.admin`・`roles/iam.serviceAccountUser`。
入力後 `gcp_health_check` で `service_account` と `project` が返れば準備完了。

---

## エラー時の挙動

| 症状 | 原因 | 対応 |
| --- | --- | --- |
| health_check で「未設定」 | SA 鍵/プロジェクト未入力 | 拡張設定で入力し直す |
| `PERMISSION_DENIED` (403) | SA のロール不足 | 道具の返事の「足りない権限」を見る。初回設定の権限なら `gcp_connect` のコマンドを管理者に一度貼ってもらう。権限の付与・鍵・課金・監査ログは AI に渡さない決まりなので、その操作は管理者に頼む |
| `... API has not been used / disabled` | API 未有効化 | `gcp_api` で該当 API を `:enable` |
| `Quota exceeded: bytes billed` | スキャン量超過 | `max_bytes_billed` を上げるか SQL を絞る |
| `401 UNAUTHENTICATED` | 鍵が無効/失効 | SA 鍵を再発行し拡張設定を更新 |
