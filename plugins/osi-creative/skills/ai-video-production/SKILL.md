---
name: ai-video-production
description: AI動画を作るオーケストレータ（ディスパッチャ）スキル。依頼から動画タイプを判定し、最適なメソッド（vp-corporate-card＝企業の15/30秒動画名刺 / vp-personal-intro＝個人の自己紹介動画 / vp-character-action＝キャラ一貫アクション / vp-moveboard＝1枚＋カメラムーブ / vp-corporate-narrated＝ナレ付き企業動画 / vp-brand-film＝ブランドムービー 等）へ振り分け、共通インナー vp-core（プロンプト承認ゲート→生成→検証→連結）で作る。「動画を作って」「動画作成」「PR動画」「IR動画」「採用動画」「企業説明動画」「ピッチ動画」「ナレーション付き動画」「ブランドムービー」「理念動画」「アニメ動画」「実写動画」「ドキュメンタリー動画」「TikTok動画」「Reels動画」「このキャラで動画」「商品を動かして」「動画名刺」「自己紹介動画」「30秒で会社紹介」「社員全員分の紹介動画」など、AI動画制作のリクエスト全般で発動する。既存の動画台本テキストが渡された場合も発動する。「AI OSI URI Creative」コネクタ（旧 fal-video。動画・音楽・ナレーション・静止画[nano-banana]を内包）が Claude に登録されていることを前提とする。PPT・スライドのみ、静止画のみの依頼では使わない。
requires_connectors:
  - server: ai-osi-uri-creative
    provision: user-install
    tools: [generate_image, edit_image, generate_video, image_to_video, submit_video, reference_to_video, check_status, generate_speech, generate_music]
# スキルの一覧（つないだときに Claude に渡す）に出す短い用途
label: AI動画を作る入口
---

# AI動画制作パイプライン（ディスパッチャ）

このスキルは **動画タイプを判定して最適なメソッドへ振り分けるオーケストレータ**。
各メソッドは「そのタイプ向けにプロンプトを書く人」で、生成・承認・連結の芯は共通インナー `vp-core` が担う。
（3層：ディスパッチャ＝本スキル ／ メソッド群 ／ インナー `vp-core`）

## ★ ディスパッチ（動画タイプ → メソッド）

依頼を読み、まず下表でメソッドを選んで**ハンドオフ**する。判断に迷うときだけ1問確認。

**まず尺で切る。** ここを最初に判定すると迷いが消える。

```
15秒 or 30秒 ─┬─ 企業を紹介 → vp-corporate-card
              └─ 個人を紹介 → vp-personal-intro
1〜3分 ─┬─ 理解させる（事業・数字・強み） → vp-corporate-narrated
        └─ 感じさせる（想い・らしさ・世界観） → vp-brand-film
表現が主題（キャラ/カメラムーブ/連続移動）→ 下表のメソッド
```

**中間の尺（45秒・60秒）は作らない。** 求められたら「30秒か、2〜3分か」に寄せる。

| 依頼の型 | メソッド | 例 |
|---|---|---|
| **企業の15/30秒（動画名刺・商談冒頭・広告プリロール）** | **`vp-corporate-card`**（✅メソッド化済み） | 「うちの会社を30秒で」「動画名刺」「商談で見せる動画」 |
| **個人の15/30秒（自己紹介・プロフィール）** | **`vp-personal-intro`**（✅メソッド化済み） | 「自己紹介動画」「私の30秒」「社員全員分の紹介動画」 |
| 同一キャラ/マスコット/商品を崩さず動かす・アクション/PV | **`vp-character-action`**（✅メソッド化済み） | 「このキャラで動画」「マスコット動かして」「戦闘PV」 |
| 1枚の画像＋カメラの動き（ドローン空撮含む） | **`vp-moveboard`**（✅メソッド化済み） | 「この絵を動かして」「商品を回して」「空撮」 |
| ナレ付き企業動画（IR/採用/PR・12シーン） | **`vp-corporate-narrated`**（✅メソッド化済み） | 「採用動画」「会社説明動画」「IR動画」 |
| ブランドムービー（想い・らしさを世界観から作る情緒型の1本） | **`vp-brand-film`**（✅メソッド化済み） | 「ブランドムービー」「理念動画」「コンセプトムービー」「会社の世界観を映像に」 |
| 複数カットを1本の連続カメラ移動で継ぎ目なく繋ぐ／音楽同期の疾走感 | **`vp-seamless-journey`**（✅メソッド化済み） | 「シームレスに繋いで」「フラッシュじゃなく映像で繋いで」「音楽に合わせて疾走感」「引かずに前進するカメラで」 |
| スクロールすると一続きの映像が進むホームページ（シネマティックHP） | **`cinematic-hp`**（✅メソッド化済み） | 「シネマティックなホームページ」「スクロールで映像が進むサイト」「動画みたいなHP」 |

