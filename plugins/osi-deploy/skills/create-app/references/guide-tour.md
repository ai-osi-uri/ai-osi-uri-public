# ガイドツアー — 仕事の流れを見る、見本で操作を練習する

> create-app の Step 1-E（台本）・Phase 4（組み込み）・Phase N-1.5（レビュー）から必ず読む。update-deploy で画面を変えたときも読む。
> 部品は [../assets/guide-tour.js](../assets/guide-tour.js)（依存なし・1 ファイル）。get_skill の file に `assets/guide-tour.js` を渡すと読める。
> 画面の組み方は [screen-structure.md](screen-structure.md)、動きの秒数は [motion-standard.md](motion-standard.md)。

## なぜか

アプリは速く・たくさん作る。作った人と使う人が違い、お客さまの会社の中でも作った人・使う人・決める人が分かれる。
初めて開いた人は、どこを見て何をすればいいかが分からない。説明書は読まれない。
**画面の上で「ここを見て、これをすると、今までの仕事がこう変わる」を順に見せれば、説明する人がいなくても伝わる。**
商談・納品の場でも「次へ」を押してもらうだけで説明が終わる。

人が使う画面を持つ新規の本番アプリでは、ガイドツアーを標準で付ける。試作は操作を体験することが目的のときに付ける。
通常は安全な閲覧モード。操作体験が目的なら、実データから隔離したデモで練習モードを用意する。

## 閲覧モードの形（既定）

| 部分 | 決まり |
|---|---|
| 始め方 | ヘッダーの右側に「▶ ガイドツアー」ボタン（`data-guide-tour-start`）。いつでも押せて、何度でも見直せる |
| 初めての人 | 初めて開いた人には 1 回だけ自動で始める。閉じる・最後まで見る、のどちらでも「見た」にして、2 回目からは出さない |
| 見せ方 | 案内する場所をオレンジの枠で囲み、周りを暗くする。その横に吹き出しを出す（右→左→下→上の順で収まる側。狭い画面は下に貼りつける） |
| 吹き出しの中身 | ① 段階の名前と手順番号（例「A. 準備　STEP 2」）② 見出し ③ 説明（大事な語は太字）④ 緑の枠の一言（今までと何が変わるか）⑤ 進み具合のバー ⑥「4 / 19」⑦ ‹ 前へ・次へ › ⑧ 右上の × |
| 操作 | 次へ・前へ・×・Esc・←→。案内中は後ろの画面を押せない（間違えて操作しない） |
| 画面をまたぐ | 歩ごとに画面（URL）を持てる。次の歩が別の画面なら、そこへ移ってから枠を出す（移っている間は「画面を開いています…」） |
| 動き | 吹き出しは motion-standard #049 モーダルの開く動き（0.32 秒・easeOutCubic）、枠の移動は 0.3 秒（easeInOutCubic） |
| 色 | 枠と進み具合はアクセントの色（既定はオレンジ `--gt-accent`）、「次へ」と太字は主色（既定は濃紺 `--gt-brand`）。アプリの `docs/design.md` に合わせて CSS 変数だけ変える |

## 必要な部品だけを案件ごとに採用する

表示と操作の既定は [guide-tour.js](../assets/guide-tour.js)。台本、色、役割別の条件はアプリ側で管理する。既存の案内や個別の操作要件に合わない場合は、同じ安全条件を満たす別実装を選べる。1社の変更で他のアプリまで置き換えない。

1. アプリの作業用コピーで、出所と内容を確認した単一ファイルを選ぶ。共通版の変更時もアプリごとに採用する。まず1件で試し、対応端末、操作と復旧を検証する。
2. 下の例で `SKILL` は手元に取得した create-app のフォルダ、`APP` はアプリのルート、`VERSION` は候補の実際の版名。現在の版と候補の差分を確認する。初回で配置先が既にある場合は、既存ファイル自体を候補にして先にその版を登録する。
3. `preview` は読み取り専用。結果の `pin` と `base` をそれぞれ `PIN` と `BASE` に設定し、採用するときだけ `adopt` を実行する。アプリ独自版では両方のコマンドに `--override` を追加する。独自版から共通版へ移る場合のみ、代わりに `--resume-shared` を明示する。

