---
name: update-deploy
description: |
  既にデプロイ済みの **Web / SaaS アプリ（Vercel / AWS）** を直して公開し直す（URL だけ渡されたときも）。
  ソース最新化 → 局所修正 → push → 自動再デプロイ → smoke test まで一気に進める。「○○アプリを直して」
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
local_setup: [computer, ext-deploy]
# スキルの一覧（つないだときに Claude に渡す）に出す短い用途
label: 公開中のアプリを直す
---

# update-deploy — 既存アプリを更新するオーケストレータ

> **Git の道（2026-10-16）**：Git の push・取り込みは**手元の Deploy 拡張の道具（`github_push`・`github_clone`・`github_pull` など）が基本**（差分だけを送るので大きなリポジトリでも軽い）。
> 入っていなければ、先に入れる（get_skill の頭の「手元の準備」→ `local_tools_status` → 本人が「インストール」を1回押す）。
> 入れられない・断られたとき（ブラウザ版の Claude など）や小さなアプリだけ、URL でつなぐコネクタの `github_upload_url` → `github_push_folder` ／ `github_download_folder` を予備に使う
> （毎回フォルダ全体を zip で送るので 1 回 200MB まで）。手順は references/git-via-url-connector.md。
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

## ハーネス（必須）

`{OUTPUTS}/update-progress.md` を作成し、各フェーズの結果を evidence 付きで貼る。
DoD: smoke test の合格 evidence なしに「直りました」と報告しない。

---

## 動作要件

必要 mcpb（AI OSI URI Deploy）: >= 1.23.0

## Phase 0: 認証情報・接続状況の確認

1. `health_check` を呼び `github.valid: true`、Vercel パスなら `vercel.valid: true`、
   AI 機能修正なら `anthropic.valid: true` を確認。
   あわせてバージョン整合を見る（設計: docs/mcpb-update-notification-design.md）:
   - `server_version` が「必要 mcpb」未満（または欠落）→ **中断**して更新を案内
     （ポータルにログイン → 新しい .mcpb をダウンロード → 開き直し）
   - `update.status: "update_available"` → 止めずに `update.notice` を一言案内
   - `update.status: "unreachable"` → 何も言わずに続行
2. 不足していれば `setup-deploy-environment` を案内して中断。
   **ただし、先に Phase 1 の Step 1-0（`list_projects`）を見る。** 直すアプリが共有されたアプリ（`share` 付き）なら、
   持ち主の鍵で動くので、本人の鍵・手元の拡張が無くても中断しない。
3. AWS パスの修正なら `AWS_PROFILE` または `mcp__awslabs_aws-api-mcp-server__call_aws`
   が利用可能かを確認。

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
  読む `github_get_file`／`github_download_folder`、直す `github_put_files`（数ファイル）か
  `github_upload_url` → `github_push_folder`（多いとき。references/git-via-url-connector.md）、
  見張る `vercel_get_project`・`vercel_get_deployment_status`・`vercel_get_build_logs`。
  Phase 2 のローカル clone・`gh`・`github_push` は通らないので飛ばす。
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

## Phase 2: ローカル clone の確保（clone-or-pull の二分岐）

**原則**: 「無ければ clone、あれば pull」を**毎回必ず**実行する。古い clone のままで
作業を始めると、他者の最新 commit を巻き戻してしまったり、push 時にコンフリクトを
量産する。スキルを横展開すると毎回同じトラブルが再発するので、ここはケチらない。

### 最重要原則：認証が要る git/API は MCP 経由のみ

Claude の bash サンドボックスは **GitHub への認証情報を持たない**。したがって：

- **やってはいけない**: サンドボックスから `git fetch / git pull / git clone` を
  プライベートリポに対して直接実行する（必ず
  `could not read Username for 'https://github.com'` で落ちる）。
- **やってはいけない**: `curl https://api.github.com/repos/.../pulls` のような
  認証必須エンドポイントを叩く（404 や 401 で空振りする）。
