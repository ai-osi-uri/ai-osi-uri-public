---
name: update-deploy
description: |
  「納品されたVercelアプリのCTAを変更」「公開中の .vercel.app でAIのアウトプットが途中で切れるから直して」など既存サイトの修正を扱う。ローカルに無い場合も対象。
  既にデプロイ済みの **Web / SaaS アプリ（Vercel / AWS）** を直して公開し直す（URL だけ渡されたときも）。
  ソース最新化 → 影響範囲の特定 → 修正・事前検証 → push → 自動再デプロイ → smoke test まで一気に進める。「○○アプリを直して」
  「（URL）を直したい」「このアプリを改修したい」「バグ修正して再デプロイ」「公開済みアプリのコードをいじって」
  「もう動いてる Vercel アプリにパッチ当てて」など、**新規作成ではなく既存リポを更新する**依頼で発動する。
  新規作成は `create-app`。**モバイルアプリの更新は
  `mobile-update-deploy`（osi-mobile-deploy）**の担当で、本スキルは扱わない。
requires_connectors:
  - server: AI_OSI_URI_Deploy
    provision: mcpb
  - server: aws-api
    provision: user-install
  - server: cowork
    provision: builtin
  - server: computer-use
    provision: builtin
# 手元が要る準備（get_skill が「手元の準備」の節を出す。導入手順は osi-core:local-setup）
local_setup: [computer]
# スキルの一覧（つないだときに Claude に渡す）に出す短い用途
label: 公開中のアプリを直す
---

# update-deploy — 既存アプリを更新するオーケストレータ

> **Git の道（2026-10-16）**：Git の push・取り込みは**手元の Deploy 拡張の道具（`github_push`・`github_clone`・`github_pull` など）が基本**（差分だけを送るので大きなリポジトリでも軽い）。
> 手元の拡張が必要な場合だけ `osi-core:local-setup` の `references/extension.md` に従う。URL 経由で進める場合は Phase 2 を参照。
> **ほかの会社から共有されたアプリは例外**：手元の拡張は本人の鍵で動くので届かない。最初から URL のコネクタの道具で読む・直す（Phase 1 の Step 1-0）。

`create-app`（旧 deploy-app） が「新規作成」を担うのに対し、本スキルは「既にある GitHub リポ＋
Vercel/AWS のデプロイを、ローカル修正→push→自動再デプロイ→検証」まで貫通する。

## いつ発動するか

- 「○○アプリを直して」「○○のバグ修正」
- 「（アプリの URL）このアプリを改修したい。ここをこう直したい」（URL だけで頼まれても。Phase 1 の Step 1-0 で特定する）
- 「ai-catalog-navigator のアウトプット切れてる」「max_tokens 上げて」
- 「○○のコピー直して再デプロイ」「文言修正して反映」
- Vercel/AWS にすでに公開済みのリポを編集したい全シナリオ

新規 LP/SaaS を 0 から作る依頼（リポ未作成）は `create-app`（旧 deploy-app） を使うこと。

## 最初に変更の影響を判定

[共通の振り分け](../create-app/references/workflow.md) に従い、作業量より利用者・権限・データへの影響で「軽微な修正」「機能追加」を分ける。
試作・営業デモと本番新規の立ち上げは `create-app`。既存の試作を直すときも安全上の要件を下げない。手元だけの修正なら対象のローカル版で Phase 3・5 の該当する検証を行い、クラウド接続・公開は行わない。
調査中に想定外の影響が判明したら区分を見直す。実際の修正と事前検証は承認済みの範囲で進める。既に確定した条件は聞き直さず、依頼範囲を超える変更・公開には先に承認を得る。

[開発記録と分担](../create-app/references/development-flow.md)の `app_flow.py start` で開始。並行作業は `plan dispatch` の割り当てを使い、同条件のローカル検査は `check` を通す。

## ハーネス（必須）

`{OUTPUTS}/update-progress.md` を作成し、各フェーズの結果を evidence 付きで貼る。
見積・要件の該当行に、役割・操作・データの変化・期待結果と検証結果を紐づける。動作確認の証拠なしに「直りました」と報告しない。

---

## 動作要件

必要 mcpb（AI OSI URI Deploy）: >= 1.23.0

