# Codex で使うスキル集　Firecrawl

[コレクション総目次](https://github.com/TakashiSasaki/skill/tree/catalog)　／　2026-12-31 00:35 UTC　／　20件

プラグイン `app-6a314a73f8ac819195b0d55e36b9c609` のバージョン `2.24.0` で登録されていたスキルです。配布元のライセンス欄は「プラグイン単位の明記なし」です。

対象はスキルの手順書、同梱資料、スクリプトです。アプリ本体、接続設定、ホストの認証情報は含みません。動作には対応する実行環境や接続先が必要な場合があります。

公開用の配布許諾を確認できなかったものは、所有者が手元で確認できるように暗号化しました。復号後も各配布元の利用条件を守ってください。

個別に ISC の許諾文がある `firecrawl-deep-research` は表示可能です。残る19件はまとめて保管しています。

| 名前 | 何に使うか | 収録形式 |
|---|---|---|
| [brand-identity](#owner) | 企業や団体のロゴ、配色、書体、主要メッセージを調べる | 本人用・暗号化 |
| [business-contact-research](#owner) | 公表されている業務用の連絡先と公式の問い合わせ窓口を探す | 本人用・暗号化 |
| [coupon-codes](#owner) | 商品や店舗で使えるクーポンと適用条件を調べる | 本人用・暗号化 |
| [design](#owner) | ウェブサイトのデザイン上の規則を読み取り、DESIGN.mdにまとめる | 本人用・暗号化 |
| [enrich-lead](#owner) | 見込み顧客の一覧に出典付きの情報を補う | 本人用・暗号化 |
| [fantasy-sports](#owner) | ファンタジースポーツでの選手起用やトレードの判断材料を集める | 本人用・暗号化 |
| [find-leads](#owner) | 業種や役職、地域などの条件から見込み顧客を探す | 本人用・暗号化 |
| [firecrawl](#owner) | ウェブを検索し、指定したページや資料の情報を抽出する | 本人用・暗号化 |
| [firecrawl-deep-research](skills/firecrawl-deep-research) | 複数のウェブ情報源を突き合わせて調べる | ファイル |
| [flights-and-hotels](#owner) | 指定日程の航空運賃やホテル料金、空き状況を調べる | 本人用・暗号化 |
| [get-started](#owner) | Firecrawlの使い始めに適したツールや使い方を案内する | 本人用・暗号化 |
| [job-postings](#owner) | 企業の採用ページや求人サイトで募集中の仕事を探す | 本人用・暗号化 |
| [local-businesses](#owner) | 指定地域の店舗、飲食店、施設などを探す | 本人用・暗号化 |
| [markets-and-filings](#owner) | 株価、配当、決算や米国SEC提出資料を調べる | 本人用・暗号化 |
| [news-coverage](#owner) | 指定した出来事について各社がどう報道したか調べる | 本人用・暗号化 |
| [prices-and-plans](#owner) | 商品価格やサブスクリプションの料金プランを比較する | 本人用・暗号化 |
| [property-listings](#owner) | 賃貸・売買物件や成約価格を探す | 本人用・暗号化 |
| [read-docs](#owner) | ライブラリやAPIのバージョンに合う公式文書を調べる | 本人用・暗号化 |
| [seo-audit](#owner) | ページの見出し、メタデータや検索エンジン向けの設定を点検する | 本人用・暗号化 |
| [video-transcripts](#owner) | 動画やポッドキャストの公開された書き起こしを探して読む | 本人用・暗号化 |

[機械処理用の一覧](manifest.json)　／　[ファイルの検証用ハッシュ](SHA256SUMS)

<a id="owner"></a>

## 本人用ファイルを取り出す

Bash、age、tar、sha256sum を使います。

~~~sh
set -o pipefail
umask 077
sha256sum -c SHA256SUMS && mkdir ../restored-firecrawl && age -d -i "$AGE_IDENTITY" skills.tar.gz.age | tar -xzf - -C ../restored-firecrawl
~~~

秘密鍵のファイル名を環境変数 `AGE_IDENTITY` に指定し、ブランチのルートで実行します。チェックが失敗した場合は展開を中止してください。新しい作業場所に展開し、上書きやエージェントへの自動登録は行いません。復号したファイルを公開リポジトリにコミットしないでください。
