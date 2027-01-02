# 共有スキル・正本アセット（shared）

このブランチは、複数エージェント（Antigravity / Hermes / Codex など）で共通利用するスキルと、スキーマ・語彙・分類ルールなどの**単一正本（Single Source of Truth）**アセットを管理する独立ルートコミットのブランチです。

- エージェント別ブランチにスキーマ・語彙・分類ルールのコピーを複製して個別編集しないでください。
- 変更・バージョニングはこの `shared` ブランチのみで行い、各エージェントは同一の版（コミット / タグ / ハッシュ）を参照します。
- 実データ（SQLite 台帳本体・判定票・Drive ID・ファイル名・文書本文・認証情報・ホスト固有パス）はこのブランチに含めません。

## 収録内容

| ディレクトリ / リファレンス | 役割 |
|---|---|
| [maintain-drive-catalog](maintain-drive-catalog/) | Google Drive 台帳（Schema v4）の正本スキーマ、`assets/vocabulary.json`（`1.1.0`）、`assets/VERSIONS.json`、CLI スクリプト（`sync_vocabulary.py`・`unit_tagging.py`・`evidence_v15.py`・`cjk_jp_norm.py` を含む）、合成データ単体テスト |
| [maintain-drive-catalog/references/schema.md](maintain-drive-catalog/references/schema.md) | Schema v4（全 46 ユーザーテーブル・11 ビュー・37 インデックス）および設計の合理性（Design Rationale）リファレンス |
| [google-drive-catalog-ops](google-drive-catalog-ops/SKILL.md) | 複数エージェントでの単一正本運用規約、3段抽出ウォーターフォール（Quality Gate v2）、非破壊ローカル OCR、低 LLM コスト運用手順 |

## 主要スクリプト一覧

| スクリプト | 役割 |
|---|---|
| [maintain-drive-catalog/scripts/catalog.py](maintain-drive-catalog/scripts/catalog.py) | 台帳の作成・コピー・v3→v4 移行・一覧/本文取り込み・分類・ブラインド監査・整合性検証・実行確定 CLI |
| [maintain-drive-catalog/scripts/body_index.py](maintain-drive-catalog/scripts/body_index.py) | SQLite 拡張非依存の Unicode N-gram 圧縮全文検索インデックス（v2）増分構築・検証 |
| [maintain-drive-catalog/scripts/inventory.py](maintain-drive-catalog/scripts/inventory.py) | Drive メタデータ正規化・フォルダ木検証・チェックサム/説明文/バージョン差分反映・秘匿ガード |
| [maintain-drive-catalog/scripts/evidence.py](maintain-drive-catalog/scripts/evidence.py) | 決定論的二次分類ルールエンジン（`evidence-1.3`） |
| [maintain-drive-catalog/scripts/evidence_v14.py](maintain-drive-catalog/scripts/evidence_v14.py) | 拡張見出し窓・日英証憑・複合ファセット共起対応の分類ルールエンジン（`evidence-1.4`） |
| [maintain-drive-catalog/scripts/evidence_v15.py](maintain-drive-catalog/scripts/evidence_v15.py) | 語彙 `1.1.0` 対応の現行決定論分類ルールエンジン（`evidence-1.5`） |
| [maintain-drive-catalog/scripts/sync_vocabulary.py](maintain-drive-catalog/scripts/sync_vocabulary.py) | `assets/vocabulary.json` の冪等・追記同期および `VERSIONS.json` ハッシュ検証 CLI |
| [maintain-drive-catalog/scripts/unit_tagging.py](maintain-drive-catalog/scripts/unit_tagging.py) | `subtree_triage` 由来の決定論 `unit` 付与（`active_tags(axis='unit') == 0` 契約遵守） |
| [maintain-drive-catalog/scripts/cjk_jp_norm.py](maintain-drive-catalog/scripts/cjk_jp_norm.py) | JIS X 0208 ガード付き CJK→日本語新字体正規化（OCR 検索・分類補助） |
| [maintain-drive-catalog/scripts/subtree_triage.py](maintain-drive-catalog/scripts/subtree_triage.py) | 0 LLM・読み取り専用のサブツリー構造トリアージおよび適応メディアプローブ計画生成（`0.2.0`） |
| [maintain-drive-catalog/scripts/picture.py](maintain-drive-catalog/scripts/picture.py) | 画像ローカル OCR・EXIF 抽出（ビットマップ非出力・ピクセル上限ガード付き） |
| [maintain-drive-catalog/scripts/text_formats.py](maintain-drive-catalog/scripts/text_formats.py) | プレーンテキスト・HTML・CSV・メール・ZIP 等の文字コード自動判定・無損失抽出 |
| [google-drive-catalog-ops/scripts/backfill_drive_metadata.py](google-drive-catalog-ops/scripts/backfill_drive_metadata.py) | GET 専用 Drive API v3 メタデータバックフィル（`inventory_hashes` / `inventory_versions` / `inventory_descriptions`、ドライラン既定） |
| [google-drive-catalog-ops/scripts/periodic_update_drive_catalog.py](google-drive-catalog-ops/scripts/periodic_update_drive_catalog.py) | GET 専用・定期更新 CLI（`full` / カーソル式 `incremental` 棚卸し・差分抽出・分類・索引・`finish --deep`・バックアップ世代整理） |

## バージョニング

- 各バージョンの正本マニフェストは `maintain-drive-catalog/assets/VERSIONS.json` で管理します。
- 語彙（`assets/vocabulary.json`）は **追記原則（append-only）** とし、既存の `kind` / `role` / `axis` / `option` ID の削除や再利用は行いません（`PATCH`: 説明・別名、`MINOR`: 後方互換の追加、`MAJOR`: 廃止・移行）。
- 整合性ハッシュ一覧は [SHA256SUMS](SHA256SUMS) を参照してください。