## Phase 0: 認証情報・接続状況の確認

1. `health_check` の結果を同一会話・同じ会社と接続で再利用する。未確認、切替、鍵や権限の変更、接続エラー時は確認し直す。
   不足判定の前に Step 1-0 の `list_projects` で対象と所有者を確認する。共有なら持ち主の接続を使い、個人の鍵や拡張を求めない。
2. 対象経路で使う機能と権限を確認する。URL 経由は接続先の道具と引数で判断し、ローカルの `server_version` は求めない。
   ローカル経由は `server_version` が必要版未満・欠落なら更新を案内して中断。`update_available` は一度案内し、`unreachable` は続行。
   GitHub と対象ホスト、必要な場合だけ AI 等の接続を確認。不足時は URL 経由なら `own-keys-setup`、手元なら `setup-deploy-environment`。
3. AWS パスの修正なら `AWS_PROFILE` または `mcp__awslabs_aws-api-mcp-server__call_aws` が利用可能かを確認。

---

## Phase 1: 対象リポ特定

### Step 1-0: まずアプリ一覧で探す（URL・アプリ名だけの頼みでも、最初に必ず）

お客さまは「（アプリの URL）のこのアプリを、ここをこう直したい」とだけ頼む。案件台帳・リポジトリ名・Vercel を
知っている前提で聞き返さない。**Vercel や GitHub を名前で探し回る前に、URL のコネクタの `list_projects` を呼ぶ。**
自分の会社のアプリと、**ほかの会社から共有されたアプリ（`share` 付き）**がここに出る。共有されたアプリは
`list_projects` を通さないと見つからない（自分の会社の鍵・お試しの共用アカウントで探しても、持ち主のアカウントには無い）。

1. 渡された URL・アプリ名を、一覧の各アプリと照らす。合う順に：
   - `public_url` のホスト名と一致する
   - ホスト名の先頭（`https://<name>.vercel.app` や `https://<name>-xxxxxxxxx-<team>.vercel.app` の `<name>`）が、
     `slug`・`resources` の Vercel プロジェクト名・GitHub リポジトリ名（`/` の後ろ）と一致する
     （台帳の `public_url` はデプロイごとの長い URL、お客さまが使うのは短い URL、ということがよくある）
   - アプリ名（日本語の `name`）に、頼まれた言葉が入っている
2. 1 本に決まったら、そのアプリの `resources` から `repo_owner`／`repo_name`（`github_repo`）と Vercel プロジェクト（`vercel_project`）を取る。
   以降の表の推測は使わない。
3. 候補が複数なら、アプリ名で 1 問だけ聞く。
4. **見つからなければ、探し回らずに止まる。** 本人に「このアプリは、あなたのアプリ一覧に出てきません。
   持ち主の会社から共有されていない可能性があります。持ち主（このアプリを作った会社の担当者）に、あなたの会社への共有を頼んでください」と伝える。
   `vercel_list_projects` や GitHub の検索を自分の鍵で続けても、共有されていないアプリは見つからない。

**共有されたアプリ（一覧で `share` が付いている）のとき**
- 道具は持ち主の会社の鍵で動く。本人や本人の会社の鍵は要らない（`health_check` で GitHub・Vercel の鍵が無くても止めない）。
- 手元の Deploy 拡張の道具（本人の鍵で動く）は使わない。**URL のコネクタの道具で進める**：
  読む `github_get_file`／`github_download_folder`、直す `github_put_file`・`github_put_files` または `github_upload_url` → `github_push_folder`（Step 4-1）、
  見張る `vercel_get_project`・`vercel_get_deployment_status`・`vercel_get_build_logs`。
  ローカル拡張の clone・push は飛ばし、Phase 2 の基準版確認と Step 3-4 の検証は行う。
- `share.role` が `view`（見るだけ）なら、読む・様子を見るまで。直す前に「持ち主に『直せる』で共有してもらってください」と伝える。
- 環境変数・鍵・Git 連携（`vercel_connect_git`）・停止・移管は持ち主だけ。要るときは、何が要るかを書いて持ち主への依頼文を作る。

入力（自由文）と Step 1-0 の結果から以下を確定する。読み取れない要素のみ AskUserQuestion で 1 問だけ聞く。

