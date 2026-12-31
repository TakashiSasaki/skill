# 一覧取得と引き継ぎ

## 作業前に

使っている SQLite の実体をアプリの保存場所表示で特定する。Drive 同期フォルダ内のコピー、添付用 ZIP 内の seed、古い版の初期ファイルを混同しない。別エージェントに任せるときは、許可範囲、対象 DB の版、作業コピー、実行 ID、未処理入力、最後に検証した成果物を引き継ぐ。認証情報は渡さない。再実行に必要なものはここに同梱している。

- 読み取り作業者が複数でも、同じ SQLite に書く担当はひとり。原本の Drive ID を唯一の照合キーとする。内部の file_key は設置先ごとに違ってよい。
- アプリを閉じて SQLite のバックアップ API を使う。WAL だけ新しくなっている場合があるため稼働中にデータベースの本体だけをコピーしない。
- 直前の本人の編集を残したまま更新する。作業中に元の台帳が変わった場合、そのまま差し替えず、改めて最新コピーに取得済み JSONL を再適用する。レコードごとに Drive ID と revision を照合する。
- 管理端末を跨ぐ場合、元の DB と JSONL は本人が許可した非公開経路に限る。スキルだけを配布する場合はデータは不要。
- 初回は手元で `python scripts/catalog.py --db WORK.sqlite3 init` を実行する。すでに台帳があれば SKILL.md の copy または upgrade を使う。ユーザーのアプリが開いている元データに直接適用しない。

## 一覧の取り方

### コネクタを使う場合

スキル同梱の `scripts/collect.mjs` は JavaScript の例で、必要なのは次の三つの関数だけ。コネクタの現在の仕様に合わせてアダプターを用意する。エージェント固有のツール名は置き換える。異なる言語でも同じ入出力にすればよい。

- getRoot() は get_file_metadata(fileId="root") などで実際の root ID、mime_type、title 等のオブジェクトを返す。既存 DB の folders で parent_id が NULL の実 ID と一致すること。文字列 root は検索時の別名に限る。
- listPage(args) は list_folder_page を使い、files と next_page_token のあるデータを返す。最初のフォルダは root、その後は ID に対応するフォルダ URL を使う。page_size はツール上限内。files が空でも次ページがあれば同じフォルダの続きを取る。上限のある単純なフォルダ取得や検索結果の先頭だけで全件とは言えない。エラーは空配列に置換せず例外にする。
- savePage(obj) は各ページをローカルで JSON オブジェクト 1 行にして直ちに保存し、書き込み完了まで待つ。本文や URL は端末に表示しない。保存先は新規のアクセス制限した作業ファイル。認証とページ継続トークンは保存しない。中断したら同一実行の既存行を prior に渡し、完成したフォルダを再利用する。途中のフォルダは先頭から取り直す。取得の長期化・大きな変更時は新しい走査に分ける。

```js
import {collect} from './scripts/collect.mjs'
const summary = await collect({getRoot, listPage, savePage, prior, limit: 500})
```

対象の全フォルダをたどり終え、最後の checkpoint が complete になったときだけ以下を使う。全ページの連番、空ページ、親 ID、重複、一意なルート、すべての子フォルダの到達性を検査して、末尾に件数と SHA-256 を付ける。入力の世代は混ぜない。

```sh
python scripts/seal.py RECEIPTS.jsonl FULL.jsonl
python scripts/catalog.py --db WORK.sqlite3 inventory --run RUN01 --input FULL.jsonl --full
python scripts/catalog.py --db WORK.sqlite3 inventory --run RUN01 --input FULL.jsonl --full --apply
```

### Google Drive API や他のエージェントを使う場合

認証済み、読み取り専用の Drive API v3 を使う。認証をチャットに貼り付けない。ファイル単位の差分が分かっているなら下記の JSONL を直接作る。定期点検時は files.get で root の実 ID を確認し、files.list に `'<親ID>' in parents and trashed=false` を指定して繰り返す。fields に nextPageToken と incompleteSearch と必要な files の項目を含める。共有ドライブ全体や無関係な共有アイテムに拡張しない。folder と shortcut は別に数え、shortcutDetails は記録する。権限範囲が不十分なときは部分調査として扱う。

- メタデータの推奨項目は id、name、mimeType、parents、modifiedTime、createdTime、size、shared、version、headRevisionId、md5Checksum、sha256Checksum、capabilities、shortcutDetails、description、trashed、driveId。実際に安全に受け取った追加項目も保持する。秘密のダウンロード参照、権限付与用の鍵などは入れない。
- changes.list 等の差分を使える場合は、基準となる全件一覧を収集する直前に変更カーソルを取得し、全件処理後に差分を適用する。カーソルは認証を扱う取得側の保護された保管場所に置く。全ページを永続化した後にだけ先へ進める。失効時は再棚卸しする。差分に新しいフォルダがあればその中身も列挙する。親をたどって現在の対象内であることを確認する。
- removed、trashed、親の消失、アクセス不可は区別して手元の未解決記録に残す。これらを通常の現行ファイルとして取り込まない。省略や API のエラーを削除・移動の証拠にしない。全件走査で消えたファイルは inventory_status の not_seen とし、履歴を温存する。
- API から取得済みの完全な Python の列挙結果は `inventory.write_manifest(out, rows, root_id, complete=True, observed_at=when)` で封印できる。ハッシュは伝送・保存の整合性を確認するもので、漏れがない証明は収集側の走査記録も必要。確認できなければ --full を使わない。

## JSONL 仕様

UTF-8、1 行 1 オブジェクト。下記は架空の ID。初回取り込みではルートと途中のすべてのフォルダを含める。同じ名前でも Drive ID が違うものは別件。親が複数なら勝手に決めず解決する。

```jsonl
{"id":"EXAMPLE_ROOT","name":"マイドライブ","mimeType":"application/vnd.google-apps.folder"}
{"id":"EXAMPLE_FOLDER","name":"参考資料","parents":["EXAMPLE_ROOT"],"mimeType":"application/vnd.google-apps.folder"}
{"id":"EXAMPLE_DOC","name":"資料","parents":["EXAMPLE_FOLDER"],"modifiedTime":"2025-01-02T10:00:00Z","mimeType":"application/vnd.google-apps.document","shared":true}
```

- コネクタの title、parent_ids、mime_type、modified_time、created_time、file_size_bytes も使える。サイズ不明は null。時刻はタイムゾーンを含める。ファイルでは更新日時が必須。取得不能の項目は別ファイルに保留し、全件扱いを見送る。
- 受け取った種類、ID、親、版が同じファイルは本文を再取得しない。タイトル・親の変更だけなら検索用パスを更新し、フォルダの変更は子孫にも反映する。更新日時・MIME・既知のサイズ、対応するハッシュや headRevisionId が変わったときに再取得を計画する。版番号だけの変更は権限変更でも起こるため手掛かりとして保持する。
- 同じ RUN、同一データを再送しても二重登録しない。run_manifests は一覧単位の証跡、drive_events は受信した安全なメタデータ、inventory_versions は最新の照合値に対応する。旧版から引き継いだイベントには、一覧の元の配列を順序通り保持した行がある。列名は当該 run_manifests.proof_json の row_fields と receipt_fields に記録される。
- live DB に更新がある場合は version 4 の移行先を検証する。SQLite の保存先や配布 ZIP は利用者の非公開領域に限る。