- どのメソッドも、起草したプロンプトを **`vp-core` の承認ゲート**（プロンプトを先に承認 → 生成）に通す。
- カメラムーブ系（空撮/絵の潜り込み/商品オービット/内装ウォークスルー等）は **`vp-moveboard` へ委譲**する（本ファイル下部の旧「カメラムーブモード」節は参照用の要約に縮小済み。正本はメソッド＋ `references/moveboard.md`）。
- ナレ付き企業動画は **`vp-corporate-narrated` へ委譲**する（本ファイル下部の 12 Phase はメソッドが参照する詳細リファレンス兼フォールバックとして残す。テンプレ `templates/*` ・スクリプト `scripts/*` が正本）。
- ナレ音声は能力アトミック **`narration`** に委譲（v3＋日本語声＋発音辞書）。**BGM・音楽は能力アトミック `music` に委譲**（シグネチャー音源・音ハメ・ミックス）。字幕は将来 `subtitle`。
- **短尺（card / intro）は承認ゲートを2回に畳む**（①台本 ②キービジュアル6枚）。ただし1社の1本目は全ゲートを通してブランドキットを確定させる。
- 新しい動画タイプは「メソッドを1つ追加する」だけで拡張できる（本表に1行足す）。

> **移行状況**：`vp-core`（インナー）＋ `vp-character-action` / `vp-moveboard` / `vp-corporate-narrated` / `vp-seamless-journey` の4メソッドが稼働中。共通参照
> （model-comparison / pitfalls / templates[prompts] / scripts / character-consistency-pipeline / moveboard / drone-aerial-fpv）は本スキル配下を正本として全メソッドで共有。ナレ音声（voice-strategy / narration-rules / 発音辞書）は **`narration` スキル**が正本。

## 短尺（動画名刺）の共通正本

`vp-corporate-card` / `vp-personal-intro` は以下を共有する。

| 知りたいこと | 参照先 |
|---|---|
| 6ビート構成・15/30秒の切り方・承認ゲート・所要と原価・納品物 | `references/30s-beat-structure.md` |
| **B1（フック）の作り方＝WHYを2階層掘る手順・型・禁止事項** | `references/hook-insight.md` |
| ブランドキット（画風・声・シグネチャー音源・ロゴカード）と量産運用 | `references/brandkit.md` |

要点：**インサイト(B1)／情緒ベネフィット(B5)／信じる根拠(B3・B4) の3点セットで先に組む**。
「B4 は B1 の答えか？」が通らない台本は作り直す。所要は約30分／本（人の手は6〜9分）・約$3.9。

## 端末によらない編集経路

動画の依頼では最初に health_check で接続先と道具を確認。手元の実行環境が切れていても、サービス全体が使えないとは判断しない。video_edit_status を呼び、ready・busy・japanese_captions を確認。道具が一覧にない場合は接続先や一覧の更新を確認し、実測した障害と未確認を区別する。サーバーが使えなければ手元の FFmpeg も確認する。

