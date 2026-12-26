---
name: harness-init
description: |
  生成するリポに「ハーネスエンジニアリング」の最小構成（AGENTS.md /
  CLAUDE.md・init.sh・claude-progress.md・feature_list.json）を仕込み、
  エージェントが長時間・複数セッションでも文脈を失わず、
  検証なしに完了宣言しないようにする。`create-app` の scaffold 直後から呼ばれる。
  単体では「ハーネスを入れて」「AGENTS.md を作って」
  「エージェントが迷子にならないようにして」で発動。デプロイ・インフラ構築はしない。
# スキルの一覧（つないだときに Claude に渡す）に出す短い用途
label: リポジトリの足場
---

# harness-init — リポジトリにハーネスエンジニアリングの足場を仕込む（atomic）

生成済み or 既存のアプリリポジトリに、エージェントが信頼して作業できる **最小ハーネス**
5 ファイルを配置する。モデルを賢くするのではなく、モデルの周りに **閉ループの作業システム**
を作るのが目的。

参考: Learn Harness Engineering / OpenAI "Harness Engineering" / Anthropic "Effective
harnesses for long-running agents"。

このスキルは **ファイルを置いて埋めるところまで**が責任範囲。実ビルド・デプロイ・
課金・インフラ構築は呼び出し側（`create-app`（旧 deploy-app） や各 atomic）に委譲する。

---

開発中は[開発記録と分担](../create-app/references/development-flow.md)に従い、開始済みの実行IDと `feature_list.json` の担当・依存関係を引き継ぐ。作業記録やキャッシュを配布物に混ぜない。

## 何を置くか（4サブシステム）

| ファイル | サブシステム | 役割 |
|---|---|---|
| `AGENTS.md`（Claude Code 中心なら `CLAUDE.md`） | 指示 | 最初に読む「地図」。約100行。技術スタック・検証コマンド・完了の定義・**判定基準（不変条件5行）**・hard constraints |
| `init.sh` | 環境 | 依存インストール→検証→起動を一発。失敗したらベースライン修復を促す |
| `claude-progress.md` | 状態 | セッションをまたぐ進捗ログ。終了前に更新、開始時に最初に読む |
| `feature_list.json` | フィードバック/制御 | 担当・対象ファイル・依存先を明記。独立した作業だけ並行し、統合後の検証記録があれば passing |
| `nonfunctional.yaml` | 非機能の決定 | 不変条件7行（冒頭コメント）と、案件ごとの決定・検証。空欄は `deploy-preflight` で FAIL |

> 5つ目の「ツール」サブシステムはスキルでファイル配置しない（最小権限でシェル等を
> 与える運用判断のため）。AGENTS.md にツール方針を1行書くに留める。

---

## 入力契約

| 項目 | 必須 | 説明 | 既定 |
| --- | --- | --- | --- |
| `TARGET_DIR` | ✅ | ハーネスを置くリポジトリのルート | — |
| `AGENT_FILE` | 任意 | `AGENTS.md` か `CLAUDE.md` のどちらを置くか | `AGENTS.md` |
| `INSTALL_CMD` | 任意 | 依存インストール | `npm install` |
| `VERIFY_CMD` | 任意 | 基本検証（テスト等） | `npm test` |
| `START_CMD` | 任意 | 開発サーバ起動 | `npm run dev` |
| `TEST_CMD` / `TYPECHECK_CMD` / `LINT_CMD` | 任意 | AGENTS.md 検証コマンド欄に展開 | 空欄=TODO |
| `PROJECT_NAME` / `PROJECT_DESCRIPTION` | 任意 | 概要欄に展開 | 空欄=TODO |
| `STACK` | 任意 | `node` / `python` / `static` 等。既定コマンドの推定に使う | `node` |
| `OVERWRITE` | 任意 | 既存ファイルを上書きするか（`1` で上書き） | `0`（既存は温存しスキップ） |