| 項目 | 抽出例 | 推測ヒント |
|---|---|---|
| `repo_owner` | `ai-osi-uri` または個人 username | 既定は GITHUB_ORG / GITHUB_USERNAME |
| `repo_name` | `ai-catalog-navigator` | Vercel プロジェクト名と一致することが多い |
| `repo_url` | `https://github.com/{owner}/{name}` | owner+name から組み立て |
| `branch` | 既定 `main` | 「develop の修正」など明示時のみ変える |
| `host` | `vercel` / `aws` | `health_check` の `vercel.valid` と、対象リポ/プロジェクト名を特定できるかで判定 |
| `vercel_project_id` | `prj_xxx`（host=vercel 時） | `vercel_get_project` で解決 |

Vercel パスの追加情報取得（**ユーザーに聞かず先に AI OSI URI Deploy 拡張自身のツールで引く**。
別立ての standalone Vercel コネクタは使わない — 拡張が自己完結して動くという設計原則に反するため）：

```
vercel_get_project({ project: vercel_project_name または vercel_project_id })
  → link（連携先 repo_owner/repo_name・production_branch）、latest_deployment_id、prod_url を取得
```

`link` が `null`、または `link.repo_owner`/`link.repo_name` が Phase 1 で特定した対象リポと
一致しない場合は「未連携」とみなし、Phase 4 の push 前に `vercel_connect_git` を呼ぶ（後述）。

`latest_deployment_id` は push 前のベースラインとして保持しておき、Phase 4-2 のポーリングで使う。
`vercel_get_deployment_status` の `github_commit_sha` は Phase 5 の「コミット一致検証」で使う。

---

## Phase 2: 最新版の確保

正本は GitHub。対象の所有者・リポ・ブランチと作業開始時のコミット SHA を記録し、統合担当だけが取り込みと反映を行う。
認証の要る操作は接続済みの道具を使い、鍵や認証付き URL を表示しない。

- **ローカル経由**：指定先、`OSI_PROJECTS_DIR` または `~/projects`、旧来の Desktop 配下の順で探す。既存の作業場所は対象リポ・ブランチ、未コミット差分や実行中の Git 操作がないことを確認し、`github_pull`（`ff_only: true`）で最新化する。
  `origin` が取り除かれているときは過去の作業記録から同一性を確認する。別リポ、同一性不明、作業中の差分や未送信コミットがある場合、早送りができない場合は既存作業をそのまま残す。
  適切な作業場所がなければ、書き込み可能な空の別ディレクトリに `github_clone`（`repo_owner`, `repo_name`, `branch`, `dest_dir`）で取得する。
- **URL 経由**：`github_download_folder` の `head_sha` を保持し、その版で編集・検証する。手順は [URL 経由の Git 操作](references/git-via-url-connector.md)。
  小規模な差分や zip が使えない場合は `github_get_file` で特定の版の必要なファイルだけを取得し、対象版を検証できる分離した CI などを使う。検証のために本番ブランチへ直接書き込まない。

---

## Phase 3: 修正対象の特定と編集

### Step 3-1: 不具合タイプの推定

ユーザーの自由文から修正タイプを判別：

| タイプ | 典型シグナル | 探索ヒント |
|---|---|---|
| AI 出力切れ | 「途中で切れる」「アウトプット途切れた」 | `max_tokens` / `max_output_tokens` / `messages.create` |
| AI レスポンス遅延 | 「30秒で落ちる」「504」「タイムアウト」 | `maxDuration` / Edge runtime / streaming |
| 文言修正 | 「コピー直して」「タイトル変更」 | grep で該当テキスト検索 |
| 価格修正 | 「金額を3万円に」 | `price`/`amount`/`STRIPE_PRICE_ID` |
| 環境変数 | 「API KEY 切替」 | `.env.local` ではなく Vercel env を直接更新 |
| バグ修正 | 「○○で500」「クラッシュ」 | `get_runtime_logs` でログ→該当ファイル特定 |

### Step 3-2: 該当箇所を Grep / Read で特定

```
Grep "max_tokens|maxTokens|max_output_tokens" app/api/**
```

該当が複数なら呼び出し元・対象画面・役割から絞り込む。利用者の選択で結果が変わる場合だけ、未決の違いをまとめて聞く。