既存素材や文字の説明動画は、本人が指定した本棚フォルダで video_compose を使用可能。生成の鍵や追加の素材購入は不要。生成 API を使う場合だけ、別に費用と本人の意向を確認する。権限エラーは迂回しない。出力の saved と閲覧用 link を確認し、再生未確認のときはそう伝える。

例（各場面に file か caption が必要。10場面、合計60秒、入力合計25MBまで。音声は先頭から重ねる）：
```json
{"folder":"10.自社/営業","scenes":[{"caption":"電話での約束をチームで確認","seconds":3},{"file":"10.自社/営業/商談.mp4","start":1,"seconds":5,"caption":"担当者が送付を記録"}],"music":"10.自社/営業/音楽.mp3"}
```

## 素材生成と手元での合成を行う場合の前提

- 「AI OSI URI Creative」コネクタ（fal + ElevenLabs を内包）が Claude に登録されている（動画・音楽・ナレーション＋静止画[nano-banana]。`generate_image` を含む）。**画像も Creative に統合済みなので、別途 nano-banana コネクタは不要**（既存の fal キーで動く）
- fal.ai のAPIキーが設定済み、最低 $10 のクレジットがある
- ffmpeg が利用可能なBash環境がある（Linux sandbox）
- 出力先フォルダ（FAL_OUTPUT_DIR）が Drive 等に設定済み

### 鍵の確かめ（最初に 1 回・足りなければ一緒に用意する）

- URL のコネクタなら `health_check` の `uses` の `[creative]` 行と、`credentials:` の `fal.key`・`elevenlabs.key` を見る
  （ダウンロード版の Creative 拡張なら、その拡張の `health_check`）。
- 次のどれかなら「足りない」扱い：`[creative]` が `✕`／`fal.key`・`elevenlabs.key` が `NG`（`uses` が `○` でも `NG` があれば足りない。`uses` が期限切れを見落とすことがある）／
  お試しの生成枠を使い切った（`[quota_exceeded:generation]`）。
- 足りなければ、Phase 0 の前に本人に 1 問だけ聞く（AskUserQuestion）:

  > 動画を作るのに要る鍵（〈足りない鍵の名前〉）がまだ使えません。今いっしょに用意しますか？
  > （発行画面まで私が進めます。押していただくのは「作成」と「貼って登録」だけです）

  - **今用意する** → `own-keys-setup`（osi-deploy。手元に無ければ get_skill で読む）に `creative` を渡す。そろったら Phase 0 へ。
  - **あとで** → ヒアリング・台本・プロンプト（Phase 0〜3）は鍵なしで進め、生成（Phase 3.5）の前にもう一度だけ聞く。
    2 回断られたら、足りない鍵の名前と鍵設定の URL を残して、生成の手前で止める。
- 「鍵設定で預けてください」と文章で伝えて終わらない（ポータルの「できること」は「鍵が無いまま貼っても、Claude が要る鍵を 1 つずつ案内します」と約束している）。

## 全工程（10 Phase）

```
[Phase 0]  ヒアリング（5分・無料）
[Phase 1]  台本構成設計（10分・無料）
[Phase 2]  ビジュアル方向性決定（5分・無料）
[Phase 3]  シーン別プロンプト設計（5分・無料）
[Phase 4]  ★試作（コスト管理の要）（5分・$1〜$2）
[Phase 5]  残りシーン一括生成（10分・$8〜$14）
[Phase 6]  ナレーション生成（5分・$0.30）
[Phase 7]  SRT字幕生成（1分・無料）
[Phase 8]  ffmpeg合成（5分・無料）
[Phase 9]  最終納品（1分）
```

各フェーズで**ユーザー確認を必ず取る**。一気に全部生成しない。

---

## カメラムーブ系 → `vp-moveboard` へ委譲（要約）

「1枚の画像＋カメラの動き」（空撮／絵の潜り込み／商品オービット／内装ウォークスルー／人物微動／抽象）は **メソッド `vp-moveboard` が担当**。ディスパッチャはここへ振るだけ。

