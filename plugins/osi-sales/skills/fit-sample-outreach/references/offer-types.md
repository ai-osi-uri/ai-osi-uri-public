# 見本を作る — offer ごとの作り方

どの見本も「相手が自分の仕事に置きかえて、すぐ分かる」ことが目的。相手の課題を決めつけず、「事業が広がるとき・忙しくなるときに手間になりそうなところ」を1つ選んで形にする。
見本の中の取引先・人の名前は架空と分かるもの（「見本 A社」）にし、数字は見本と分かる値にする。

## offer: app（業務を予想した小さなアプリ）
1. **要件定義を短く**（誰に／なぜ／何を／作り方／範囲外）。「なぜ」は公開情報から仮に置いたものだと書く。アプリ作りの決まりは osi-deploy の create-app（画面の原則・待ちの表示・横幅いっぱい）に従う。
2. **形**：ログインなし・見本データだけ・入力はブラウザの中にだけ残る。オブジェクトは2〜3個で、相手の事業の「追いにくくなる記録」を1本でつなぐ（例：材料 → ロット → 使った先）。一覧の列は3〜4個、先頭に「いまどうか」の1行。
3. **土台から組み立てる**：`{{outreach.app_template_repo}}` を土台にし、会社ごとに変えるのは設定（オブジェクト・列・見本データ・説明の文）と要件定義だけにする。土台の画面の作りは直さない（直すなら土台を直して全社に効かせる）。
4. **説明の文（アプリの中）**：①何を見て作ったか ②何と何を1本につないだか ③外から仮に組み立てたので、違っていればそれ自体を教えてほしい ④入っているものはすべて見本。
5. **公開**：会社の GitHub の組織にリポジトリ `{{outreach.app_prefix}}-<slug>` を作り、公開先（Vercel の会社のチーム）につなぐ。リモートのコネクタなら `github_create_repo` → `github_put_files` → `vercel_create_project` → `vercel_get_deployment_status` で READY を待つ。手元でビルドが通ることを先に確かめる。
6. 台帳に見本の URL・公開状態（公開中）・点検の結果を入れる。

### 組み立ての手順（土台がひとつのリポジトリのとき）
土台は「画面の作り（app/・components/・lib/store.ts・lib/types.ts）」と「会社ごとの設定（lib/config.ts）」に分かれている。会社ごとに替えるのは次の3つだけ。
- `lib/config.ts`：`lib/types.ts` の `AppConfig` の形で書く（appName・forCompany・tagline・about・objects・seed・storageKey）。土台に入っている `lib/config.ts` が書き方の見本。`storageKey` は `<slug>-demo-v1`。
- `docs/requirements.md`：上の 1 の要件定義。
- `README.md`：1〜2行（誰向けの試作か・データはすべて見本）。

手元で動かせるとき（Claude Code やシェルのある環境）：
1. `github_download_folder`（`{{outreach.app_template_repo}}`）で土台を落として、新しいフォルダに展開する。
2. 上の3つを書き換え、`npm install` → `npx next build` が通るまで設定を直す（土台の画面は直さない）。
3. `github_create_repo`（名前 `{{outreach.app_prefix}}-<slug>`、会社の組織）→ フォルダを zip にして `github_upload_url` で上げ → `github_push_folder`（`dry_run: false`、`node_modules`・`.next` は除く）。
4. `vercel_create_project`（会社のチーム）→ `vercel_get_deployment_status` で READY を確かめ、公開の URL を開いて画面が出ることを見る。

手元で動かせないとき：`github_get_file` で土台のファイルを読み、3つを替えたものと一緒に `github_put_files` で新しいリポジトリに置く。ビルドは Vercel に任せ、失敗したら `vercel_get_build_logs` を読んで設定を直す。

## offer: one_pager（提案の1枚）
相手の事業の1場面を見出しにし、「今こうしているところを、こう変えられそう」を1枚にまとめる。PDF にして、共有リンク（見るだけ）を手紙に入れる。資料の決まりは osi-docs に従う（余白を出さない・前向きに書く・抽象語を避ける）。

## offer: design（デザイン案）
相手の公開しているもの（サイト・メニュー・パッケージ・チラシ）を1つ選び、作り直した案を1〜2枚。元の権利物（ロゴ・写真）をそのまま使わない。画像は共有リンクで入れる。

## offer: estimate（見積の試算）
相手の公開情報から規模を仮に置き、「この規模なら、こういう形でこのくらい」を1枚に。**手紙の本文にはお金の数字を書かない**（試算は見本の中だけ。前提を明記し、仮の数字だと分かるようにする）。

## offer: other
`{{outreach.offer_note}}` のとおりに作る。作る前に、何を作るかを1行で担当者に見せる。