### Step 3-3: 修正適用

- **軽微な修正**は誤字・余白など動作や判断に影響しない表示と関連テストに限定。未導入のツアーの新設、無関係な読み込み表示・表の高さ・タイムアウトの変更は混ぜない。別の問題は切り分けて記録する。
- **機能追加**は変更画面と共通部分への影響を調べ、読み込み・失敗・空の状態・スクロールを `create-app/references/screen-structure.md` に沿って整える。処理時間の変更は必要性を確認する。
- 既存のガイドが実際とずれるときは台本・歩の配列・`data-tour` の該当部分を同期する。新しい動線は `create-app/references/guide-tour.md` に従う。更新したツアーは最後まで操作して確かめる。
- デザインは既存の `docs/design.md` と [共通のデザイン調査](../create-app/references/design-baseline.md) を再利用する。重要な新規画面・全面刷新時のみ2案を比較し、選んだ1画面をスマホ幅でも確認して合意後に広げる。
- 並行する場合、統合担当が担当者・対象ファイル・依存関係を記録する。同じ基準版から独立した作業だけ並行し、共有ファイル・DB・統合・公開は順番に扱う。複数ファイルの変更は `update-progress.md` に差分の要約を残す。

### Step 3-4: 公開前の検証（全経路で必須）

公開しない変更では手元の設定名・テスト環境で照合し、本番への反映と未確認事項を区別する。

1. 統合後の対象版で関連テスト、型検査、lint とビルドをリポの手順で実行する。同じ版・同じ条件の合格記録は再利用する。変更の再現・修正・関連機能への影響を確認する。型検査が存在しない静的ページ等は理由を残し、構文・表示・リンクを検証する。
2. 検証済みの設定一覧があれば設定名・参照先・配布先の差分を確認し、変更がないことを確認できた範囲は再利用する。初回や差分不明時はコード全体の環境変数名と参照先を洗い出す。設定の別名や動的参照も確認し、自動提供分を区別する。公開先の設定名（Vercel は `vercel_list_env` の production）と照合し、名前・使用箇所・有無・未設定時の動作を記録する。値は表示しない。無言で機能が止まる場合も不足に数える。
3. 既存の失敗・不足も区別して記録し、無視しない。必要な設定は権限と承認の範囲内で、対応している非表示の連携機能からまとめて設定する。中継（`ai_relay`・`mail_relay` 等）は道具が対応する引数を確認し、コードが `*_BASE_URL` を読んでいるかも確認する。共有先で照合できない場合は持ち主の確認結果を得る。
4. コマンド・終了結果・設定の照合表を `update-progress.md` に残す。失敗・不足・未検証が残れば公開を止める。依頼外の問題を勝手に書き換えない。修正・再統合したら対象版で検証し直す。

---

## Phase 4: push → 自動再デプロイ

統合担当が公開条件・同意・予定版を照合してから公開する。受付後に配布IDを記録し、待ち時間は別の担当に独立した作業を割り当てても監視を続ける。配布先の版と実動を照合して `plan confirm`、全工程の完了後に `finish --verified`。[再開方法](../create-app/references/development-flow.md)に従い、不明な状態で再送しない。

### Step 4-0: 統合担当が公開直前に確認

- 対象・承認範囲・検証した差分と一致し、秘密情報や他の人の作業を含まないことを確認する。リモートの先頭が基準版から変わっていたら再統合し、Step 3-4 に戻る。
- ローカルでは `git status --porcelain` と未送信コミットも確認する。`github_push` は全差分を追加しロックを処理するため、他の作業・Git 操作・ロックがある場合は実行せず、原因を確認する。ロックを一律に移動・削除しない。
- 変更が既に反映済みなら重ねて push せず Phase 5 で確認する。検証済みの未送信コミットだけならそのまま送る。差分を作るためのファイルを足さない。設定だけの変更は対象版を確認し、必要な再デプロイにまとめる。
- URL 経由で zip を送る場合は `github_push_folder` の `dry_run` で変更・削除内容を確認する。部分更新は `mirror:false`。

### Step 4-0.7: 未連携なら push 前に Git 連携を張る（host=vercel・必須）