スタック別の既定コマンド推定（`STACK` 未指定時はリポジトリを見て判定）：

| STACK | INSTALL_CMD | VERIFY_CMD | START_CMD |
|---|---|---|---|
| node | `npm install` | `npm test` | `npm run dev` |
| python | `pip install -r requirements.txt`（`uv.lock` あれば `uv sync`） | `pytest -x` | `（プロジェクト依存）` |
| static | `（なし）` | `（リンク切れチェック等、任意）` | `（不要 / プレビュー）` |

---

## ワークフロー

```
1. TARGET_DIR の存在確認。スタック自動判定（package.json / pyproject.toml / *.html）
2. 既定コマンドを決定（入力 > 自動判定 > フォールバック）
3. assets/ の5テンプレをコピーし、プレースホルダを実値で置換して TARGET_DIR に配置
   - 既存ファイルがあり OVERWRITE!=1 ならスキップ（既存を壊さない）
4. AGENT_FILE が CLAUDE.md 指定なら AGENTS.md → CLAUDE.md にリネーム配置
5. init.sh を chmod +x
6. 配置結果サマリを返す（置いた / スキップした / 埋めた値）
7. （任意）init.sh を実行してベースライン検証が通るか確認
```

---

## Step 1: スタック判定と既定コマンド決定

`scripts/scaffold_harness.sh` が以下を行う。手で実行する場合の例：

```bash
bash scripts/scaffold_harness.sh \
  --target "$TARGET_DIR" \
  --agent-file "${AGENT_FILE:-AGENTS.md}" \
  --stack "${STACK:-auto}" \
  --install "${INSTALL_CMD:-}" \
  --verify "${VERIFY_CMD:-}" \
  --start "${START_CMD:-}" \
  --project-name "${PROJECT_NAME:-}" \
  --project-desc "${PROJECT_DESCRIPTION:-}" \
  --overwrite "${OVERWRITE:-0}"
```

`--stack auto` のとき、`package.json` があれば node、`pyproject.toml`/`requirements.txt`
があれば python、`*.html` のみなら static と判定する。

## Step 2: テンプレ配置と置換

`scaffold_harness.sh` は `assets/` の以下5ファイルを置換しながら配置する：

- `AGENTS.md` … `{{PROJECT_NAME}}` `{{PROJECT_DESCRIPTION}}` `{{INSTALL_CMD}}`
  `{{VERIFY_CMD}}` `{{START_CMD}}` `{{TEST_CMD}}` `{{TYPECHECK_CMD}}` `{{LINT_CMD}}` を置換。
  未指定の項目は `【TODO: ...】` のまま残す（埋め漏れを可視化するため）
- `init.sh` … `INSTALL_CMD` / `VERIFY_CMD` / `START_CMD` の3変数を置換。`chmod +x`
- `claude-progress.md` … `Current Verified State` の起動/検証パスに実コマンドを反映
- `feature_list.json` … example-001/002 のひな形をそのまま配置（中身は呼び出し側 or 人が埋める）。
  example-001 の `verification` は「正常系／境界／整合」の3行を型として持つ
- `nonfunctional.yaml` … 置換なし。6項目の `decided` と `accepted_defaults` を `create-app` Phase 1-C の決定で埋める

並行する場合は統合担当が `feature_list.json` に `owner`（担当）・`files`（変更範囲）・`depends_on`（前提機能の ID）を記入する。
担当ごとに1件、前提がすべて通り、書き込み先・データ・処理が独立した機能だけ同時に進める。未記入・依存不明なら直列にする。
共有ファイル・DB変更・統合・公開は統合担当が順に行い、統合結果で検証する。既存の指示や台帳を上書きしない。

### 判定基準（不変条件5行）について