- **正しい道**:
  - **push** → `mcp__AI_OSI_URI_Deploy__github_push`（拡張保持の PAT で必ず通る）
  - **fetch/pull/PR一覧/PR作成/コンフリクト確認** → ユーザーのターミナルで
    `gh` を実行してもらい、出力を貼ってもらう（または `gh` の MCP ラッパーがあれば
    そちらを優先）
  - **コードのreadやedit** → `Read` / `Edit` ツール経由（ユーザーのMac上のclone を
    そのまま操作可能。サンドボックスを介さない）

「とりあえず curl してみる」「とりあえず git fetch してみる」は時間の無駄。
最初から MCP かユーザーのターミナルに振り分けること。

### Step 2-1: 既存の clone を探す

> **正本は GitHub リモート。ローカル clone は“そのマシンの作業コピー”**（壊れても再 clone で復旧）。
> 既定の配置は **`~/projects/{repo_name}`**（環境変数 `OSI_PROJECTS_DIR` で上書き可）。

順番に確認：

1. `~/projects/{repo_name}`（**既定。最優先**。`OSI_PROJECTS_DIR` があればそちら）
2. `~/Desktop/{repo_name}` / `~/Desktop/work/{repo_name}`（旧来の置き場の後方互換）
3. それでも無ければユーザーに「ローカル clone はどこですか？」と AskUserQuestion で 1 問

**ガード（他環境でも事故らないため）**:
- Claude では対象パスが**接続（マウント）済み＆書込可能**かを確認。未接続なら `mcp__cowork__request_cowork_directory` で接続を促すか、接続済みフォルダを選ばせる。
- `~/projects` が無ければ作成してよい（`mkdir -p`）。同名で別アプリの clone が在る場合は remote 一致で必ず判別する。

clone を見つけたら `git -C <dir> remote -v` で remote URL を確認し、対象 repo と一致することを検証。
**remote が空（`github_push` 後の PAT入り remote 削除で `origin` が消えていることがある）** の
場合は、Step 2-2.5 で再追加する。一致しなければ「別アプリの可能性」を示してユーザー確認。

### Step 2-2: clone を取得（無かった場合）

**サンドボックスからは clone しない**（プライベートリポは絶対通らない）。ユーザーの
ターミナルで `gh repo clone` を実行してもらう。コマンドは
`mcp__computer-use__write_clipboard` でクリップボードに置き、ユーザーに paste & Enter
を促す。完了したら `mcp__cowork__request_cowork_directory` でフォルダをマウントして
Read/Edit から触れるようにする。

```
mkdir -p ~/projects && cd ~/projects && gh repo clone {repo_owner}/{repo_name}
```
（既定は `~/projects`。チームで別の置き場に揃える場合のみ `OSI_PROJECTS_DIR` を使う）

> サンドボックスの bash から `git clone https://...` を試すのは無意味（必ず認証で
> 落ちる）。試さない。

#### 将来の理想形（mcpb 改修案）

`AI OSI URI Deploy` 拡張に `github_clone_repo` ツールを追加すれば本ステップは MCP 一発で完結する。
追加仕様は `references/mcpb-clone-tool-spec.md` を参照。

### Step 2-2.5: remote が消えていたら再追加

`mcp__AI_OSI_URI_Deploy__github_push` は push 後に PAT 入り remote を削除する仕様。
そのため次回 fetch しようとすると `'origin' does not appear to be a git repository`
で落ちる。**毎回 remote 状態を確認し、空なら再追加する**：

```
test -n "$(git -C <dir> remote)" \
  || git -C <dir> remote add origin https://github.com/{repo_owner}/{repo_name}.git
```

これは認証 URL（PAT 入り）ではなくプレーンな HTTPS。`fetch` / `pull` は macOS の
osxkeychain credential helper（事前に `gh auth setup-git` 済み）が補完してくれる。

### Step 2-3: 最新化（既存 clone があった場合）

サンドボックスから fetch/pull は通らないので、ユーザーのターミナルで実行してもらう
（コマンドを `write_clipboard` で投入）。完了したらサンドボックスから
`git log --oneline -3` でローカルの先頭 commit を確認するだけにする。