要点（正本は `../vp-moveboard/SKILL.md` ＋ `references/moveboard.md`）：
- 入力は **`bytedance/seedance-2.0/reference-to-video`（参照）**。`image-to-video`（1フレーム目固定）は赤線が映るので使わない（#17）。
- ルート線は **コードで1本だけ**描く（AIに描かせると2本目が出る）。**番号＋動き説明ラベル**で動きの種類・速度・高さ(3D)・orbit を補う。
- ムーブボードは **vp-core の承認ゲート**で確定 → 短い動画プロンプトで生成。360°等は詰め込みすぎない（#18）。
- ナレ/BGM/字幕/連結が要るなら、その後 Phase 6〜8 へ接続。

---

## Phase 0: ヒアリング

`AskUserQuestion` で以下を一括確認する。すべて選択式 + Other で。

| 質問 | 選択肢 |
|---|---|
| 動画の用途は？ | IR / 採用 / PR・広報 / 営業説明 / その他 |
| 想定尺は？ | 15秒 / 30秒（→ card / intro へ） / 2〜3分（推奨） / 5分　※45秒・60秒は作らない |
| ビジュアルスタイル？ | アニメ（ジブリ風）/ ドキュメンタリー実写 / コーポレートCG / ライフスタイル |
| ナレーター声 | 落ち着いた女性（推奨）/ 落ち着いた男性 / 力強い男性 / 明るい女性 / なし |
| 字幕焼き込み？ | 焼き込み（推奨）/ SRT別出力 / なし |
| BGM？ | ブランドのシグネチャー音源を使う（推奨） / 新規に生成 / フリー定番曲 / なし　→ 詳細は `music` スキル |
| アスペクト比 | 16:9（推奨）/ 9:16 / 1:1 |

※ **ショート（9:16・〜60秒）・SNS拡散狙い・「流行りのBGM」希望のときは、AI生成より "YouTuber定番のフリー曲" を選ぶと刺さる。`references/bgm-selection.md` 参照（調査→選定→取得→ミックスの定型と著作権ルール）。**

既存台本がある → そのまま読み込み Phase 1 構成検討へ。
台本なし → Phase 1 で構成を一緒に作る。

---

## Phase 1: 台本構成設計

**目標**：起承転結のある12シーン（標準）を設計する。

### 標準構成テンプレ（2〜3分動画）

| # | 役割 | 尺 |
|---|---|---|
| ① | オープニング・問題提起 | 10秒 |
| ② | 社会トレンド・背景 | 15秒 |
| ③ | 数字・市場規模 | 20秒 |
| ④ | ローカル文脈・日本市場 | 10秒 |
| ⑤ | 現状の課題 | 15秒 |
| ⑥ | サービスA の強み | 10秒 |
| ⑦ | サービスB の強み | 10秒 |
| ⑧ | 統合・コア（ヒーローカット） | 20秒 |
| ⑨ | 成長モデル・サイクル | 15秒 |
| ⑩ | 競争優位性 | 15秒 |
| ⑪ | 未来・ビジョン | 15秒 |
| ⑫ | クロージング・タグライン | 10秒 |

合計 165 秒（約2:45）。実際のナレ尺は20%増しを見込む。

ユーザーに**全12シーンの主旨と1〜2文の要約**を確認させる。

---

## Phase 2: ビジュアル方向性決定

`templates/prompts-*.md` から該当スタイルを読み込んで、以下を確定：

- 配色（暖色 / 寒色 / モノトーン）
- 主役（人物 / 風景 / 抽象）
- 配色（白＋金 / 濃紺＋ゴールド / クリーム＋ミント等）
- カメラワーク（スロードリー / 手持ち / タイムラプス）
- 質感（写実 / 水彩アニメ / フラットベクター）

ユーザーに**3つの候補**を提示し1つに絞る。

---

## Phase 3: シーン別プロンプト設計

選択スタイルのテンプレを使い、12シーン分のプロンプトを起草する。
プロンプト構造（汎用）：

