# 分類・精度検査・引き継ぎ

## 判定の順序

1. 名称・フォルダ・形式による予測を固定する。新規ファイルでは初回取り込み時の予測が frozen 表に残る。旧台帳の初期分類には過去の内容調査が含まれている。メタデータだけの成績を評価する場合は、事前予測の記録があるものを取り出すか、本文を読まず別に予測を作る。
2. 本文と構造を先に保存する。次に分類器が見る文字数を制限し、その範囲と規則の版を記録する。現在は先頭最大 18,000 文字から資料ごとに見出し、ページ、列、発言者などを使う。保存した文字数と分類に使った文字数は別の値である。
3. 取扱注意の内容を公開しない。受領、支払い、契約成立、本人の著作、家族関係、疾病、紙の廃棄など、書類から確かめられない事実を自動で補わない。エラーや低品質な OCR、矛盾は保留する。分類器の規則を変えたら evidence.VERSION を更新し、同じ版の同じ本文を再判定した履歴を混同しない。
4. 本人の revision があるものは、再分類しても表示中の編集を更新しない。過去の候補と異なる種類は要照合にする。数値配列と実験結果のように軸の違う観察は併記する。本文を取得できたこと自体を分類の正しさの証明にしない。
5. 台帳アプリの表示は current と active_kinds、active_roles、active_tags を参照する。従来の file_kinds、file_roles、tags を書き換えない。new_baselines は未編集時の補足候補、classification_log は元の候補と提案の履歴、classification_latest は現在の判定、revisions は手動変更履歴。

## 語彙

`assets/vocabulary.json` に分類軸、選択肢、資料の役割・種類と意味、判断境界、既定の役割、同義語がある。稼働中の台帳で追加・調整した語彙があれば、その台帳を優先する。名称や種類を追加するときは既存コードを別の意味に転用しない。

| 観点 | 使い分け |
|---|---|
| 資料の種類 | 何が入っているか。領収書、見積書、論文、章別原稿、発表スライド、技術資料等。ページ・シート別に複数可 |
| 役割 | 後で何として使えるか。証明、請求、案内、分析、教育、保管など。既定の対応は仮説として扱う |
| 主題、活動領域 | どの案件・分野か。ファイルの形式や保存場所だけで決めない |
| 記録方法、見え方 | スキャン、カメラ、画面保存、書き出し等と、紙面、文書、表、ログ等を区別する |
| 入手元、自己との関係、保存理由 | 由来や意図が明示されたときに記録する。保管の動機は推測しない |
| 作成段階、対象時期 | 草稿の明示、対象年月、発行日等。Drive 更新日は別管理 |
| 確認範囲、判定状況 | 名前、見出し、本文、セル、書庫目次、画像等。機械判定と人の確認を分ける |
| 行動、進捗、期限、紙原本、利用範囲、保管 | 明示的な事実と本人の決定を優先し、別途管理する |

例えば領収書の写真は種類を領収書、役割を証明の候補、見え方を紙面、記録方法を写真とできる。OCR が読めなければ画像の扱いだけ残す。研究論文の書きかけと外部の論文PDFは形式・作成者・作成段階を別々に確認する。会話を元にした資料では、発言順の記録、要約、複数資料を組み合わせた調査メモ、独自の解釈を含む考察を区別する。

## 無作為抽出と再評価

- 台帳の総ファイル数と調査の対象母集団を明示する。Google Drive 全体、マイドライブの一覧、本文を抽出できたファイル、追加候補だけでは分母が異なる。抽出単位はファイル ID。読み直した回数、ブロック、ページは別の単位。
- `sample` の標準母集団は現在一覧内かつ現行版に本文があるファイル。--format pdf や --decision 種別を補足 で限定できる。同じ seed と同じ対象なら、UTF-8 の seed、改行、Drive ID を順に SHA-256 で計算した値の昇順で先頭から非復元抽出する。seed を省略した場合は乱数生成し review_samples に記録する。先頭や特定フォルダを選んだ目的標本とは別に扱う。
- ファイル全体の代表性を確認するには、抽出成功に依存しない名簿も用意する。Drive ID のみでソートした母集団のスナップショットを保管する。形式や時期による層化を行う場合は各層の N と n と抽出方法を保存し、全体比率に戻す場合は層ごとの重みを使う。
- 本文を見せる前にメタデータ判定を固定し、本文側の独立判定は初期予測を伏せて行う。判定後、review_samples の after_json・judgement・notes を追記する。すでに埋まっている評価は上書きしない。比較結果は一致、追加、矛盾、保留、取得不可に分け、根拠の位置を添える。自動の一致率と正解率は異なる。目視確認の有無と対象数を報告する。
- ランダム確認に加えて、低 OCR、金銭・申請、複数資料、食い違い、共有文書、途中取得を意図的に点検する。目的抽出分は無作為標本の精度集計に混ぜない。未確認資料に機械的な高確度を付けない。