```
cd <dir> && git fetch origin && git checkout {branch} && git pull --ff-only
```

ブランチがずれていたり未コミット変更がある場合は停止してユーザー確認（黙って `--force` しない）。
**`pull --ff-only` で失敗した場合**は他者の commit と衝突している可能性が高い。
`git status` と `git log --oneline origin/{branch}..HEAD` で何が手元にあるかを示し、
ユーザーに `merge` / `rebase` / 諦めて re-clone のどれにするか確認する。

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

該当が複数あれば、各箇所をユーザーに提示して「どれを直すか」確認（重要：勝手に全部書き換えない）。

### Step 3-3: 修正適用

Edit ツールで局所修正。原則：

- 1 ファイル 1 関数の最小変更にとどめる
- AI 系の修正なら同時に `maxDuration` も見直す（Vercel default 10s → 60s）
- 変更が複数ファイルにまたがるなら `update-progress.md` に diff サマリを書き出す
- **ローディング表示が欠けていたら、または古いひな型なら、頼まれていなくても同じ更新で足す・入れ替える。** あるかどうかではなく、画面のリンクを押して出るかで見る（古いひな型は聞き耳がふつうの段階で、Next の Link のあいだはバーが一度も出ない。本文の「読み込み中」が上の階の `loading.tsx` だけだと、同じ枠の中の移動では出ない）。 画面遷移の進み具合バー（layout に `NavigationProgress`）、
  本文の「読み込み中…」（`app/loading.tsx`）、ボタンの処理中表示の3つ。ひな型は create-app の
  `references/screen-structure.md`「ローディング表示の入れ方」。足したことは完了報告に1行書く
- **画面を足した・動かした・文言を変えたら、同じ更新でガイドツアーの台本（`docs/tour.md` と歩の配列）と `data-tour` も直す。ガイドツアーが無いアプリなら、頼まれていなくても足す。**
  決まりと部品は create-app の `references/guide-tour.md` と `assets/guide-tour.js`。直したら最後の歩まで進めて確かめ、完了報告に1行書く
- **表・一覧のスクロールする箱が画面の高さからはみ出していたら（下端や横スクロールのつまみが画面の外）、頼まれていなくても同じ更新で収める。**
  やり方は create-app の `references/screen-structure.md`「スクロールする場所の高さ」。直したことは完了報告に1行書く
- **見た目を変える頼み（「デザインが弱い」「UI を直して」など）は、画面から直さない。** 先にリポジトリの `docs/design.md`
  （無ければ create-app の `references/look-and-feel.md` の 1〜3 で作る）を直し、1画面をスマホ幅で撮って見せて OK をもらってから広げる。
  `docs/design.md` の「次の調べ直しの日」を過ぎていたら、流行りを調べ直してから直す

### Step 3-4: ローカル sanity check（任意）

```
cd <dir> && npm run lint --silent 2>/dev/null || true
cd <dir> && npx tsc --noEmit 2>/dev/null || true
```

エラーが出ても続行可能。push 後の Vercel ビルドで最終確認する（自動修正ループ込み）。

---

## Phase 4: push → 自動再デプロイ

### Step 4-0: pre-push hygiene（必須・サンドボックス由来の詰まり予防）

Claude のサンドボックスから `git` を実行すると、ホスト側に
`.git/index.lock` / `.git/HEAD.lock` / `.git/ORIG_HEAD.lock` /
`.git/objects/maintenance.lock` が残ることがある。これらが残った状態で
`github_push` を呼ぶと `fatal: Unable to create '.../index.lock': File exists.`
で必ず失敗するため、**push の直前に必ず以下を実行する**。

```
# サンドボックスでは rm が「Operation not permitted」になることがあるので mv で退避
cd <work_dir> \
  && mv -f .git/index.lock .git/index.lock.old 2>/dev/null \
  ; mv -f .git/HEAD.lock .git/HEAD.lock.old 2>/dev/null \
  ; mv -f .git/ORIG_HEAD.lock .git/ORIG_HEAD.lock.old 2>/dev/null \
  ; mv -f .git/objects/maintenance.lock .git/objects/maintenance.lock.old 2>/dev/null \
  ; true
```

