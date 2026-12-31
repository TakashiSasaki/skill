# 本文・構造の取り込み契約

## 読み直す前に

1. 既存の body_inventory と content_history を Drive ID で引く。同じ ID・更新日時で検証済みの本文や構造があれば分類し直すだけで済む。未取得ページや欠落した構造だけ再取得する。古い版と新しい版の断片を混ぜない。
2. コネクタは対象の ID、MIME、時刻、サイズ、権限を確認する。ID は本文に書かれたリンクから補わない。元ファイルを必要とする場合のみ、認証された読み取り結果を非公開の一時ファイルで処理する。返された署名付き URL、認証情報、実行環境のファイル参照をログ等に残さない。URL の宛先、期限、転送先は取得側の信頼できる実装で検証する。
3. エラー時は原因と読み取れた部分を保存する。同じ対象について今回取得分を残してから再試行する。429・一時的な障害は並列度を下げ、再試行の間隔を広げる。先頭だけの返却、ページ抜け、タイムアウト、文字化け、構造のみを空文書と呼ばない。
4. 集約担当は各ファイルの結果を UTF-8 JSONL にする。各行が独立した1ファイル、1回の取得結果。本文と構造を省略しない。複数の読み取り方法を別行で保存する場合、後の成功が現行表示になる。OCR や数式で補う際は前の内容を含む統合版を新たな取得として渡し、上書きで部分データに戻さない。最初の1件で取り込みと再構成を試してから規模を広げる。

## JSONL の例

```jsonl
{"drive_file_id":"EXAMPLE_DOC","modified":"2025-01-02T10:00:00Z","collected_at":"2025-01-02T12:00:00Z","method":"google-docs","status":"ok","scope":"返却された全段落。画像未読","text":"研究メモ\n一行目\n","raw":{"documentId":"EXAMPLE_DOC","offsetUnit":"UTF-16","paragraphs":[{"number":1,"offset":0,"length":4,"namedStyleType":"TITLE"},{"number":2,"offset":5,"length":3}]},"extra":{"notes":[]}}
```

| フィールド | 保存する値 |
|---|---|
| drive_file_id | 元の実 ID。内部キーで置き換えない。key を併記した場合は台帳の file_key と一致させる |
| modified | 取得対象側で確認した更新時刻。UTC オフセット付き。台帳と異なるときは changed として履歴保留 |
| collected_at | 受け取った時刻。省略時は SQLite への取込時刻を記録。過去の確認時刻を捏造しない |
| method, scope | 読み方と実際の到達範囲。例は google-docs、google-sheet、google-slide、word、excel、ppt、pdf-text、pdf-ocr、pdf-mixed、image-ocr、zip-members、html、dialog-json |
| text | 検索・再表示用の全取得文字列。可能な限り元の順序・改行を保つ。大きくても要約に置き換えない |
| source_text | 表示用に変換する前の別のテキストがある場合だけ入れる。例は HTML の原文、構造化会話・ノートブックの元 JSON。バイナリは入れない |
| raw, extra, metadata | 返却された段落構造、ヘッダー、ページ、シート、セル、数式、目次、抽出方法、位置情報、その他の安全なメタデータ。認証用項目は不要 |
| pages, page_map | PDF の総ページ数と、文字列順の [実ページ番号, 方法, 文字数] の配列。ページ区切りは `\n\f\n`。ページ抜けがあれば missing_pages に残す |
| ocr_confidence, confidence | OCR エンジンが返したスコアとページごとの値。精度の実測値とは区別する |
| sha256 | バイナリ原本を完全に読めた場合の照合値。部分取得なら別に prefix_sha256 等を用いる。版や同一性を推測で補わない |
| status, error | 下表の状態と安全な短い理由。個人情報や一時 URL を含む例外原文を記録しない |

| 状態 | 意味 |
|---|---|
| ok | scope の処理が正常終了。画像・注釈・数式・過去の版まですべて取得したことを意味しない |
| partial | ページ・タブの一部だけ、文字列の途中まで、または認識・復号に不足 |
| empty | 対象範囲に抽出可能な文字がない。内容自体が空とは限らない |
| structure | 目次やヘッダー、表の構造等のみ |
| changed | 更新日時・ID以外の照合情報の不一致、取得時の版が未確定。原IDが異なる結果は取り込まず隔離 |
| denied / missing / unsupported / error | 権限、対象不明、未対応、その他失敗。権限変更や保護解除をしない |

## 同梱アダプターと環境