Phase 1 で `link` が `null`、または対象リポと不一致だった場合、**push（Step 4-1）より前に**
`vercel_connect_git` を呼ぶ。連携が無いまま push しても自動デプロイの Webhook が飛ばず
「push したのに本番に反映されない」事故になるため、順序を守ること。

```
vercel_connect_git:
  project: {vercel_project_id または vercel_project_name}
  repo_owner: {repo_owner}
  repo_name: {repo_name}
```

- `already_connected: true` → 何もせず Step 4-1 へ。
- `already_linked_to` が返る（別リポに連携済み） → **`force_relink` で押し切らない**。
  対象を取り違えている可能性が高いため、ユーザーに確認してから再実行する
  （「やってはいけないこと」参照）。
- `needs_github_app_grant: true` → 許可 URL を提示して中断、許可後に再実行。

### Step 4-1: 検証済みの差分を反映

URL 経由は変更量と接続に応じて次のどちらかを使う。基準版が変わったら上書きせず再統合・再検証。反映先の `commit_sha` を記録する。

- 小規模な変更や zip が使えない場合、1ファイルの更新は `github_put_file` に取得時の `sha` を付ける。複数ファイルなら専用作業ブランチに `github_put_files` でまとめ、統合直前に元の版・差分・検証結果を確認する。
- zip の場合は事前確認と同じ `upload_id`・ブランチ・`mirror`・`expected_head_sha` を指定し `github_push_folder` を `dry_run:false` で実行する。

ローカル経由は以下を使い、コミット結果と検証した差分の一致を確認する。

```
mcp__AI_OSI_URI_Deploy__github_push:
  work_dir: <ローカル clone path>
  repo_owner: {repo_owner}
  repo_name: {repo_name}
  branch: {branch}
  allow_empty_commit: false  # 未コミット差分を送る場合。検証済みコミットだけを送る場合は true
  commit_message: "fix: <要約> (update-deploy)"
```

`commit_message` は Conventional Commits 推奨（`fix:` / `chore:` / `feat:`）。

### Step 4-2: Vercel 自動デプロイ監視（host=vercel）

```
Phase 1 で保持した latest_deployment_id と異なる ID が
vercel_get_project の latest_deployment_id に現れるまでポーリング（10s 間隔、最大 2 分）。
  → 現れない場合: 連携直後で反映が遅れている可能性、または push が本当に
    対象ブランチへ届いたかを疑い、github_push の結果と vercel_get_project の
    link を再確認する。
新しい deployment_id が確認できたら vercel_get_deployment_status を 10s 間隔で
polling（最大 5 分）。
ERROR/CANCELED → vercel_get_build_logs で末尾取得 → 自動修正ループ（最大 3 回）
  原因を特定して修正 → Step 3-4 から再検証 → 再反映。変更のない再試行はしない。
READY → Phase 5 へ
```

### Step 4-3: AWS パスの場合

```
infra に変更が無ければ ECS の自動デプロイは走らない。
アプリコード変更 → docker build/push → ecs update-service --force-new-deployment
を Claude Code 側で `/create-app` 後の手順（Phase 5-A）を流用。
本スキルは指示の clipboard 投入と監視のみ担当する。
```

---

## Phase 5: 検証（DoD ゲート）

evidence なしに完了宣言しない。以下を `update-progress.md` に貼ってから報告する。

| 検証項目 | 方法 | 合格条件 |
|---|---|---|
| コミット一致 | 反映した SHA（ローカルは `git rev-parse HEAD`、URL は `commit_sha`）と公開版（Vercel は `vercel_get_deployment_status` の `github_commit_sha`）を照合 | 完全一致 |
| デプロイが弾かれていない | `vercel_get_deployment_status` の `state` | **`BLOCKED` でない**（下記参照） |
| 本番反映 | 公開先で変更箇所を実際に操作。認証ページは対象の役割で確認 | 依頼どおり動き、関連する操作も通る |
| AI 修正の場合 | 実際にリクエスト送信、レスポンス全長計測 | 文末が `。` で終わる／JSON が valid／指定文字数届く |
| smoke test | `app-smoke-test` skill 呼び出し | 全項目 PASS |
| Supabase 結合 | `app-smoke-test` の PostgREST probe | `PGRST200` なし |
| 環境変数 | Phase 5.1 の突き合わせ（コードが読む名前 ↔ `vercel_list_env`） | 足りない 0 |