```sh
tool="$SKILL/scripts/flow_component.py"
source_file="$SKILL/assets/guide-tour.js"
python3 "$tool" preview --root "$APP" --target public/guide-tour.js --source "$source_file" --version "$VERSION"
python3 "$tool" adopt --root "$APP" --target public/guide-tour.js --source "$source_file" --version "$VERSION" --pin "$PIN" --base "$BASE"
python3 "$tool" status --root "$APP" --target public/guide-tour.js
```

- 版名の使い回し、手編集や他の更新と競合したら上書きしない。手編集を退避し、採用記録と一致する状態から差分を別の版として試す。候補と配置先は分け、書き込み中は同じ場所を編集しない。
- 直前の版へ戻すときは `status` で `previous` を照合し、現行の `pin` を `CURRENT` に設定して `python3 "$tool" rollback --root "$APP" --target public/guide-tour.js --pin "$CURRENT"` を実行する。初回導入の取り消しは作業用コピーの差分で扱う。
- `.app-components/` は版と内容の控え。アプリのソースと一緒に保管し、公開ファイルから除外する。鍵や顧客データを含むファイルは使わない。ツールは手元のファイルだけを変更する。採用・復旧の両方で以下の実動確認を行い、本番反映は通常の公開手順で扱う。

## 中身（台本）の作り方 — 要件定義書から作る

ツアーの中身は、**アプリを作るたびに要件定義書（と議事録）から作る**。画面を見てから後付けで書かない。
台本は `docs/tour.md`（人が読む）と、そこから起こした歩の配列（`lib/tour.ts` など）の 2 つ。

1. **業務の流れの順に並べる。** 画面の並び順ではなく、要件定義書の業務フロー（準備→毎回の仕事→確認・記録）の順。段階ごとに `section`（例「A. 準備（試験ごと・改訂ごと）」「B. 来院ごと」）を付ける
2. **1 歩 = 1 か所 × 1 つのこと。** 「どこを見るか」と「何をするか」を見出しに、説明は 2〜3 文。1 画面 2〜4 歩、全体で 8〜20 歩を目安
3. **ビフォーアフターを入れる。** 要件定義書の「今の業務の困りごと」から、その歩で何が変わるかを `point`（緑の枠）に一言で書く（例「フォーマット・読み取り・入力が、すべてこの 1 つの表を見るので、ずれが起きません」）。全部の歩に付けず、変わる所だけ
4. **はじめと終わりに挨拶の歩。** はじめは「このアプリで何ができるようになるか」（対象なし＝画面の真ん中）、終わりは「次に何をすればいいか」
5. **言葉は使う人の言葉。** 画面の文言・相手の業務の言葉で書く。中の仕組みの名前（API・テーブル名）は書かない。案件の内情やこちらの狙いは書かない（相手に渡すものなので）
6. **役割で中身が違うなら分ける。** 役割ごとに見る画面が違うときは `when` で出し分ける（例：作成する人と承認する人）
7. **空の画面を案内しない。** 見本は「見本」と明記して画面内の一時データで見せる。実際の台帳や集計には入れない

台本の歩の形（`docs/tour.md` にも同じ表で書く）：

| 項目 | 中身 |
|---|---|
| `id` | 歩の名前（英数字） |
| `page` | その歩を出す画面の URL（例 `/orders`）。1 枚の画面で済むアプリは省く。**画面が 2 つ以上あるアプリでは全部の歩に書く** |
| `target` | 案内する場所の名前。その要素に `data-tour="名前"` を付ける。省くと画面の真ん中に説明だけ出す |
| `section` / `step` | 段階の名前 / 手順番号（任意） |
| `title` / `body` / `point` | 見出し / 説明（`**太字**` と改行が使える）/ 何が変わるか（任意） |
| `before` | URL の無い切り替え（タブを開く・1 枚の HTML で表示を切り替える）が要るとき、出す前に呼ぶ関数 |
| `when` | false を返すとその歩を飛ばす（役割の出し分け） |

