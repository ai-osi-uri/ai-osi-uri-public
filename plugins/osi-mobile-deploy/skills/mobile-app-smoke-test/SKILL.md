---
name: mobile-app-smoke-test
description: |
  スマホアプリの起動確認を行い、実機で必要な確認とシミュレータでの結果を区別する。
  Simulator 用の .app や Emulator 用の APK を使い、Simulator / Emulator
  で起動してクラッシュを検知する軽量スモークテスト。落ちたら `mobile-crash-triage`
  に渡す。`deploy-mobile-app` / `mobile-update-deploy` から呼ばれる。
  単体では「Simulator で起動確認して」「全画面をタップして確認して」で発動。
# 手元が要る準備（get_skill が「手元の準備」の節を出す。導入手順は osi-core:local-setup）
local_setup: [mac, android]
# スキルの一覧（つないだときに Claude に渡す）に出す短い用途
label: スマホアプリの起動確認
---

# mobile-app-smoke-test — Simulator / Emulator でのスモーク起動確認

## 検証の範囲

この起動試験はクラッシュの検出を担当する。新規作成・更新の受入時は、続けて[実操作の確認](references/acceptance.md)を行い、起動と業務の成否を分けて報告する。

## 入力契約

| 項目 | 必須 | 説明 |
|---|---|---|
| `work_dir` | ✅ | モバイルリポの絶対パス |
| `targets` | 任意 | `ios` / `android` / `both`（既定: `both`） |
| `wait_seconds` | 任意 | launch 後の待機秒数（既定: 5） |
| `simulator_device` | 任意 | 既定: `iPhone 17 Pro` |
| `emulator_avd` | 任意 | 既定: `Pixel_8_API_34` |
| `flavor` | 任意 | dev / stg / prod（既定: dev）。iOS の scheme / configuration 選択に効く |
| `signin_after_launch` | 任意 | true にすると `ios-sim-auth-backdoor` を内部で呼び HomeView 到達を確認 |
| `walk_all_tabs` | 任意 | true にすると TabView 全タブ + 設定画面を巡回して screenshot を残す |

## ワークフロー

```
1. iOS の場合
   a. xcodegen generate（stale project drift の予防）
   b. .app を build（configuration は Debug-<Flavor>、単純 Debug は禁止）
   c. simulator を boot（既に booted ならスキップ）
   d. .app を install
   e. launch
   f. wait_seconds 待つ
   g. crash check（`xcrun simctl spawn <UDID> log stream --level=debug --predicate ...` or 単純に app が生きているかを PID で確認）
   h. signin_after_launch なら Custom Token deep link でサインイン → HomeView screenshot
   i. walk_all_tabs なら 5 タブ + 設定画面を巡回して screenshot 保存
2. Android の場合
   a. debug APK を build（./gradlew assembleDevDebug）
   b. emulator を boot
   c. adb install
   d. adb shell am start
   e. wait_seconds 待つ
   f. adb logcat で crash pattern を検索（FATAL EXCEPTION など）
3. 結果を返す
```

### Step 1: iOS