### Phase 5.1: 本番設定と実動作の確認（必須）

Step 3-4 の設定名の表を再利用し、対象の公開版・本番環境で不足がないことを確認する。不足や食い違いがあれば Step 3-4 に戻り、再反映後に再検証する。
メール・AI などの外部連携に影響がある場合だけ、許可されたテスト先で実際の配達・応答まで確認する。同じ版・同じ設定・同じ検証内容なら証拠を共有し、重複送信しない。
確認できなければ影響する機能と理由を報告し、完了扱いにしない。

### `BLOCKED` に注意（Team 配下のとき）

Vercel は Team 配下のデプロイで **commit の作者がそのチームのメンバーか**を検査する。
外れると `state: BLOCKED` になり、こういうエラーが出る。

```
Git author <mail> must have access to the team <TEAM> on Vercel to create deployments
```

**`vercel ls` は BLOCKED を `UNKNOWN` と表示するので気づけない。**
必ず `vercel_get_deployment_status`（deployments API）か管理画面で `state` を見ること。

初回の `create-app` は API 経由で作るため通り、**2回目以降の
`github_push` → 自動デプロイだけが止まる**という出方をする。
出たら、実際の作業者の Git 連携・チーム権限を確認して対応する。他の人の名義に変更しない。

---

## Phase 5.3: 安全確認と影響範囲別のレビュー

[共通の振り分け](../create-app/references/workflow.md) と [独立レビュー](../create-app/references/independent-review.md) を適用する。

- **全区分**で変更箇所を実動確認する。Phase 5 の操作結果をそのまま使う。ログインのあるアプリは権限・データの見える範囲と不正アクセス監視の接続を必ず確認する。画面変更がなくても、認証付き API の追加・変更は `create-app/references/access-control.md` のチェック A・B を実行する。
- `/api/health` の `intrusion` が未設定・false なら本人に知らせ、`create-app/references/intrusion-watch.md` に従い、鍵を表示せず接続・確認する。権限や接続が足りず解決できなければ完了としない。
- **軽微な修正**は実動確認の結果を記録。**機能追加**は実装者と独立した1人が変更箇所・影響する共通部分を点検する。**試作・営業デモ**の業務フローは独立した1人が主要操作を点検する。
- **権限・認証・決済など高リスクの変更**は上記より優先し、本番新規同様に独立した2人で点検する。外部レビューが使えない場合は独立した1人で確認し、2人目の未実施と理由を明記する。安全確認は省かない。
- 結果と根拠を `update-progress.md` に残し、修正後は Step 3-4 の検証・反映と、影響箇所の再確認を行う。

---

## Phase 5.5: マニュアルの追随（条件付き・報告前のゲート）

> 実行: `app-manual` スキル

画面・ナビ・ボタン・ログイン・権限・課金・メール・公開 URL・名称・アプリの分割や統合に変更があれば、現物と既存の手順書を照合する。
利用者が参照する説明や画像にずれが出るときだけ、同じ更新で該当部分を直し確認する。手順に影響しない誤字・スタイル調整・内部変更では再生成しない。
手作業で反映した場合も同じ基準を使う。結果を完了報告に残す。

---

## Phase 6: 完了報告

```
✓ update-deploy 完了

リポ: https://github.com/{repo_owner}/{repo_name}
コミット: {short_sha} "{commit_message}"
本番URL: {APP_URL}
変更ファイル: {N} 件
  - {file_path_1}（{要約}）
  - {file_path_2}

検証:
  - コミット一致: ✓ ({sha} = vercel github_commit_sha)
  - 本番反映: ✓ ({実際に確認した操作と結果})
  - smoke test: ✓ ({checks_passed}/{total})

マニュアル: {変更なし / v{n} に更新（{変わった点}）}
レビュー: {区分・実動確認・独立レビュー人数と結果・未実施があれば理由}

ロールバック:
  git -C <dir> revert {sha} && github_push でもう一度
  または Vercel 画面で「直前のデプロイに戻す」
```

---

## エラーハンドリング