**案内する場所は `data-tour` で指す。** class や DOM の形で探さない（見た目を直すたびに壊れるため）。
`data-tour` は画面を直しても残す。消したら台本も直す。

## 組み込み方

### Next.js（App Router）

1. 上で選んだ版を `public/guide-tour.js` から読み込む。配置済みのファイルを重ねてコピーしない
2. 歩の配列を `lib/tour.ts` に書く（台本から起こす）
3. ヘッダーにボタンの部品を置く：

```tsx
// components/GuideTourButton.tsx
'use client';
import Script from 'next/script';
import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { tourSteps } from '@/lib/tour';

declare global { interface Window { GuideTour?: { init: (o: object) => void } } }

export default function GuideTourButton() {
  const router = useRouter();
  const init = () => window.GuideTour?.init({
    steps: tourSteps,
    navigate: (path: string) => router.push(path), // 画面をまたぐ歩で、読み直さずに移る
    storageKey: 'APP_SLUG',                         // アプリごとに変える（「見た」の記録の名前）
    autoStart: true,
  });
  useEffect(() => { init(); }, []); // 2 回目以降の表示（スクリプトが読み込み済み）
  return (
    <>
      <Script src="/guide-tour.js" strategy="afterInteractive" onLoad={init} />
      <button type="button" data-guide-tour-start className="guide-tour-start">▶ ガイドツアー</button>
    </>
  );
}
```

- ボタンはログインした後の画面の共通の枠（layout）のヘッダーに置く。ログイン画面には置かない
- 管理画面と利用者画面が分かれていれば、ツアーもそれぞれに作る（`storageKey` を分ける）
- ボタンの見た目は副ボタン（枠つき・アクセントの色の文字）。主ボタンより目立たせない

### それ以外（1 枚の HTML の試作・Vite・Electron・App Builder に渡すローカルのアプリ）

```html
<script src="guide-tour.js"></script>  <!-- 1 枚の HTML の試作なら、中身を <script> にそのまま貼る -->
<script>
  GuideTour.init({ steps: [ /* 台本 */ ], storageKey: 'APP_SLUG' });
</script>
```

- URL で画面が切り替わらないアプリは、`page` を使わず `before` で表示を切り替える（例 `before: () => showView('format')`）
- `navigate` を渡さないと、別の画面の歩は `location.assign` で移り、読み直した先で続きから出る（`init` を各画面で呼ぶこと）

## 練習モード（隔離したデモ専用）

「顧客一覧で見本の顧客を選ぶ → 顧客詳細で店舗タブを押す → 店舗ごとの値が出る」のように、仕事の順に実際のボタンを一つずつ押してもらう。
閲覧用の「次へ」や矢印キーで省略できない。最後に、操作で何が分かったかと次にすることを示す。

1. **先にデモを隔離する。** 実データを読めない見本専用の画面と権限を使う。デモのボタンはローカルの表示切り替えだけにし、実データへの書き込み、外部送信、課金をサーバー側でも許可しない。属性やツアー部品ではアプリの処理内容を保証できない。隔離できない場合は閲覧のみ。
2. 見本の範囲に `data-tour-sample`、操作対象に `type="button"` と `data-tour-action` を付ける。許可するのは `open`（開く）、`select`（選ぶ）、`preview`（プレビュー）だけ。フォーム内のボタン、リンク、保存・削除・送信・決済などのボタンに付けない。
3. `practice.isDemo` はサーバーで確認したデモ環境と見本セッションでだけ同期的に `true` を返す。URL やブラウザの保存値だけで判定しない。練習開始は本人が「見本で練習」を押したときだけ。通常の初回自動案内は閲覧モードのまま。
4. `practice.steps` は専用の台本。各歩に見本領域で一意な `target`（英数字・ハイフン・下線）を付け、最後の結果以外はボタンと同じ `action` を書く。次の対象は操作で初めて見えるものにする。複数画面なら `page` に実際のパス（クエリ等を含む）を指定する。練習中は URL の一致を確かめるだけで、直接移動しない。`before`・`when` は使わず、役割別に台本を渡す。

