# Antigravity CLI (agy) で使うスキル集　ロボティクス計画・制御

[コレクション総目次](https://github.com/TakashiSasaki/skill/tree/catalog)　／　2027-01-02 15:46 UTC　／　13件

プラグイン `robotics-planning-and-control` のバージョン `0.2.0` で導入されていたスキルです。配布元に公開再配布向けの明示ライセンス文書が同梱されていないため、本人用に暗号化しました。

対象はスキルの手順書、同梱資料、スクリプトです。アプリ本体、接続設定、ホストの認証情報は含みません。動作には対応する実行環境や接続先が必要な場合があります。

復号後も各配布元の利用条件を守ってください。

| 名前 | 何に使うか | 収録形式 |
|---|---|---|
| [charuco-calibration](#owner) | 印刷したChArUcoボードからロボット作業セルのカメラ内外パラメータ・遅延・関節オフセットを較正する | 本人用・暗号化 |
| [fr3-duo-control](#owner) | Franka Research 3 (FR3 Duo) 双腕ロボットの立ち上げ・較正・ホーム復帰・制御を行う | 本人用・暗号化 |
| [i2rt-yam-bringup](#owner) | I2RT YAMロボットアームのSDK導入・CANバス立ち上げ・疎通動作テストを行う | 本人用・暗号化 |
| [i2rt-yam-ik](#owner) | MinkとDAQPを用いてI2RT YAM 6自由度アームの逆運動学を解く | 本人用・暗号化 |
| [iteration](#owner) | 実機・MuJoCoロボット操作タスクを段階分割し、動画検証付きで反復デバッグする | 本人用・暗号化 |
| [motion-planning](#owner) | 障害物や容器付近での衝突回避6自由度軌道計画とクリアランス診断を行う | 本人用・暗号化 |
| [pick-and-place](#owner) | シミュレーションおよび実機ロボットでの把持・移動・回転・配置タスクを実装・調整する | 本人用・暗号化 |
| [rgb-object-localization](#owner) | RGBカメラのみから操作対象物体の3次元位置と主軸姿勢を推定する | 本人用・暗号化 |
| [robot-repl](#owner) | ライブカメラ確認と安全な退避終了を備えた常駐Python REPLでロボットを対話制御する | 本人用・暗号化 |
| [so101-bringup](#owner) | 物理SO-101 6自由度ロボットアームの環境確認・関節較正・カメラ検出・動作テストを行う | 本人用・暗号化 |
| [visual-servoing](#owner) | ハンドアイカメラを用いたIBVSビジュアルサーボで把持位置姿勢を高精度に合わせる | 本人用・暗号化 |
| [workspace-calibration](#owner) | 作業面の高さ探索・ハンドアイ検証・固定カメラPnPなどのロボット作業空間較正を管理する | 本人用・暗号化 |
| [xlerobot-bringup](#owner) | 双腕XLeRobot（SO-101×2・頭部・移動台車）の検出・較正・安全テストを行う | 本人用・暗号化 |

[機械処理用の一覧](manifest.json)　／　[ファイルの検証用ハッシュ](SHA256SUMS)

<a id="owner"></a>

## 本人用ファイルを取り出す

Bash、age、tar、sha256sum を使います。

~~~sh
set -o pipefail
umask 077
sha256sum -c SHA256SUMS && mkdir ../restored-agy-robotics-planning-and-control && age -d -i "$AGE_IDENTITY" skills.tar.gz.age | tar -xzf - -C ../restored-agy-robotics-planning-and-control
~~~

秘密鍵のファイル名を環境変数 `AGE_IDENTITY` に指定し、ブランチのルートで実行します。チェックが失敗した場合は展開を中止してください。新しい作業場所に展開し、上書きやエージェントへの自動登録は行いません。復号したファイルを公開リポジトリにコミットしないでください。