```
[STYLE_PREFIX] (e.g., "Documentary cinematic shot of")
[SUBJECT] specific to the scene
[LIGHTING] (warm natural daylight / golden hour / soft afternoon)
[CAMERA] (handheld / dolly / shallow DOF)
[SETTING] specific to the scene
[MOOD] (warm / problem-statement / hopeful)
[STYLE_SUFFIX] (color grading, aesthetic notes)
no text overlays
4K cinematic 24fps
```

詳細は `templates/prompts-{style}.md` を参照。

---

## Phase 3.5: キービジュアル生成（画像起点・デフォルト）

**デフォルトは画像起点フロー**。text-to-video で直接生成するより、まず Creative の
`generate_image`（model: nano-banana-2。4K・複数参照に対応）で キービジュアルを作り、
それを `image_to_video` で動かす方が、構図・ブランド・被写体の一貫性を制御しやすい。
**画像も動画も同じ Creative コネクタ＝falキー1本で完結する。**

```
generate_image（model: nano-banana-2, 各シーンのキービジュアル, 4K, no text）
   ↓ 画像を確認・採否
image_to_video（採用画像 → 動画化, カメラワーク指定）
```

- 画像プロンプトは Phase 3 のシーン別プロンプトの [SUBJECT][LIGHTING][SETTING][MOOD]
  をそのまま流用し、末尾に `4K, photorealistic, no text overlays` を付ける。
- 被写体の一貫性が要る場合（同一人物・同一商品が複数シーンに出る）は、参照画像を `extra.image_urls` で渡す。
  **nano-banana-2 は人物参照を最大4枚、nano-banana-pro は最大5枚＋スタイル参照3枚**受け取れるので、
  別角度・別表情をまとめて渡すと安定する（1枚だけ渡す運用は過去のもの）。
- text-to-video を使うのは、抽象的・background 的なシーンで構図制御が要らない場合に限る。

> **同一キャラ／商品を“ブレさせず”動画化したい案件**（アニメキャラ・企業マスコット・VTuber・商品PR 等）は、
> **`references/character-consistency-pipeline.md`** の3工程レシピ（①キービジュアル → ②設定シート → ③i2v）を参照。
> ★最重要の落とし穴：`image_to_video` は **渡した画像が動画の1フレーム目**になる。設定シートを起点画像にすると
> シートそのものが動き出す。起点は必ず「実シーンのキービジュアル」、設定シートは `generate_image` の参照
> （`image_urls`）に渡して基準固定に使う——役割を分ける。

コスト目安：画像 約$0.08/枚（nano-banana-2・4K可）+ 動画 image-to-video 分。試作（Phase 4）は必ずこの後で挟む。

---

## Phase 4: ★試作（必ず挟む）

**最重要ステップ。全12本を一気に生成しない。** 生成したら `vp-core` STEP 3 の全コマ QA（`../vp-core/scripts/qa_frames.py`）を通してから見せ、不合格は `references/fix-ladder.md` の順で直す。

ヒーローシーン①と中盤の代表的なシーン（⑧推奨）の **2本だけ** を生成。

```
submit_video x 2
↓ 60秒待機
check_status x 2
↓ ダウンロード
ユーザーに見せて判断
```

判断分岐：
- ✅ OK → Phase 5へ
- ⚠️ もっと○○な感じに → プロンプト調整して再試作
- ❌ 別モデルで試したい → Kling O3（`kling30-i2v`）/ Seedance 2.0 / LTX 2.5 を AskUserQuestion で切替（Veo 3.1 系は fal で 2026-11-17 廃止予定のため出さない）
- 🔄 スタイル自体を変えたい → Phase 2に戻る

コスト：$0.80〜$1.50

---

## Phase 5: 残りシーン一括生成

**重要：fal.aiの並列ジョブ制限により、6本以上を同時投入するとForbidden発生。**

戦略：
- 5本ずつ2バッチに分割
- バッチ間に10秒待機
- Forbidden発生時は30秒待機 → 1本ずつ再投入
- ジョブIDを記録、 完了まで45〜60秒間隔でポーリング