同じ画面で表示を切り替える例。ボタンの処理は見本の画面に実装する。複数画面ではページを再読み込みしない画面遷移を使う。

```html
<button type="button" data-guide-tour-practice>見本で練習</button>
<div data-tour-sample>
  <button type="button" data-tour="customer" data-tour-action="open">見本の顧客を開く</button>
  <section id="sample-details" hidden>
    <h2>見本の顧客の詳細</h2>
    <button type="button" data-tour="stores" data-tour-action="select">店舗</button>
    <p data-tour="summary" hidden>見本の店舗は 2 件です</p>
  </section>
</div>
```

```js
const sample = document.querySelector('[data-tour-sample]');
document.querySelector('[data-guide-tour-practice]').onclick = () => {
  sample.querySelector('section').hidden = true;
  sample.querySelector('p').hidden = true;
};
sample.querySelector('[data-tour="customer"]').onclick = () => { sample.querySelector('section').hidden = false; };
sample.querySelector('[data-tour="stores"]').onclick = () => { sample.querySelector('p').hidden = false; };
GuideTour.init({
  steps: tourSteps, // 閲覧用
  practice: {
    isDemo: () => session.isDemo === true && session.sampleOnly === true,
    steps: [
      { id: 'list', target: 'customer', action: 'open', title: '見本の顧客を開いてください' },
      { id: 'detail', target: 'stores', action: 'select', title: '顧客詳細で「店舗」を押してください' },
      { id: 'result', target: 'summary', title: 'この顧客の店舗数が分かります', body: '次は店舗ごとの内訳を確認しましょう。' }
    ]
  }
});
```

開始時に見本を初期状態に戻す。独自の開始ボタンからは `GuideTour.practice()` を呼んでもよい。許可条件を満たさず `false` が返った場合は、閲覧モードを案内する。
押した後、次の対象が `waitMs`（既定 8 秒）以内に出ない場合は中断を表示する。途中で ×・Esc・`GuideTour.close()` で取り消せる。再開は見本の最初から。練習の進み具合を保存したり、閲覧済みにしたりしない。

## 確かめ方（レビューで実画面を使う）

- ヘッダーの「▶ ガイドツアー」を押し、**最後の歩まで「次へ」で進める**。どの歩でも枠が案内する場所を囲み、
  ブラウザのコンソールに `[guide-tour] 案内する場所が見つかりません` が 1 回も出ないこと
- 画面ごとに `GuideTour.check()` を呼ぶと、その画面で見つからない歩の id が返る（空の配列なら通過）
- 1440px 幅とスマホの幅（390px）で撮り、吹き出しが画面からはみ出さず、枠と重ならないこと
- 初めての人（ブラウザの記録を消した状態）で開くと自動で始まり、閉じて開き直すと出ないこと
- 台本（`docs/tour.md`）が業務の流れの順で、ビフォーアフターの一言が入っていること
- 練習モードは見本の一覧から最後の結果まで、ボタンを一つずつ押して確かめる。押す前や結果待ちに先へ進まず、対象外の場所は押せず、取り消し・時間切れでもデータ更新・外部送信・課金が 0 件であることを通信と記録で確かめる。スマホ幅でも操作対象に吹き出しが重ならないこと

## 直すとき（update-deploy）

- 既存の案内に影響する変更だけ、同じ更新で該当する台本・`data-tour`・操作対象を同期する。軽微な修正で未導入のツアーを新設しない

> 実例（2026-12）：紙の記録をシステムへ入力する仕事を支える試作（1 枚の HTML）に、ヘッダーのボタンから始まり、
> 段階名・手順番号・見出し・説明・ビフォーアフターの一言・進み具合を出すツアーを付けたところ、説明がとても楽になった。
> 作った人と使う人が違うお客さまの組織でも作り手の思いが伝わる、として全アプリの標準にした。