| Phase | 失敗 | 対応 |
|---|---|---|
| 0 | 接続不足 | 経路と共有状態を確認し、Phase 0 の該当する案内だけを行う |
| 1 | URL のアプリが `list_projects` に無い | 探し回らず止まる。共有されていない可能性を伝え、持ち主に会社への共有を頼んでもらう（Step 1-0） |
| 2 | clone 権限なし | 対象の会社・共有権限を照合し、不足権限を伝える |
| 2 | 既存の作業中の差分あり | 温存し別の作業場所を使う。取り込みが必要なら本人に確認 |
| 3 | 該当箇所が複数 | 利用者の選択が必要な場合のみ対象を確認 |
| 4 | ロック・差分なし | Step 4-0 に従い、同時操作や無意味な再反映を避ける |
| 4 | `vercel_connect_git` が `already_linked_to` で別リポを返す | 対象リポと現連携先が食い違っている＝別アプリを触ろうとしている可能性が高いため、`force_relink` で押し切らず必ずユーザーに確認してから再実行 |
| 4 | `vercel_connect_git` が `needs_github_app_grant` を返す | 許可 URL を提示して中断、許可後に再実行 |
| 4 | 新 deployment_id がタイムアウトまで現れない | 連携直後の反映遅延、または push が対象ブランチへ届いていない可能性を疑い、`github_push` の結果と `vercel_get_project` の `link` を再確認 |
| 4 | Vercel ビルド失敗 | `vercel_get_build_logs` 取得 → 自動修正ループ（最大 3 回） |
| 4 | 自動修正ループも失敗 | ログを提示して中断、ユーザー判断待ち |
| 5 | smoke test 失敗 | 「コミットは反映済みだが期待通り動いていない」と正直に報告 |

---

## やってはいけないこと

- **`list_projects` を見ずに、URL から Vercel・GitHub を自分の鍵で探しに行かない。** 共有されたアプリは持ち主のアカウントにあり、
  自分の鍵（お試しの共用アカウントを含む）では見つからない。見つからないまま「ソースコードを教えてください」と本人に頼まない。
- 既存リポを **新規 push（force-push）** で上書きしない。`github_push` は通常 push のみに使う。
- 確定した対象外の文言や価格を一括変更しない。
- **コードが読む環境変数と本番の環境変数を突き合わせずに完了と言わない**（Phase 5.1）。足りないものが 1 つでもあれば完了ではない。
- 「コミットされた」「READY になった」だけで「直りました」と顧客に伝えない。**Phase 5 の evidence が揃って初めて完了**。
- AI 機能の `max_tokens` を闇雲に最大化しない（コスト直撃）。**ユーザー要望に合った値**（例: 4096→16384）に留め、根拠を `update-progress.md` に記す。
- AWS パスでインフラ変更（terraform）を本スキルから直接行わない（`tf-state-backend` / `aws-static-deploy` の管轄）
- `vercel_connect_git` が「別リポに連携済み」を返したとき、確認なしに `force_relink:true` で押し切らない。
  対象を取り違えている可能性が高い（別アプリの Vercel プロジェクトを触ろうとしているサイン）。
- Phase 5.3 の区分に必要な独立レビュー・権限確認を省かない。Phase 5.5 で案内と実際の操作が食い違う場合は同じ更新で直す。

---

## 関連スキル

- `create-app`（旧 deploy-app） — 新規アプリ作成（既存リポなしならこちら）
- `gh-create-repo-and-push` — 新規リポ作成 atomic
- `vercel-connect-and-deploy` — 新規 Vercel プロジェクト atomic（本スキルは既存プロジェクトの再デプロイのみ）
- `app-smoke-test` — Phase 5 の検証で呼ばれる
- `app-manual` — 導線が変わったとき Phase 5.5 で呼ばれる（使い方マニュアルの追随）
- `switch-to-live-mode` — Stripe を本番化したいときの専用スキル（本スキルは扱わない）
- `setup-deploy-environment` — 前提となる初期設定

## 鍵が要る場面

登録済みの鍵を再入力させない。不足時は Phase 0 の経路に従い、発行が必要なら `credential-handoff` に目的・設定先・確認方法を引き継ぐ。値を会話に出さず、空の項目を登録済みと数えない。