モデル使い分け（2026現行・詳細は references/model-comparison.md が正本）：
- 環境・抽象（人物なし） → **`ltx25-fast`**（破綻リスクが低い領域を安く）
- 単独人物・複数人物・対話・握手 → **`kling30-i2v`（Kling O3）**（人物動作・最大6カット連結に強い。旧標準 Veo 3.1 Fast の置き換え）
- 激しい動き・多参照・モンタージュ → **Seedance 2.0**（コスパ＆モーション最強）
- ヒーローカット（最高品質）→ **`seedance20`（1080p/4K）** か `gemini-omni`
- ⚠️ **Veo 3.1 系（`veo31` / `veo31-fast` 等）は fal で 2026-11-17 廃止予定**。新規案件の既定にしない（`references/model-comparison.md` 冒頭）

鍵は fal 1本で全モデルに通る。毎案件 AskUserQuestion で枠を選ばせてよい。

詳細は `references/model-comparison.md` を参照。

コスト：$8〜$14（12カット・8秒・`ltx25-fast`＋`kling30-i2v` 中心。ヒーローを Seedance にすると上振れ）

---

## Phase 6: ナレーション生成 → `narration` スキルに委譲

**ナレの正本は `narration` スキル。ここでは方式を書かない**（二重管理をやめ、旧方式に戻る事故を防ぐ）。

- 原稿は**クリーンな漢字かな混じりのまま渡す**。字面を壊さない＝字幕と同一テキストで運用できる。
- 読みの補正は**発音辞書(.pls)に外出し**する。誤読検出は `scripts/jp_yomi_check.py`（pyopenjtalk）で機械化。
- 声は**日本語ネイティブ**（既定 **Konoha** / `T7yYq3WpB94yAuOXraRi`）。英語ベースの多言語voiceは使わない。
- 感情タグ（`[thoughtful]` `[calm]` `[serious]` `[confident]` `[hopeful]` `[warm]` `[excited]`）は行頭に置く。
  **12シーンの標準マップは `../narration/templates/voice-strategy.md` §3** が正本。
- 手順・辞書登録・プラン要件・トラブルシュートは **`../narration/SKILL.md`** を参照。

> ⚠️ **旧方式は廃止**。原稿のひらがな化・カタカナ強制・二重母音化・々ハック（「27年→にじゅうななねん」
> 「データ→デエタ」等）と GENEL voice 固定は、v2 で発音辞書方式に置き換わった。過去版の Phase 6 を
> 参考にしないこと。

## Phase 7: SRT字幕生成

`scripts/make_subs.py` を使う。各シーンのナレ実時間を測り、文字数比例でタイミング配分。

```bash
python3 scripts/make_subs.py \
  --scenes "scene_01:11.42:人の価値は…|02:23.72:今、世界は…|..." \
  --out subtitles.srt
```

字幕テキストは**漢字交じりの自然表記**。v2 のナレは同じクリーンテキストを使うので、
**字幕とナレ原稿は同一テキストで運用できる**（読みの補正は発音辞書側が持つ）。

---

## Phase 8: ffmpeg合成

`scripts/build_video.sh` を実行。以下を行う：

1. **シーン別合成**：動画と narration の尺を合わせる
   - PTS factor = target_duration / source_video_duration
   - target = max(narration_duration, source_video_duration) + 0.3秒
2. **連結**：12シーンを concat
3. **BGMミックス**：volume=0.16〜0.18 (-15dB前後)、fade in 1.2s / fade out 2s。
   - **途切れ防止**：曲尺 ≥ 動画尺の曲を選び **ループしない**（`stream_loop` の継ぎ目は"途切れ"に聞こえる）。足りない時のみ acrossfade でループ。末尾は必ず 2秒フェードアウトし、`volumedetect` で末尾が十分小さいか確認。
   - フリー定番曲を使う場合の取得・選定・著作権は `references/bgm-selection.md` を参照（Web音源は Claude in Chrome で取得 → `~/Downloads` を mount → cp）。