```bash
IOS_DIR="$WORK_DIR/apps/ios"
APP_NAME="$(basename "$(find "$IOS_DIR" -maxdepth 1 -type d -name '*.xcodeproj' | head -1)" .xcodeproj)"
FLAVOR="${FLAVOR:-dev}"
FLAVOR_CAP="$(echo "$FLAVOR" | awk '{print toupper(substr($0,1,1)) tolower(substr($0,2))}')"
# ← flavor=dev なら Dev、stg なら Stg、prod なら Prod

# Debug ビルド
cd "$IOS_DIR"
xcodegen generate

xcodebuild \
  -project "$APP_NAME.xcodeproj" \
  -scheme "${APP_NAME}-${FLAVOR_CAP}" \
  -configuration "Debug-${FLAVOR_CAP}" \
  -destination "generic/platform=iOS Simulator" \
  -derivedDataPath ./build \
  build

# ← configuration は必ず "Debug-Dev" 等の合成名。単純 "Debug" は resource bundle が
#    別ディレクトリに落ちて .app が中身空で fail する（xcodegen-project-regen 参照）

APP_PATH="./build/Build/Products/Debug-${FLAVOR_CAP}-iphonesimulator/$APP_NAME.app"

# .app 中身確認 (中身が無いビルド失敗の早期検出)
if [ ! -x "$APP_PATH/$APP_NAME" ]; then
  echo "❌ Build produced empty .app (no executable). Check configuration name."
  ls -la "$APP_PATH"
  exit 1
fi

# Simulator 起動
SIM_DEVICE="${SIMULATOR_DEVICE:-iPhone 17 Pro}"
SIM_UDID=$(xcrun simctl list devices "$SIM_DEVICE" | grep -oE '[0-9A-F-]{36}' | head -1)
if [ -z "$SIM_UDID" ]; then
  echo "❌ Simulator '$SIM_DEVICE' が無い。 xcrun simctl list devices で確認"
  exit 1
fi
xcrun simctl boot "$SIM_UDID" 2>/dev/null || true
open -a Simulator

# install + launch
xcrun simctl install "$SIM_UDID" "$APP_PATH"
BUNDLE_ID=$(defaults read "$(pwd)/$APP_PATH/Info" CFBundleIdentifier)
xcrun simctl launch --console-pty "$SIM_UDID" "$BUNDLE_ID" &
LAUNCH_PID=$!

sleep "${WAIT_SECONDS:-5}"

# crash check
if kill -0 $LAUNCH_PID 2>/dev/null; then
  IOS_STATUS="ok"
  kill $LAUNCH_PID 2>/dev/null || true
else
  IOS_STATUS="crashed"
  IOS_CRASH_LOG=$(xcrun simctl spawn "$SIM_UDID" log show --last 30s --predicate "process == '$APP_NAME'" 2>&1 | tail -100)
fi
```

### Step 2: Android

```bash
AND_DIR="$WORK_DIR/apps/android"
cd "$AND_DIR"

# Debug APK build
./gradlew assembleDevDebug -q

APK_PATH="$(find app/build/outputs/apk/dev/debug -name '*.apk' | head -1)"
PKG_NAME_DEBUG="$(./gradlew -q printApplicationId 2>/dev/null || echo com.example.myapp.debug)"

# Emulator 起動
EMU_AVD="${EMULATOR_AVD:-Pixel_8_API_34}"
if ! adb devices | grep -q emulator; then
  emulator -avd "$EMU_AVD" -no-snapshot -no-audio -no-window &
  # ブート完了待ち
  adb wait-for-device
  for i in $(seq 1 60); do
    BOOT_COMPLETED=$(adb shell getprop sys.boot_completed | tr -d '\r')
    [ "$BOOT_COMPLETED" = "1" ] && break
    sleep 2
  done
fi

# install + launch
adb install -r "$APK_PATH"
adb shell monkey -p "$PKG_NAME_DEBUG" -c android.intent.category.LAUNCHER 1
adb logcat -c   # clear previous logs

sleep "${WAIT_SECONDS:-5}"

# crash check
CRASH_LINES=$(adb logcat -d -s AndroidRuntime:E "$PKG_NAME_DEBUG:E" | grep -E "FATAL EXCEPTION|ANR in" || true)
if [ -n "$CRASH_LINES" ]; then
  ANDROID_STATUS="crashed"
  ANDROID_CRASH_LOG="$(adb logcat -d -s AndroidRuntime:E "$PKG_NAME_DEBUG:E" | tail -100)"
else
  ANDROID_STATUS="ok"
fi
```

### Step 3: 結果まとめ

```json
{
  "ios": {
    "status": "ok" | "crashed" | "skipped",
    "crash_log": "..."
  },
  "android": {
    "status": "ok" | "crashed" | "skipped",
    "crash_log": "..."
  },
  "duration_seconds": 47
}
```

---

## Simulator 座標系 — screenshot pixels ≠ tap points

`xcode_sim_screenshot` は **retina pixels** で画像を返し、`xcode_sim_tap` は
**points** で受ける。デバイスごとの倍率:

