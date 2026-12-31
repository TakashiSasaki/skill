# 共有スキル・正本アセット（shared）

このブランチは、複数エージェント（Antigravity / Hermes / Codex など）で共通利用するスキルと、スキーマ・語彙・分類ルールなどの**単一正本（Single Source of Truth）**アセットを管理する独立ルートコミットのブランチです。

- エージェント別ブランチにスキーマ・語彙・分類ルールのコピーを複製して個別編集しないでください。
- 変更・バージョニングはこの `shared` ブランチのみで行い、各エージェントは同一の版（コミット / タグ / ハッシュ）を参照します。
- 実データ（SQLite 台帳本体・判定票・Drive ID・ファイル名・文書本文・認証情報・ホスト固有パス）はこのブランチに含めません。

## 収録内容

| ディレクトリ | 役割 |
|---|---|
| [maintain-drive-catalog](maintain-drive-catalog/) | Google Drive 台帳（Schema v4）の正本スキーマ、`assets/vocabulary.json`、`assets/VERSIONS.json`、CLI スクリプト（`evidence_v14.py` を含む）、合成データ単体テスト |
| [google-drive-catalog-ops](google-drive-catalog-ops/SKILL.md) | 複数エージェントでの単一正本運用規約、3段抽出ウォーターフォール（Quality Gate v2）、非破壊ローカル OCR、低 LLM コスト運用手順 |

## バージョニング

- 各バージョンの正本マニフェストは `maintain-drive-catalog/assets/VERSIONS.json` で管理します。
- 語彙（`assets/vocabulary.json`）は **追記原則（append-only）** とし、既存の `kind` / `role` / `axis` / `option` ID の削除や再利用は行いません（`PATCH`: 説明・別名、`MINOR`: 後方互換の追加、`MAJOR`: 廃止・移行）。
- 整合性ハッシュ一覧は [SHA256SUMS](SHA256SUMS) を参照してください。