`mv` が通れば lock は実質的に外れる（`*.lock.old` は git からは見えない）。
これを Step 4-1 の前に毎回呼ぶこと。失敗しても続行（`; true` で握り潰す）。

### Step 4-0.5: 空コミット回避（github_push は内部で commit するため）

`github_push` は内部で `git commit` してから push する設計。bash で既に
`git commit` 済みだったり、変更が何も無い状態で呼ぶと `commit` 段で失敗する。

事前に **作業ツリーに 1 件以上の未コミット差分がある** ことを確認する：

```
git -C <work_dir> status --porcelain | head -1
```

何も出ない場合は、ローカルで既に commit 済み → さらに小さな差分（例：
`.deploy-marker` をタッチ）を 1 件追加してから github_push を呼ぶか、
ユーザーに `git push origin <branch>` を一度だけ走らせてもらうかを選ぶ。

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

### Step 4-1: github_push

```
mcp__AI_OSI_URI_Deploy__github_push:
  work_dir: <ローカル clone path>
  repo_owner: {repo_owner}
  repo_name: {repo_name}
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
  典型: 型エラー、import 漏れ、env 不足 → 修正→github_push→再ポーリング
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
| コミット一致 | `git rev-parse HEAD` ↔ `vercel_get_deployment_status` の `github_commit_sha` | 完全一致 |
| デプロイが弾かれていない | `vercel_get_deployment_status` の `state` | **`BLOCKED` でない**（下記参照） |
| 本番反映 | `curl -sf {APP_URL}/{修正ページ}` の中身 grep | 期待文字列が出る |
| AI 修正の場合 | 実際にリクエスト送信、レスポンス全長計測 | 文末が `。` で終わる／JSON が valid／指定文字数届く |
| smoke test | `app-smoke-test` skill 呼び出し | 全項目 PASS |
| Supabase 結合 | `app-smoke-test` の PostgREST probe | `PGRST200` なし |
| 環境変数 | Phase 5.1 の突き合わせ（コードが読む名前 ↔ `vercel_list_env`） | 足りない 0 |

### Phase 5.1: 環境変数の突き合わせ（必須ゲート）

**コードが読む環境変数が、本番の Vercel（など公開先）に全部入っているかを、完了と言う前に突き合わせる。** 足りないと、画面は開くのにメールが「未送信（設定なし）」で止まる・AI が答えない、のように静かに壊れる（2026-12-17：アプリのメールが RESEND_API_KEY・送り先の未設定で止まっていた）。

1. コードが読む名前を全部出す：`grep -rhoE "process\.env\.[A-Z0-9_]+|process\.env\[\"[A-Z0-9_]+\"\]|import\.meta\.env\.[A-Z0-9_]+|Deno\.env\.get\(\"[A-Z0-9_]+\"\)" --include=*.ts --include=*.tsx --include=*.js --include=*.mjs . | sort -u`（node_modules・.next は除く）。Vercel が自分で入れる名前（`VERCEL_*`・`NODE_ENV`・`NEXT_RUNTIME`）は外す
2. 本番に入っている名前を `vercel_list_env`（値は見ない）で出す。target に production が入っているものだけ数える
3. 表にする：名前／コードで読む所／本番にあるか／無いときの動き（止まる・黙って飛ばす・既定値）。「黙って飛ばす」も「足りない」に数える
4. 足りないものは入れる。鍵は値を会話に出さない入れ方（`vercel_set_env` の `from_extension`。Claude は `ai_relay`＋`ANTHROPIC_BASE_URL`、メールは `mail_relay`＋`RESEND_BASE_URL`）。本人にしか入れられない値は、何を・どこに入れるかを本人に頼む。入れたら `vercel_redeploy`
5. 中継（`*_BASE_URL`）に向けたときは、コードの送り先がその変数を読んでいるか（`RESEND_BASE_URL`（無ければ `https://api.resend.com`）＋`/emails` など）も確かめる。読んでいなければ直す

