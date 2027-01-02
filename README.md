# Antigravity CLI (agy) で使うスキル集　ロボティクス概要

[コレクション総目次](https://github.com/TakashiSasaki/skill/tree/catalog)　／　2027-01-02 15:46 UTC　／　2件

プラグイン `robotics-overview` のバージョン `0.2.0` で導入されていたスキルです。配布元に公開再配布向けの明示ライセンス文書が同梱されていないため、本人用に暗号化しました。

対象はスキルの手順書、同梱資料、スクリプトです。アプリ本体、接続設定、ホストの認証情報は含みません。動作には対応する実行環境や接続先が必要な場合があります。

復号後も各配布元の利用条件を守ってください。

| 名前 | 何に使うか | 収録形式 |
|---|---|---|
| [robotics-overview](#owner) | AntigravityロボティクスおよびCADプラグイン群の概要と用途別ルーティングを案内する | 本人用・暗号化 |
| [share-example](#owner) | 実機・シミュレーションのロボティクスデモを整形・サニタイズしGitHub Discussions共有用にまとめる | 本人用・暗号化 |

[機械処理用の一覧](manifest.json)　／　[ファイルの検証用ハッシュ](SHA256SUMS)

<a id="owner"></a>

## 本人用ファイルを取り出す

Bash、age、tar、sha256sum を使います。

~~~sh
set -o pipefail
umask 077
sha256sum -c SHA256SUMS && mkdir ../restored-agy-robotics-overview && age -d -i "$AGE_IDENTITY" skills.tar.gz.age | tar -xzf - -C ../restored-agy-robotics-overview
~~~

秘密鍵のファイル名を環境変数 `AGE_IDENTITY` に指定し、ブランチのルートで実行します。チェックが失敗した場合は展開を中止してください。新しい作業場所に展開し、上書きやエージェントへの自動登録は行いません。復号したファイルを公開リポジトリにコミットしないでください。
