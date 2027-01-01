# 開発中の分担、検証と計測

統合担当のAIが依頼ごとに実行する。利用者に作業ログを入力させない。承認済みの範囲、会社、リポジトリ、配布先を先に照合する。並行化や計測によって公開・課金・外部送信の権限は増えない。

## 開始と再開

- Python 3.9 以上。配布版の create-app にある `scripts/app_flow.py`、`flow_parallel.py`、`flow_cache.py`、`flow_component.py` は同じ版の同じフォルダから利用する。スマホだけを扱う場合も、必要なら `get_skill` の `name=create-app` と `file=scripts/ファイル名` で4点を取得する。素性・版を確認し、アプリに同梱しない。
- 既定の記録先は手元の `~/.osi-app-flow`。複数社を扱う端末では会社・実行者ごとに隔離した非公開の絶対パスを `APP_FLOW_HOME` に指定する。作業用コピーや配布用フォルダの外に置く。顧客名、依頼文、実データ、鍵、URLを状態ファイルに渡さない。個人の記録を自動転送しない。
- 下の `FLOW` は app_flow.py のフルパス。返った `run` を `RUN` に設定し、進捗記録に識別子を控える。再開時は `status` と、分担済みなら `plan status` を読む。同じ依頼で再発行しない。

```sh
python3 "$FLOW" start --platform web --scope feature --delivery live --risk normal
python3 "$FLOW" "$RUN" status
```

区分は minor / feature / demo / new、対象は web / ios / android / multi / desktop / other。公開しない場合は local。権限・認証・金額・本番データ・外部送信など高影響または不明なら high（既定）。依頼の時刻が明確なときだけ `--requested-at` で時差付きのISO日時を指定する。未指定は計測開始からの時間とし、依頼からの時間と混ぜない。

## 並行してよい範囲と公開の照合

小さい手元の修正は分担表を省略できる。複数担当または公開を伴う場合は、統合担当が既存の機能表から次の形式の一時ファイルを作る。ID・担当・前提は既存のものを使う。単独公開は owner と kind が deploy の1件だけでもよい。実際の作業範囲を満たす計画に差し替える。

```json
{"owner":"lead","limit":2,"budget":2,"tasks":[
  {"id":"screen","worker":"a","paths":["src/view"],"risk":"low"},
  {"id":"spec","worker":"b","paths":["tests/api"],"risk":"low"},
  {"id":"merge","kind":"integrate","needs":["screen","spec"]},
  {"id":"publish","kind":"deploy","needs":["merge"]},
  {"id":"notes","paths":["next/docs"],"risk":"low"}
]}
```

1. `python3 "$FLOW" "$RUN" plan init "$PLAN"` は一度だけ。limit は同時人数、budget は同時作業量の上限（各作業の units は既定1、金額ではない）。両方の既定は1。実際の利用可能なAI、費用と変更範囲から算出する。追加費用が許可されていないときは既存の範囲で実施する。
2. `python3 "$FLOW" "$RUN" plan dispatch` で返る dispatch の作業だけを各担当AIに割り振り、同じ基準版から別の作業場所で並行実行する。ツール自体はAIを起動しない。既存作業と競合しないことを確認する。共有設定、権限、データ移行、依存が不明なものは low にしない。ファイルが違っても同じ契約やデータを変える場合は needs で順序を指定する。分担不可なら `--limit 1`。未承認の公開を割り当てない場合は `--no-release`。
3. 検証後 `plan finish screen --result done` のように作業ごとの結果を記録する。失敗時は failed。担当の差分と検証結果を受け取り、統合・公開は owner のみ。統合後の再確認と公開の承認は別に行う。dispatch の結果は実行権限や成功の証明にならない。
4. 配布先ごとに公開の作業を分け、必須検査に通った同一版を対象にする。受付後に下の形で記録する。実際の版、承認された配布先を表す不変のID、配布サービスの一意な受付IDを使う。符号は英数字と `._:@+-` を使い、長いURLは入れない。

```sh
python3 "$FLOW" "$RUN" plan deploy publish --revision "$REV" --target "$TARGET" --deployment "$ID"
python3 "$FLOW" "$RUN" plan dispatch
python3 "$FLOW" "$RUN" plan confirm publish --revision "$OBSERVED_REV" --target "$OBSERVED_TARGET" --deployment "$OBSERVED_ID" --result done
```

