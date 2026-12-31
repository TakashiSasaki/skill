# Codex で使うスキル集　クラウド環境

[コレクション総目次](https://github.com/TakashiSasaki/skill/tree/catalog)　／　2026-12-31 00:35 UTC　／　3件

プラグイン `cloud-environment` のバージョン `0.2.25` で登録されていたスキルです。配布元のライセンス欄は「プラグイン単位の明記なし」です。

対象はスキルの手順書、同梱資料、スクリプトです。アプリ本体、接続設定、ホストの認証情報は含みません。動作には対応する実行環境や接続先が必要な場合があります。

配布情報の公開範囲に `INTERNAL_ONLY` の指定があります。スキル本体は、所有者が手元で確認できるように暗号化しました。復号後も各配布元の利用条件を守ってください。

| 名前 | 何に使うか | 収録形式 |
|---|---|---|
| [cloud-desktop](#owner) | 共有のブラウザやデスクトップを操作して画面や動作を確認する | 本人用・暗号化 |
| [cloud-environment-runtime](#owner) | Codex Cloudの実行環境の設定や問題を調べる | 本人用・暗号化 |
| [iphone-ipad-apps-and-games](#owner) | SwiftUIでiPhone・iPad向けアプリやゲームを作って試す | 本人用・暗号化 |

[機械処理用の一覧](manifest.json)　／　[ファイルの検証用ハッシュ](SHA256SUMS)

<a id="owner"></a>

## 本人用ファイルを取り出す

Bash、age、tar、sha256sum を使います。

~~~sh
set -o pipefail
umask 077
sha256sum -c SHA256SUMS && mkdir ../restored-cloud-environment && age -d -i "$AGE_IDENTITY" skills.tar.gz.age | tar -xzf - -C ../restored-cloud-environment
~~~

秘密鍵のファイル名を環境変数 `AGE_IDENTITY` に指定し、ブランチのルートで実行します。チェックが失敗した場合は展開を中止してください。新しい作業場所に展開し、上書きやエージェントへの自動登録は行いません。復号したファイルを公開リポジトリにコミットしないでください。
