# Antigravity CLI (agy) で使うスキル集　CAD・シミュレーション

[コレクション総目次](https://github.com/TakashiSasaki/skill/tree/catalog)　／　2027-01-02 15:46 UTC　／　8件

プラグイン `cad` のバージョン `0.6.19` で導入されていたスキルです。配布元に公開再配布向けの明示ライセンス文書が同梱されていないため、本人用に暗号化しました。

対象はスキルの手順書、同梱資料、スクリプトです。アプリ本体、接続設定、ホストの認証情報は含みません。動作には対応する実行環境や接続先が必要な場合があります。

復号後も各配布元の利用条件を守ってください。

| 名前 | 何に使うか | 収録形式 |
|---|---|---|
| [cad-ecad](#owner) | 商用デスクトップPCBレイアウト、回路図、ECAD-MCAD協調設計、DRC/DFM・製造出力を扱う | 本人用・暗号化 |
| [cad-mcad](#owner) | 商用デスクトップ・クラウド3D CADでパラメトリック部品・アセンブリ・図面・CAM/FEAを扱う | 本人用・暗号化 |
| [cad-simulation](#owner) | 企業向けCAE（FEA・CFD・熱・電磁界・Sパラメータ・データセンターBIM）解析を行う | 本人用・暗号化 |
| [gemcad-cots](#owner) | 市販部品の3Dモデル、KiCadフットプリント、規格ねじやデータシートを調達・検索する | 本人用・暗号化 |
| [gemcad-integrations](#owner) | 外部CAD・PLM・BOM・部品商社APIコネクタの設定とローカルキーチェーン管理を行う | 本人用・暗号化 |
| [gemcad-opensource](#owner) | Build123d・FreeCAD・KiCad・CalculiX・Ngspice・MuJoCo・Blender等のオープンソースCAD/解析を行う | 本人用・暗号化 |
| [gemcad-plm](#owner) | 企業PLMから読み取り専用で部品検索・BOM・使用先・ECO・STEP/PDF取得を行う | 本人用・暗号化 |
| [gemcad-spice-power](#owner) | Ngspiceシミュレーション、電源段サイジング、回路図SPICE変換、KiCad電気レビューを行う | 本人用・暗号化 |

[機械処理用の一覧](manifest.json)　／　[ファイルの検証用ハッシュ](SHA256SUMS)

<a id="owner"></a>

## 本人用ファイルを取り出す

Bash、age、tar、sha256sum を使います。

~~~sh
set -o pipefail
umask 077
sha256sum -c SHA256SUMS && mkdir ../restored-agy-cad && age -d -i "$AGE_IDENTITY" skills.tar.gz.age | tar -xzf - -C ../restored-agy-cad
~~~

秘密鍵のファイル名を環境変数 `AGE_IDENTITY` に指定し、ブランチのルートで実行します。チェックが失敗した場合は展開を中止してください。新しい作業場所に展開し、上書きやエージェントへの自動登録は行いません。復号したファイルを公開リポジトリにコミットしないでください。