監視は継続する。待ち時間には公開中の範囲・前提に触れない許可済みの別作業だけを進める。確認値は配布サービスと公開先を再読して取得し、対象版の実動確認後に done。失敗が確定したら failed にして以降の公開を止める。状態が不明なら確認を続け、推測で再送しない。未送信を照合できた場合のみ `plan unsent publish`。失敗理由を解消し、再検証と承認範囲を確認後に `plan retry publish` で待機に戻し、dispatch から再開する。別の内容への変更は再承認の要否を確認する。

## 検証結果と部品を再利用する

```sh
python3 "$FLOW" "$RUN" check --root "$APP" --slot ui --check unit --offline --context "$FACTORS" -- node --test tests/ui.test.js
```

- 信頼できるローカルの unit / lint / typecheck / build を対象とする。異なるテスト群には別の slot を付ける。テスト用の架空データを使い、変更可能な作業中のファイルと並行して検査しない。失敗は同じ slot で修正後に再検証する。異常終了で running が残った検査は、実処理が停止済みと確かめてから同じ検査に `--resume-stopped` を付けて再実行する。
- `--offline` は実行者が通信なしで結果が再現することを確認した印。通信遮断はしない。FACTORS に実際のツール・SDK・対象OS・作業版・外部依存の版・設定の非機密な識別子を含める。ビルドでは必要な成果物を `--output dist` 等で全件指定。同じ版、入力、実行環境、コマンド、成果物が一致する24時間以内の成功だけ再利用する。ファイル数が多く照合費用が大きい場合は実行時間を比較する。
- 条件不明、外部依存が変わる検証、短い検査では `--offline` を省く。強制再実行は `--fresh`。高影響は常に再検査。実機操作、外部接続、本人確認、署名、送信、配布、公開後の確認はキャッシュの対象外。失敗・必要ファイルの欠落・判定不能を合格にしない。
- 共通部品は[ガイドツアーの実例](guide-tour.md)に従い、候補を比較し、対象アプリで検証して版を選ぶ。単一の配布可能なファイルは `python3 "$FLOW" "$RUN" component` に続けて preview / adopt / status / rollback を使う。複数ファイルのパッケージはその環境の依存管理とロックファイルを使う。既存の独自版を維持し、採用しない判断も記録する。
- 特定のAIや基盤を固定しない。更新候補は隔離した作業場所で同じ代表操作・失敗例・権限・復旧・費用を比較し、案件の要件に合うものだけ採用する。旧版の対応期限と戻せる範囲も控える。

### 再利用する検査の選択

短い検査は通常実行を優先する。記録・照合を含めて短縮を見込めるオフライン検査だけ再利用する。OS・SDK・依存・対象版・実行条件が変わったら再検証する。

## 終了と月次集計

- 必須検証と実動確認を終えたら `python3 "$FLOW" "$RUN" finish --verified`。実測できた場合だけ追加で `--questions`（同じ事実の再質問数）、`--rebuilds`（同じ目的でやり直したビルド数）、`--rework`（差し戻し回数）、`--defects`（確認までの不具合数）、`--cost-usd`（案件全体に帰属するAI利用料）を渡す。合計から推測しない。未確認は省略し、0と区別。中止時は配布中でないことを照合して `cancel`。公開サービスの都合で未完なら開いたままにする。
- `python3 "$FLOW" report` は日本時間で前月と前々月を読み取る。`--month YYYY-MM` で対象月を指定できる。出力は完了月・対象・区分・公開有無・リスク・計測起点別。経過秒数、各実測の件数と中央値、記録された検査・再利用・並行割当・配布待ち秒数等の合計を分ける。待ち時間は経過時間に含まれる。並行作業の時間を加算しない。収集元を確認し、同じ記録を2回数えない。
- 実行環境がない場合は既存の進捗記録と受入証拠を使い、測れなかった項目を明記。独立性が不確かなら順番に作業して全件再検査する。開発中の判断はAIが行い、業務上の判断と新たな権限だけ人に戻す。

月次比較には `report --month YYYY-MM` で予定日の前月を指定する。完了と中止は終了月、未完は各月の翌月初直前（日本時間）の `open_at_month_end` で比べる。終了が翌月初ちょうどの案件は前月末時点で未完。現在の未完総数 `open` は月別件数に加えない。未到来の月末は null。無効記録は `invalid_by_end_month` と終了月不明の `invalid_unattributed` を分け、時間・費用・件数には混ぜない。`available:false` のときは全項目未取得として扱う。
