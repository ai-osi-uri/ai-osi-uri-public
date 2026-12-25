---
name: vp-corporate-narrated
description: AI動画の「ナレ付き企業動画」メソッド。IR・採用・PR・会社説明・ピッチなど、指定尺に合わせて台本・ナレーション・字幕と必要な音楽を組む（標準例は2〜3分）。中核は「①場面ごとの台本を設計し ②各シーンの画像起点プロンプトを書き ③ナレ原稿をTTS最適化（感情タグ＋誤読対策）で書く」こと。ナレは先に生成して尺を実測し、その尺でシーンを切る。書いた台本・ナレ原稿・プロンプトは vp-core の承認ゲートに通し、承認後に生成→字幕→ffmpeg合成→BGMミックスする。「採用動画」「会社説明動画」「IR動画」「PR動画」「ピッチ動画」「ナレーション付き動画」「2〜3分の企業動画」などのリクエストで、オーケストレータ ai-video-production から呼ばれる（単独指定も可）。想い・らしさを世界観から伝える情緒型の1本は vp-brand-film。1枚＋カメラムーブだけは vp-moveboard、キャラの躍動アクションは vp-character-action。
requires_connectors:
  - server: ai-osi-uri-creative
    provision: user-install
    tools: [generate_image, image_to_video, submit_video, check_status, generate_speech, generate_music]
# スキルの一覧（つないだときに Claude に渡す）に出す短い用途
label: ナレ付き会社紹介動画
---

# vp-corporate-narrated — ナレ付き企業動画（プロンプト＆台本作者）

台本、シーン別の画像起点プロンプト、ナレーション原稿を作る。指定尺を維持する。45秒・60秒なども、見せたい内容に合わせて各場面の長さとカット数を調整する。
生成ループ（承認ゲート→生成→検証→連結）と納品は `vp-core` に委譲し、本メソッドは**中身（何を言い・何を映すか）**を作る。

**正本テンプレ（必ず参照）**：
- スタイル別プロンプト雛形：`../ai-video-production/templates/prompts-{corporate|documentary|lifestyle|anime-ghibli}.md`
- ナレ：**`narration` スキルに委譲**（`../narration/SKILL.md`。声選択・感情タグ・発音辞書・誤読対策）
- BGM：`../ai-video-production/references/bgm-selection.md`（ショートはYouTuber定番フリー曲）
- モデル使い分け・単価：`../ai-video-production/references/model-comparison.md`
- 落とし穴／チェック：`../ai-video-production/references/pitfalls.md`・`../ai-video-production/references/checklist.md`
- 合成スクリプト：`../ai-video-production/scripts/build_video.sh`（ffmpeg一式）・`make_subs.py`（SRT）

## フロー

### 1. ヒアリング（`AskUserQuestion` 一括）
用途・指定尺・スタイル・ナレーション・字幕・音楽・縦横比を既存の依頼と台本から確認する。未決事項だけまとめて聞く。

### 2. 台本設計
指定尺の中に必要な場面を割り振る。次は2〜3分版の構成例。
①問題提起 ②背景 ③数字・市場 ④日本市場 ⑤課題 ⑥強みA ⑦強みB ⑧統合ヒーロー ⑨成長 ⑩優位性 ⑪未来 ⑫クロージング（合計≒165秒、ナレは20%増を見込む）。

### 3. ナレ原稿（→ narration スキルに委譲）
ナレの読み制御・声・発音辞書は **`narration` スキル**が担当する。本メソッドは
**台本（何を言うか）と感情タグ設計**だけ行い、原稿はクリーンな漢字かな混じりで書く（壊さない）。
- 声：既定 Konoha（`T7yYq3WpB94yAuOXraRi`）。感情タグ：[thoughtful]/[calm]/[serious]/[confident]/[hopeful]/[warm]。
- 生成手順・辞書・誤読対策は `../narration/SKILL.md` を参照。

### 4. ナレを先に生成して実測し、シーン尺を確定する
**指定された完成尺を守り、その範囲でシーン尺をナレの実測から決める。** ナレの台本、生成内容、費用を承認された範囲で進める。
- 原稿（2のシーン主旨＋3の文）をシーン単位で `narration` に渡して生成し、`ffprobe` で長さを測る。
- シーン尺 ＝ ナレ実測 ＋ 頭の間 ＋ 尻の間。溢れたら速度ではなく文を削る。
- 165秒は構成例の目安。実測が指定尺を超える場合は原稿やカット配分を見直し、指定尺を無断で延ばさない。

### 5. シーン別プロンプト（画像起点）
スタイルの `prompts-{style}.md` の構造（STYLE_PREFIX / SUBJECT / LIGHTING / CAMERA / SETTING / MOOD / STYLE_SUFFIX / no text / 4K）で必要なカット分だけ起草。
被写体の一貫性が要る人物・商品は `generate_image` の1枚目を参照に派生（character一貫が主目的なら vp-character-action を併用）。

### 6. 承認ゲート（vp-core）
台本・ナレ原稿・映像のプロンプトをまとめて提示し、承認後に映像を生成する。同一内容の承認は引き継ぐ。

### 7. 生成（vp-core｜試作必須）
- 代表カットを少数だけ試作して検品する。
- 試作の確認後、接続先の同時実行上限と承認された予算の範囲で並行生成する。
- モデル選択は `../ai-video-production/references/model-comparison.md` を参照。導入環境での提供状況と最新の公式情報を照合する。どちらかを確認できなければそのモデルは使わず、提供終了とも断定しない。

### 8. ナレの仕上げ・字幕・合成（→ narration / vp-core）
ナレ音声は4で生成済み。承認で原稿が変わったシーンだけ作り直す（jp_yomi_check→辞書→generate_speech）。
字幕と合成は必要なカット数で実施し、完成ファイルの実測尺・音声・字幕同期を確認する。

### 9. 納品
指定形式の完成ファイルと累計費用を提示する。派生版は依頼に応じて作る。

## 鉄則
- ❌ 一気に全12本生成（必ず試作）。❌ Drive直書き。
- ✅ ナレは narration スキルに委譲（クリーンテキスト＋発音辞書）。原稿の字面は壊さない。
- ✅ 声は日本語ネイティブ（既定 Konoha）。
- ✅ 承認済みのナレの実測に基づき、指定尺の範囲で各シーンの長さを決める。
- ✅ 文章（台本・プロンプト・ナレ）を先に承認 → それから生成（vp-core ゲート）。
- ✅ 音楽が必要な場合は使用を認められた素材だけを使う。

生成・承認・連結ループは `vp-core` に委譲し、本メソッドは台本・プロンプト・ナレ原稿の作成に責任を持つ。