**DoD**: 表を `update-progress.md` に貼り、「足りない 0」になるまで完了と言わない。入れられないものが残るときは、完了ではなく「◯◯ が未設定のため △△ が動かない」と報告する。メール・AI など外に出る機能は、実際に 1 回動かして届いた・答えたことまで確かめる。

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
出たら、コミットの作者をそのチームのメンバーのアドレスに変える
（`github_push` の `committer_email` / `committer_name` で明示できる）。

---

## Phase 5.3: 別のAIによるレビュー（画面に触れた更新のとき・報告前のゲート）

> 詳細: create-app の `references/independent-review.md`

**直すときは、既存の画面を崩しやすい。** 画面に触れた更新なら、smoke test の後に、作業した会話とは切り離した別の Claude（サブエージェント。使えない環境では新しい会話）に、画面の原則（create-app の `references/screen-structure.md` の最新版）に沿っているかを点検させる。

- 見る範囲は「変わった画面」と「共通の枠（layout・サイドバー・`app/loading.tsx`）」だけでよい
- **ログインのある API を足した・変えた更新は、画面に触れていなくてもこのゲートを通す。** 足した道・変えた道について、create-app の `references/access-control.md` のチェック A・B（他人の番号で取りにいく・役割の範囲の外に出る）を回す
- **ログインのあるアプリを更新するときは、不正アクセスの見張りにつながっているかも見る。** `/api/health` に `intrusion` が無い・`false` なら、本人に一言伝えて、create-app の `references/intrusion-watch.md` の部品を入れてつなぐ（鍵は `vercel_set_env` の `from_extension: intrusion_key` で、会話に出さずに入れる）
- 渡すのは決まり・コードの場所・公開URL・見る画面だけ。直した経緯や「直しました」という説明は渡さない
- 1人目（Claude）の点検の材料（読んだファイル・画面で確かめた事実・スクリーンショット。判定は渡さない）で、2人目の ChatGPT（道具 `chatgpt_review`）にも判定させる。OpenAI の鍵が無く道具が出ないときは1人目だけで進め、報告に「ChatGPT: 鍵なし」と書く
- 2人の結果は多数決でなく根拠で合わせる。外れは作業した側が直し、外れだった項目だけを見せ直す（3往復まで）
- 画面に触れない更新（文言の微修正・内部の作り替え・環境変数だけ）は省いてよい

結果の表を `update-progress.md` に貼り、完了報告に必ず1行入れる：

```
レビュー: 通過（Claude と ChatGPT・外れ n 件を直した〈うち ChatGPT だけ k 件〉）／ 不要（{理由}）
```

---

## Phase 5.5: マニュアルの追随（条件付き・報告前のゲート）

> 実行: `app-manual` スキル

**毎回は作らない。** 以下のどれかに触れた修正のときだけ、マニュアルを作り直す。

- 画面の追加・削除・移動（ルートが変わった）
- ナビ・ボタン・ラベルの変更
- ログイン方式・権限の変更
- メール文面の追加・削除
- 課金の条件・金額の変更
- **公開 URL が変わった**（別プロジェクトへ移した・独自ドメインを当てた）
- **アプリを分割した／統合した／改名した**（1つが2つになった、名前が変わった）

文言の微修正・スタイル調整・内部リファクタでは動かさない。
迷ったら「既存のマニュアルの記述と食い違うか」で判断する。

該当するのに直さないと、**配った手順書が現物と違う**状態が残る。これはアプリの
バグより厄介で、現場は「書いてある画面が無い」で止まり、こちらには報告が来ない。

### 報告の前に、必ずこの2行を埋める

完了報告に**必ず**次の1行を入れる。空欄で報告しない。

```
マニュアル: 変更なし ／ v{n} に更新（{変わった点}）／ 不要（{理由}）
```