AGENTS.md §5-1 に **不変条件だけ** を置く。手順・ケース一覧・実装詳細（画面ツール名・入力
形式の規則・件数）は書かない。書くとエージェントは列挙を埋める作業者になり、列挙にない穴を
探さなくなる。各行は「消したら何を見落とすか」が言えるものだけ：
1=仕様との一致と余計な挙動 / 2=境界 / 3=データ整合 / 4=商用障害からの学習 / 5=規模（任意）。
実証: carry-next で行2だけを既存 passing 機能に当て直したら、正常系1本で passing だった
機能から境界欠陥5件（ピッチ0→Infinity本 等）が出た（2026-09-06）。

非機能も同じ作法で `nonfunctional.yaml` に置く。違いは「答えが案件ごとに変わる」こと。
だから不変条件は「決まっていて・手段が実在し・確かめてある」という状態だけを書き、
値（許容できる被害・想定負荷・保持期間…）は yaml 側に持つ。次元名（RTO/RPO・同時接続数）
も列挙しない。列挙するとエージェントはその次元だけ見に行く。

> **冪等性**: 既存ファイルがあり `OVERWRITE!=1` なら触らずスキップ。誤って既存の
> AGENTS.md を上書きしないこと。スキップした旨はサマリに必ず出す。

## Step 3: 配置サマリを返す

```
=== harness-init 完了 ===
TARGET: <dir>
配置: AGENTS.md(新規) / init.sh(新規,+x) / claude-progress.md(新規) / feature_list.json(新規) / nonfunctional.yaml(新規)
スキップ: （なし or 既存ファイル名）
埋めた値: INSTALL=<...> VERIFY=<...> START=<...>
残TODO: AGENTS.md 内の【TODO】が N 箇所（hard constraints / docs リンク等）
次の一手: feature_list.json に最初の機能を1件書き、init.sh でベースライン検証を通す
```

## Step 4（任意）: ベースライン検証

`RUN_VERIFY=1` のとき `cd TARGET_DIR && ./init.sh` を実行し、VERIFY が通ることを
確認する。失敗したら「新機能着手前にベースライン修復が必要」と報告し、ここで止める。

---

## 完了の定義

- 5ファイル（または CLAUDE.md 版）が TARGET_DIR に存在する
- init.sh が実行可能（+x）になっている
- AGENTS.md の検証コマンド欄に、判定 or 指定したコマンドが入っている
- AGENTS.md §5-1 の不変条件5行が入っている（テンプレを削らない）
- `nonfunctional.yaml` が置かれている（埋めるのは create-app / 人）
- 配置サマリ（置いた/スキップ/残TODO）を返した

---

## エラーハンドリング

| ケース | 対応 |
| --- | --- |
| TARGET_DIR が無い | エラー。先に scaffold（リポジトリ生成）を済ませる |
| スタック判定不能 | static 扱いにフォールバックし、コマンドは TODO のまま置く |
| 既存 AGENTS.md あり & OVERWRITE!=1 | スキップしてサマリに明記（壊さない） |
| RUN_VERIFY で検証失敗 | ベースライン破損として報告し中断。デプロイには進ませない |

---

## 注意事項

- このスキルは **足場を置くだけ**。機能実装・デプロイ・課金はしない
- `AGENTS.md` は「百科事典でなく地図」。約100行に保ち、詳細は `docs/` に逃がす
- 検証コマンド（フィードバックサブシステム）が最重要。ここだけは TODO で残さず、
  可能な限り実値を入れる
- Claude Code 中心の案件は `AGENT_FILE=CLAUDE.md` を渡す。Codex 併用なら `AGENTS.md`
- 生成済みアプリだけでなく、既存リポの「後入れ」にも使える（冪等なので安全）

---

## 関連スキル

- `create-app`（旧 deploy-app） — オーケストレータ。scaffold 直後に本スキルを呼ぶ
- `gh-create-repo-and-push` — 本スキルで足場を入れてから push すると初回コミットに含められる
- `app-smoke-test` — feature_list.json の verification と役割が連続する（HTTP 検証）
- `vercel-connect-and-deploy` / `aws-static-deploy` — 実デプロイ（本スキルの後段）