## 確認用 SQL

次のクエリは読み取り用。ファイル名や本文を外に出さず件数から確認する。

```sql
SELECT count(*) AS files, count(DISTINCT drive_file_id) AS ids, sum(shared=1) AS shared FROM files;
SELECT visibility, acquisition, count(*) AS files, sum(has_text) AS readable
FROM collection_overview GROUP BY 1,2;
SELECT extractor, extraction_state, count(*) AS files,
       sum(chars) AS body_chars, sum(source_chars) AS source_chars, sum(meta_chars) AS details_chars
FROM content_history WHERE is_current=1 GROUP BY 1,2;
SELECT action, count(*) AS files FROM classification_latest GROUP BY action;
SELECT status, count(*), sum(revision>0) AS manually_touched FROM current GROUP BY status;
SELECT COUNT(*) FROM content_checks WHERE status='held';
PRAGMA foreign_key_check;
PRAGMA quick_check;
```

`document_text` は中小文書に限って file_key を絞って使う。巨大な表には `body_parts` から stream ごとに part_no 順で読み出す。SQL の length は NUL を含む本文で期待と違う場合がある。Python の `verify --deep` で全文の文字数・SHA-256、ブロックの連続性、明細、イベントを検査する。全件をメモリに読み込まない。

## 作業記録の最小セット

- 対象、実行 ID、記録時刻と前回基準、ルートに対応する識別、全件か差分か、母集団の件数、取得中の変更・閲覧不能・未完了一覧。
- 新規、更新、再利用、未取得、照合保留、種別補足、元候補との合致、要照合、本人編集保護の各件数。
- 本文ありのファイル実数、取得回数、抽出元・構造別の範囲、OCR の認識漏れ、数式と表示値の区別、検査方法と結果。
- 再開する形式と失敗理由、保留中の入力の場所、検証済みコピーと実行手順。個人の本文やIDは共有用の実行記録に転記しない。ファイル配置の変更は行わない。

## 候補を伏せて点検する

母集団と抽選時の版を固定し、点検担当には先に自動判定やファイル名を見せない。以前の予測を見てから再解釈した結果と区別する。抽選には 1 件ごとの内部番号・取得記録番号と順序を使う。乱数の種、抽選対象全件、抽選順位、判定時の候補は SQLite の audit_protocol、audit_population、review_samples に残る。作業中に文書が更新されても、点検に使う記録番号は変更しない。

```sh
python scripts/catalog.py --db WORK.sqlite3 sample --run RUN02 --batch test1 --decision 種別を補足 --size 100
python scripts/catalog.py --db WORK.sqlite3 blind --run RUN02 --batch test1 --out blind.jsonl
```

点検担当は blind.jsonl の i、k、r をそれぞれ抽選順、内部番号、取得記録番号として扱う。本文は stream --record に r を指定するか、body_store.read_parts でローカルに読み、取得できた範囲と構造から独立に判断する。種別は assets/vocabulary.json から選ぶ。「要約の依頼」と「完成した要約」、「対話の収録」「要約」「検証」「独自の考察」を区別する。複数の用途は併記できる。空の kinds は保留を意味する。note は短い根拠のみを記入し、原文、個人名、連絡先を転記しない。

```jsonl
{"i":1,"k":7,"r":42,"kinds":["clip01"],"note":"動画の再生位置と各区間の要点がある"}
```

```sh
python scripts/catalog.py --db WORK.sqlite3 review --run RUN02 --batch test1 --input judgement.jsonl
python scripts/catalog.py --db WORK.sqlite3 review --run RUN02 --batch test1 --input judgement.jsonl --apply
python scripts/catalog.py --db WORK.sqlite3 verify --deep
```

判定取込では点検記録だけが追加される。本人の編集や確定済みの判断は変更しない。途中で区切った場合は blind に別の出力ファイル名を指定すれば未点検分を取り出せる。同じ結果の二重取込や既存判断の差し替えを防ぐ。検証は抽選時の全件とハッシュ順、取得記録との対応まで再計算する。完全一致、一部一致、別候補、保留に分け、AI 同士の一致率を人間が採点した正解率として扱わない。

曖昧な種別は要照合へ回す。特に要約と解説・検証の併存、金額欄だけで領収書と推測したもの、意味の不明な数値表では候補を残し本人の判断を待つ。新しい規則を同じ標本で調整した場合、調整後の精度を示すときは別標本を引く。