**「マニュアルは？」と後から聞かれた時点で、この Phase は失敗している。**
実際に起きた事故（IB CLINIC・2026-09）：1つのアプリを 2 つに分けて公開したのに、
マニュアルは 1 本ものの URL と「患者画面を開く」ボタンの手順のまま残った。
ユーザーに指摘されるまで気づかなかった。**URL が変わったら手順書は必ず嘘になる。**

### この Phase をスキル経由でない作業でも通す

本スキルを使わずに手で直した・別リポを立てて公開した場合も、上のリストに当たるなら
同じことをする。**「update-deploy を使わなかったから Phase 5.5 は関係ない」は通らない。**
判断の基準は使ったスキルではなく、**現物と手順書が食い違ったかどうか**。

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
  - 本番反映: ✓ (期待文字列「{string}」検出)
  - smoke test: ✓ ({checks_passed}/{total})

マニュアル: {変更なし / v{n} に更新（{変わった点}）}
レビュー: {通過（Claude と ChatGPT・外れ n 件を直した〈うち ChatGPT だけ k 件〉）/ 不要（理由）}

ロールバック:
  git -C <dir> revert {sha} && github_push でもう一度
  または Vercel 画面で「直前のデプロイに戻す」
```

---

## エラーハンドリング

| Phase | 失敗 | 対応 |
|---|---|---|
| 0 | 拡張未導入 | `setup-deploy-environment` 案内、中断 |
| 1 | URL のアプリが `list_projects` に無い | 探し回らず止まる。共有されていない可能性を伝え、持ち主に会社への共有を頼んでもらう（Step 1-0） |
| 1 | repo 特定できない | ユーザーに repo URL を直接聞く |
| 2 | clone 不可（PAT 不足/権限なし） | `gh auth status` を案内、または Org 権限付与依頼 |
| 2 | local clone が dirty | ユーザー確認、`--force` は絶対にしない |
| 3 | 該当箇所が複数 | 全箇所を提示し選んでもらう |
| 4 | `index.lock: File exists` | Step 4-0 の pre-push hygiene を実行（`mv .git/*.lock *.lock.old`）。サンドボックスから rm 不可な仕様 |
| 4 | `git commit` が `nothing to commit` で失敗 | Step 4-0.5 のとおり、既に commit 済みなら微小差分（`.deploy-marker` 等）を追加してから `github_push` |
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
- ユーザー確認なしに **複数ファイル一気に書き換え** ない（特に文言・価格系）
- **コードが読む環境変数と本番の環境変数を突き合わせずに完了と言わない**（Phase 5.1）。足りないものが 1 つでもあれば完了ではない。
- 「コミットされた」「READY になった」だけで「直りました」と顧客に伝えない。**Phase 5 の evidence が揃って初めて完了**。
- AI 機能の `max_tokens` を闇雲に最大化しない（コスト直撃）。**ユーザー要望に合った値**（例: 4096→16384）に留め、根拠を `update-progress.md` に記す。
- AWS パスでインフラ変更（terraform）を本スキルから直接行わない（`tf-state-backend` / `aws-static-deploy` の管轄）
- `vercel_connect_git` が「別リポに連携済み」を返したとき、確認なしに `force_relink:true` で押し切らない。
  対象を取り違えている可能性が高い（別アプリの Vercel プロジェクトを触ろうとしているサイン）。
- **URL・画面構成・ボタン名を変えたのに、マニュアルを直さずに完了報告を出さない**（Phase 5.5）。
  「マニュアルは別途」と言い残して終えない。同じ作業の中で直す。
- **画面に触れた更新で、別のAIのレビューを通さずに完了報告を出さない**（Phase 5.3）。同じ会話の中で自分で確かめたことは、レビューの代わりにならない。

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

更新の途中で新しい環境変数・Secrets・API キーが要ると分かったら、自分で手順を書かず
`credential-handoff` に渡す（何のため／どこで生まれる／どこで使う／どう確かめる を添える）。
受け皿（Vercel の env 名・GitHub Secrets の項目名）は先に空で作っておき、人は値を運ぶ1往復だけにする。