| Device | Screenshot | Point | Ratio |
|---|---|---|---|
| iPhone 17 Pro | 934 × 1911 | 402 × 874 | 0.43 |
| iPhone 15 Pro | 1179 × 2556 | 393 × 852 | 0.33 |
| iPhone 15 | 1170 × 2532 | 390 × 844 | 0.33 |
| iPad Pro 11 | 1668 × 2388 | 834 × 1194 | 0.50 |

**必ず変換して tap する**:

```
screenshot 座標 (275, 1780) を iPhone 17 Pro で tap する場合
→ tap 座標 (275*0.43, 1780*0.43) = (118, 813)
```

`xcode_sim_describe_ui` が accessibility tree を返してくれれば正確な frame が
取れるが、launch 直後や SwiftUI で ax label が付いてないビューでは空を返す。
その場合は screenshot + 座標変換で回避する（本 skill を使う典型パターン）。

---

## walk_all_tabs: 全画面パリティ E2E スイート

TabView + サイド画面を巡回して screenshot を残すパターン。回帰検知や
「Flutter → SwiftUI 移植で機能が抜けていないか」の証跡集めに使う。

iPhone 17 Pro の TabView 座標（5 タブ + 中央 + ボタン）:

```
Home    tap(40,  813)
Search  tap(118, 813)
Post +  tap(200, 813)
Notif   tap(277, 813)
Profile tap(356, 813)
```

各タブ tap 後 2 秒待って screenshot。設定画面は Profile 経由:

```
1. Home tab   → screenshot(home.png)
2. Search tab → screenshot(search.png)
3. Notif tab  → screenshot(notif.png)
4. Profile    → screenshot(profile.png)
5. Profile 右上「⚙️」pill を tap(352, 86) → screenshot(settings.png)
```

Post + ボタンは Sim ではカメラが動かないため tap しないでスキップする（実機
TestFlight でのみ検証）。

保存先は `/tmp/sampleapp_<screen>.png` にしておくと Claude が視認可能で
UI parity 判定に使いやすい。

---

## エラーハンドリング

| 症状 | 対応 |
|---|---|
| Simulator が boot しない | `xcrun simctl erase all && xcrun simctl boot ...` を提案 |
| Simulator device が無い | `xcrun simctl create` で作る、または簡単な device 名を指定 |
| Emulator が boot しない（30秒） | 60秒に延長、それでもだめならユーザーに Android Studio の AVD Manager を開いてもらう |
| adb がインストールされていない | `brew install --cask android-platform-tools` を案内 |
| Debug ビルドが失敗 | エラーログを提示、`mobile-crash-triage` は crash log 前提なので該当せず「build 失敗」として返す |
| crash した | `mobile-crash-triage` を呼ぶ提案をユーザーに提示 |
| .app が生成されるが executable 無し | configuration 名が Debug-Dev になっていない → xcodegen-project-regen |
| tap が効いていない | screenshot 座標をそのまま渡している。点比率で変換 (iPhone 17 Pro は 0.43) |
| signin_after_launch で LoginView から進まない | インストール済み .app が古い commit のビルド（DEBUG deep link handler 未組込）→ 再ビルド + 上書き install、詳細は ios-sim-auth-backdoor |
| walk_all_tabs で画面が変わらない | tap 座標が画面外（y=1780 等）に落ちている。0.43 倍する |

---

## 注意事項

- **IPA は Simulator にインストールできない**。IPA は実機用 (arm64) で Simulator は arm64/x86_64。必ず Debug ビルドの .app を使う。
- **release ビルドは Simulator で crash することがある**（App Attest / DeviceCheck が Simulator では動かない）。smoke test は debug ビルドで OK。
- **並列実行の注意**: iOS と Android を同時に走らせると Mac の負荷が高い。逐次でも 1〜2 分で終わる。
- **wait_seconds を長くしても保証にはならない**。深いバグは実機 / 実データで初めて出る。あくまで「起動時 crash 検知」の位置づけ。
- **configuration 名は必ず Debug-<Flavor>**。単純 "Debug" は xcodegen 環境では存在しない or 破損ビルドを作る。
- **signin_after_launch を使う前提条件**: install する .app が DEBUG deep link handler を組み込んだ commit でビルドされていること（詳細 ios-sim-auth-backdoor Part B §3）。