- 基本 CLI、HTML・CSV・テキスト・JSON は Python 標準ライブラリ。任意の読取器に必要なライブラリだけを仮想環境に入れる。依存ライブラリは作業開始前に信頼できる配布元・バージョンを確認する。
- `scripts/prepare.py` は認証を行わない。--metadata には認証済みの取得と突合した 1 ファイル分の安全な Drive メタデータ JSON を渡す。--input には一時的な原本コピー、--result にはすでに抽出した JSON を渡す。サイズ違いを成功にしない。由来不明の一時ファイルに推測で ID を付けない。
- `scripts/docs/google-docs.js` は接続済みの読み取りアダプター用。plan の行には key、id、modified が入る。記録は段落、タブ、見出し、UTF-16 オフセットを含む。文書本文が空でも図などがないとは扱わない。
- `scripts/office/native.mjs` は接続済みの読み取り関数で動かす。戻り値の ID と時刻を確認し、元メタデータを bind して保存する。Google の表示値・実値・数式はそれぞれ区別する。式、マクロ、外部参照を実行しない。
- Office のローカル読取には lxml、openpyxl、xlrd 等を使う。従来形式を含むため [Office手順書](office.md) の対応形式と外部コマンドの要否を先に確認する。保護された文書や編集中の一時ファイルは保留する。
- PDF・画像には PyMuPDF、Pillow、必要に応じて Tesseract と日本語学習データを用意する。tesserocr、pillow-heif は必要時のみ。画像は向きや暗背景、複数フレームに注意。最初の OCR と代替結果、行座標、認識信頼度を残す。人物の特定、家族関係・健康状態の推定はしない。
- ZIP はディスクに展開せず目次を記録する。暗号・容量・圧縮比・入れ子・危険なパスに注意し、読み込んだ対象を記録する。文書の構造抽出には defusedxml、PDF には PyMuPDF が必要。構成員を独立の Drive ID と数えない。
- ファイルが非常に大きい場合、取得前に範囲を決める。完全な取得が難しければ、受信した区間、バイト数、総量、文字コードの境界、未取得範囲を必ず残す。取得済み本文を後で容量都合で切り捨てない。

```sh
python scripts/prepare.py --metadata RECEIPT.json --input TEMP.pdf --ocr first --out PART01.jsonl
python scripts/prepare.py --metadata OTHER_RECEIPT.json --result EXTRACTED.json --out PART02.jsonl
python scripts/catalog.py --db WORK.sqlite3 content --run RUN01 --input PART01.jsonl
python scripts/catalog.py --db WORK.sqlite3 content --run RUN01 --input PART01.jsonl --apply
python scripts/catalog.py --db WORK.sqlite3 stream --record 1 --stream body --out BODY.txt
python scripts/catalog.py --db WORK.sqlite3 stream --record 1 --stream details --out DETAILS.json
```

## 履歴・再開

content_records は過去分を含む。content_sources は現在使う記録へのポインタ、content_queue は最後の取得状態。正常な本文の後で取得失敗が起きても、既存本文を保護する。取得記録の本文・元テキスト・明細はそれぞれ body、source、details に格納する。content_parts を part_no の順に body_blocks と結合すると元の文字列に戻る。SHA-256 が一致するブロックを共有し、同一ファイル・同一取得結果の再送は二重保存しない。新しい取得時刻を含む再取得は別の履歴になる。

読み込み後は件数と文字数を照合し、上記 stream または SQL で受信データと再構成結果を比較する。失敗した取り込みはバッチ全体をロールバックする。署名、セッション情報、外部アクセスが必要な一時 URL 等を誤って含んでいないかも検査する。失敗した作業や再開待ちデータは安全に保ち、検証済みの原本の一時コピーだけを整理する。

## 受信内容の照合と中断

- 大きな処理は対象の取得時刻・ID・版を最初に記録し、返答のたびに本文、変換前文字列、表、段落、構造、補足、取得範囲を一時ファイルに書く。受信結果を保存する前に、分類や照合の都合で捨てない。サイズの相違などで統合できない結果は status が changed の別記録に残す。応答から秘密、一時 URL、原本バイナリを除く。取得していない部分を推測で埋めない。
- 取り込み後は抽出データと SQLite を突合する。本文・変換前文字列は元の Unicode 文字列とその SHA-256、構造は保存した JSON の全項目と型、ページ・セル範囲、複数取得分を確認する。入力 JSON の整形の違いは文字列の欠落と区別する。verify --deep は保存した各ストリームの連続性と照合値も再計算する。
- 終了時刻が近づいたら新規グループの取得を止め、受信済みの処理を区切り、OCR 待ち部分や除外理由を残す。処理中の抽出器が止まってから、最後に書き込まれた分も台帳に取り込む。一意のファイル数、取得履歴数、本文の文字数を分ける。取得前の本文は台帳から復元できない。
- 作業用原本は検証後に今回作った複製のみを片付ける。作業再開のため一時的に保留した OCR 用ページ画像があれば所在と用途を明記する。配布用台帳にバイナリを入れない。

## ローカル検索の更新

```sh
python scripts/body_index.py --db WORK.sqlite3
python scripts/body_index.py --db WORK.sqlite3 --verify-only
```

索引の対象は現行の body。source、details、過去版は保存を継続し、必要な場合は取得記録番号で別途読む。本文ブロック境界も照合し、NFKC 正規化と英字の大小をそろえ、候補の本文に実際に語があることを再確認する。索引更新が途中で止まっても同じ作業用 SQLite で再実行できる。異なる台帳から索引を流用しない。

EPS、PS、DVI は technical.py で命令を実行せず、文字列や見出しの候補を静的に抜き出す。和文フォント、画像、図形を完全に復元できるとは限らない。