4. **字幕焼き込み**：黒文字＋白縁取り、Noto Sans JP

**重要：必ず /tmp で作業し、最後に Drive に cp する。Drive直接書き込みは sync 干渉でファイルが壊れる。**

長時間処理（字幕焼き込み等）は `nohup ... &` でバックグラウンド実行 + ポーリング。

---

## Phase 9: 最終納品

3つの出力ファイルを提示：

| ファイル | 用途 |
|---|---|
| **final.mp4** | 公開用本命（BGM＋字幕） |
| final_no_subs.mp4 | 字幕なし（別字幕入れたい人用） |
| composite_no_bgm.mp4 | BGMなし（別BGMに差し替え用） |
| subtitles.srt | CapCut/YouTube/Premiere取り込み用 |

出す先（YouTube チャンネルなど）がまだ無い・会社と個人のどちらで出すか決まっていないときは、`references/publish-channel.md`（発信の場を用意する）で確かめる。人に見せない動画は「限定公開」が既定。

加えて累計コストを表示：

```
動画12本: $X.XX
ナレ12本: $0.30
BGM: $0.20
合計: $X.XX
```

---

## 必読参照ファイル

このスキルが発動したら、まず以下を `Read` する：

1. `references/pitfalls.md` — 落とし穴と回避策（実戦から）
2. `references/model-comparison.md` — 動画・音声・音楽モデル使い分け
3. `../narration/SKILL.md` — ★ナレの正本（クリーンテキスト＋発音辞書。声・モデル・感情タグ）
4. `../narration/templates/voice-strategy.md` — 声の選択・感情タグマップ（12シーン標準）
5. 該当する `templates/prompts-{style}.md`
6. `references/bgm-selection.md` — ★ショート向けBGM選定（YouTuber定番フリー曲・取得・著作権・途切れ防止）
7. `references/moveboard.md` — ★ムーブボード（線駆動のカメラムーブ＋reference-to-video。6プリセット・カメラ語彙・著作権注意）
8. `references/drone-aerial-fpv.md` — ★ドローン空撮プリセットの詳細（ヒアリング→クリーン起点→6ビート→Seedance 2.0）
9. `references/fix-ladder.md` — ★不合格カットの直し方（切る→引き直し→局所修正→起点画像を edit→end frame→分割→コンテに戻る）
10. `references/character-consistency-pipeline.md` — ★キャラ／商品の一貫性モード（キービジュアル→設定シート→i2v。i2vは起点画像=1フレーム目の罠も）
11. `references/publish-channel.md` — ★発信の場を用意する（会社か個人か・Workspace で YouTube がオンか・ブランドアカウント・ログイン台帳への記録・限定公開の既定）

## 必須スクリプト

`scripts/build_video.sh` がffmpegパイプライン全体を実行する。
`scripts/make_subs.py` がSRTを生成する。

## ユーザー体験の原則

✅ 必ず守る：
- フェーズごとに確認を取る（一気に全工程を流さない）
- 試作（Phase 4）を挟む
- コスト見込みを毎フェーズ前に提示
- 既知の落とし穴は最初から回避
- 鍵が足りないときは「今いっしょに用意しますか」と聞き、用意するなら `own-keys-setup` に渡す（前提の「鍵の確かめ」）

❌ 絶対やらない：
- 大量並列投入してForbiddenを浴びる
- 純粋ひらがなナレ
- Drive直接書き込み
- ブロッキング呼び出しでタイムアウト
- 足りない鍵を「鍵設定で預けてください」と伝えるだけで終わる

---

## 想定する所要時間とコスト

| シナリオ | 動画モデル | 合計コスト | 所要時間 |
|---|---|---|---|
| 標準（LTX 2.5 Fast＋Kling O3） | $10 | $11 | 60分 |
| 高品質（＋ヒーローを Seedance 2.0 1080p） | $15 | $16 | 75分 |
| 9:16縦版併発 | +$5 | +$5 | +30分 |

残予算が少ない場合は、シーン数を 12 → 8 に圧縮するなど提案する。
