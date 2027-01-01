# Google Drive 台帳 SQLite スキーマ・設計根拠リファレンス

> **適用バージョンと位置づけ**: 本ドキュメントは `maintain-drive-catalog/assets/VERSIONS.json` に定義された **Schema v4**（`schema_version: 4`）および **3つの追記拡張テーブル**（`inventory_hashes`, `inventory_descriptions`, `derived_keywords`）、さらに **全文検索インデックス v2**（`text_index_schema_version: 2`）・統制語彙 `vocabulary_version: 1.1.0`（`kinds`: 168、`rollup_map`、`axis_tiers`）・現行分類ルール `active_rule_set: evidence-1.5` 時点の**構造仕様**を記述します。今後のバージョンアップでテーブル・ビュー・インデックス構成が変更・追加される可能性があります。
>
> **非公開原則**: 本リファレンスは純粋に構造仕様と設計根拠のみを扱い、実運用データベースのレコード件数・Drive ID・ファイル名・パス・本文・アカウント固有情報は一切含みません。

---

## 1. 全体サマリー

正規 DDL（`scripts/empty.sql`, `scripts/body.sql`, `scripts/refresh.sql`, `scripts/body_index.py`）が定義するオブジェクト構成は次のとおりです。

| 種別 | 件数 | 定義元の内訳 |
|---|---:|---|
| ユーザーテーブル | **46** | `empty.sql` 20（v3 コア） + v4 拡張 3（`empty.sql` / `body.sql` / `inventory.py` で `IF NOT EXISTS` 定義） + `body.sql` 13 + `refresh.sql` 6 + `body_index.py` 4 |
| ビュー | **11** | `empty.sql` 5 + `body.sql` 4 + `refresh.sql` 2 |
| 明示的インデックス | **37** | `empty.sql` 27（うち v4 拡張 6） + `body.sql` 6 + `refresh.sql` 4 |

> **補足（`sqlite_stat1`）**: SQLite に対して `ANALYZE` を実行したデータベースでは、SQLite 内部統計テーブル `sqlite_stat1` が自動生成されるため、`sqlite_master WHERE type='table'` の行数は **47** になる場合があります。本リファレンスでは正規 DDL に属する **46 ユーザーテーブル**をすべて網羅します。

---

## 2. アーキテクチャ全体図

```mermaid
flowchart TD
    subgraph D1["1. 統制語彙・設定 (Vocabulary & Settings)"]
        axes["axes / options"]
        roles["roles / kinds / aliases"]
        settings["settings"]
    end

    subgraph D2["2. Drive インベントリ・構造 (Inventory)"]
        folders["folders (自己参照木)"]
        files["files (中核エンティティ)"]
        shortcuts["shortcuts (非追従)"]
        inv_meta["inventory_status / inventory_versions"]
        inv_ext["[v4拡張] inventory_hashes / inventory_descriptions"]
        round3["round3"]
    end

    subgraph D5["5. 実行履歴・観測証跡 (Runs & Events)"]
        runs["ingestion_runs"]
        events["drive_events / run_manifests"]
    end

    subgraph D6["6. 本文抽出・重複排除 (Content & Blocks)"]
        queue["content_queue"]
        records["content_records (不変履歴)"]
        sources["content_sources (現行ポインタ)"]
        parts["content_parts (stream分割)"]
        blocks["body_blocks (SHA-256重複排除)"]
        loc_chk["content_locations / content_checks"]
    end

    subgraph D3["3. 初期分類・関係・タスク (Baseline)"]
        legacy["file_kinds / file_roles / tags / relations / tasks"]
        prior["prior_observations"]
    end

    subgraph D7["7. ルール分類・派生語・監査 (Classify & Audit)"]
        cls_log["classification_log"]
        cls_latest["classification_latest"]
        kw["[v4拡張] derived_keywords"]
        audit["audit_protocol / audit_population / review_samples"]
    end

    subgraph D4["4. 現行状態・手動編集保護 (Current & Revisions)"]
        new_base["new_baselines"]
        current["current (revision & data保護)"]
        revisions["revisions (編集履歴)"]
        active["active_kinds / active_roles / active_tags"]
    end

    subgraph D8["8. ポータブル全文検索 (Text Index v2)"]
        tidx["text_units / text_grams / text_indexed / text_index_info"]
    end

    folders --> files
    folders --> shortcuts
    files --> inv_meta
    files --> inv_ext
    files --> round3
    runs --> events
    runs --> records
    runs --> queue
    files --> queue
    files --> records
    records --> sources
    records --> parts
    parts --> blocks
    records --> loc_chk
    files --> legacy
    files --> prior
    axes --> legacy
    roles --> legacy
    records --> cls_log
    cls_log --> cls_latest
    cls_log --> new_base
    files --> kw
    records --> kw
    runs --> audit
    records --> audit
    new_base --> current
    legacy --> current
    current --> revisions
    current --> active
    sources --> tidx
    parts --> tidx
    blocks --> tidx
```

---

## 3. 全 46 ユーザーテーブル詳細（8 ドメイン分類）

### ドメイン 1: 統制語彙・設定（6 テーブル）

`assets/vocabulary.json` から初期化される追記専用（append-only）の分類語彙マスターおよびカタログ全体設定。

| テーブル名 | 定義元 | 主キー・外部キー・制約 | 主要カラム | 役割・更新ライフサイクル |
|---|---|---|---|---|
| `axes` | `empty.sql` | PK: `axis`; `UNIQUE(name)` | `axis`, `section`, `name`, `cardinality`, `advice` | 分類軸（`purpose`, `basis`, `sensitive` 等）の定義。初期化時に投入、語彙更新は追記のみ。 |
| `options` | `empty.sql` | PK: `(axis, opt)`; FK: `axis -> axes`; `UNIQUE(axis, label)` | `axis`, `opt`, `label` | 各分類軸の選択値マスター。`tags`, `active_tags`, `relations`, `tasks` から複合 FK 参照される。 |
| `roles` | `empty.sql` | PK: `role`; `UNIQUE(name)` | `role`, `name`, `meaning`, `boundary` | 資料の役割（`R01` 等）マスター。意味と判断境界を保持。 |
| `kinds` | `empty.sql` | PK: `kind`; `UNIQUE(name)`; FK: `default_role -> roles` | `kind`, `family`, `prior_group`, `name`, `meaning`, `boundary`, `default_role` | 資料種別マスター（`transaction02`, `report08` 等）。既定ロールを紐付ける。`refresh.sql` で `report08` を冪等追加。 |
| `aliases` | `empty.sql` | PK: `(kind, term)`; FK: `kind -> kinds` | `kind`, `term` | `kinds` の別名・検索語辞書。`local_fields.load_tokens` で検索用正規化テキストに展開。 |
| `settings` | `empty.sql` | PK: `name` | `name`, `value` | カタログ設定（`schema`='4', `snapshot`, `total`, `scope`, `source`, `inventory_utc` 等）。`body.sql` や `inventory.py` で更新。 |

---

### ドメイン 2: Drive インベントリ・構造・メタデータ（8 テーブル）

Google Drive マイドライブ配下のフォルダ木、ファイル本体、ショートカット、およびメタデータ由来属性を管理する。

| テーブル名 | 定義元 | 主キー・外部キー・制約 | 主要カラム | 役割・更新ライフサイクル |
|---|---|---|---|---|
| `folders` | `empty.sql` | PK: `folder_id`; 自己 FK: `parent_id -> folders(folder_id)`; `CHECK(shared IN (0,1))` | `folder_id`, `parent_id`, `title`, `path`, `shared`, `depth`, `modified_utc`, `created_utc`, `pages`, `indexed_children` | フォルダ階層木。ルートは `parent_id IS NULL`。`inventory` 実行時に BFS で循環検証・`path`/`depth` 再計算し Upsert。 |
| `files` | `empty.sql` | PK: `file_key`; `UNIQUE(sample_id)`, `UNIQUE(drive_file_id)`; FK: `parent_id -> folders(folder_id)`; `CHECK(shared IN (0,1))`; `CHECK(sample_id IS NOT NULL OR drive_file_id IS NOT NULL)` | `file_key`, `drive_file_id`, `parent_id`, `title`, `path`, `mime_type`, `modified_utc`, `created_utc`, `day`, `size_bytes`, `shared`, `format`, `format_code`, `extension`, `initial_status`, `topic`, `evidence`, `summary` | カタログの中核エンティティ。Drive ID と内部整数キー `file_key` を 1:1 対応させ、初期メタデータと不変ベースライン項目を保持。 |
| `shortcuts` | `empty.sql` | PK: `drive_file_id`; FK: `parent_id -> folders(folder_id)`; `CHECK(shared IN (0,1))` | `drive_file_id`, `parent_id`, `title`, `modified_utc`, `created_utc`, `shared` | `application/vnd.google-apps.shortcut` を存在記録のみ保存。リンク先は辿らず調査範囲を拡大しない。 |
| `inventory_status` | `body.sql` | PK: `file_key`; FK: `file_key -> files`, `run_id -> ingestion_runs` | `file_key`, `run_id`, `availability`, `note` | ファイルの可視性・保留状態（未記載時はビュー上で `'listed'` 扱い。欠落・古い版保留等を記録）。部分走査から削除を推定しない。 |
| `inventory_versions` | `refresh.sql` | PK: `file_key`; FK: `file_key -> files`, `event_id -> drive_events` | `file_key`, `event_id`, `content_hash`, `last_version`, `head_revision` | Drive API の最新版識別子（最強ダイジェスト `sha256Checksum:...` 等、`version`, `headRevisionId`）を追跡し、変更検知に利用。 |
| `inventory_hashes` **[v4 拡張]** | `empty.sql` / `body.sql` / `inventory.py` | PK: `file_key`; FK: `file_key -> files(file_key)`; `CHECK(md5 IS NULL OR length(md5)=32)`, `CHECK(sha1 IS NULL OR length(sha1)=40)`, `CHECK(sha256 IS NULL OR length(sha256)=64)` | `file_key`, `md5`, `sha1`, `sha256`, `source_modified`, `observed_utc` | Drive API メタデータ由来のチェックサムをアルゴリズム別に構造化保持。小文字 16 進を検証。チェックサム目的のバイナリ取得は行わない。 |
| `inventory_descriptions` **[v4 拡張]** | `empty.sql` / `body.sql` / `inventory.py` | PK: `(entity_type, drive_id)`; `CHECK(entity_type IN ('file','folder'))`; FK: `file_key -> files`, `folder_id -> folders`; 排他 `CHECK`（`file` なら `file_key` のみ非 NULL、`folder` なら `folder_id` のみ非 NULL） | `entity_type`, `drive_id`, `file_key`, `folder_id`, `description`, `source_modified`, `observed_utc` | ファイルおよびフォルダの Drive `description` をスパース保存（空説明は行を持たない）。説明文はユーザー文字列としてログ非出力扱い。 |
| `round3` | `empty.sql` | PK: `file_key`; FK: `file_key -> files` | `file_key`, `method` | 初期フェーズ（Round 3）で追加分類された対象ファイルのコホート記録。`additions` ビューの結合元。 |

---

### ドメイン 3: 初期分類・タグ・関係・タスク（6 テーブル）

v3 からの凍結ベースラインおよび明示的な構造化メタデータを保持するテーブル群。手動編集やルール再分類後も、元のベースライン参照元として保護される。

| テーブル名 | 定義元 | 主キー・外部キー・制約 | 主要カラム | 役割・更新ライフサイクル |
|---|---|---|---|---|
| `file_kinds` | `empty.sql` | PK: `(file_key, kind, position)`; FK: `file_key -> files`, `kind -> kinds`; `CHECK(representative IN (0,1))` + 部分一意索引 `ix_primary` | `file_key`, `kind`, `position`, `representative`, `status` | ファイルの初期種別割り当て。`representative=1` は 1 ファイル最大 1 件。`local_fields.original()` が凍結ベースラインとして参照。 |
| `file_roles` | `empty.sql` | PK: `(file_key, role, position)`; FK: `file_key -> files`, `role -> roles` | `file_key`, `role`, `position`, `basis`, `status` | ファイルの初期ロール割り当てと根拠（`basis`）。 |
| `tags` | `empty.sql` | PK: `tag_id`; FK: `file_key -> files`, `axis -> axes`, `(axis, opt) -> options(axis, opt)`; `CHECK(opt IS NOT NULL OR value IS NOT NULL)` | `tag_id`, `file_key`, `axis`, `opt`, `value`, `position`, `status`, `source`, `checked_at` | 初期タグ（選択値 `opt` または自由値 `value`、あるいは両方）。 |
| `relations` | `empty.sql` | PK: `(source_key, target_key, opt)`; FK: `source_key/target_key -> files`, `(axis, opt) -> options`; `CHECK(axis='relation')`; `CHECK(source_key<>target_key)` | `source_key`, `target_key`, `axis`, `opt`, `evidence`, `status` | 異なる 2 ファイル間の有向関係（改訂版・添付元・一式等）を根拠付きで表現。自己参照を禁止。 |
| `tasks` | `empty.sql` | PK: `task_id`; FK: `file_key -> files`; `CHECK(a='action')`, `CHECK(p='progress')`, `CHECK(d='due')`; 各列 `(a,action)`, `(p,progress)`, `(d,deadline_type)` が `options(axis,opt)` へ複合 FK | `task_id`, `file_key`, `action`, `progress`, `deadline_type`, `deadline`, `evidence`, `checked_at` | ファイルに紐づく要対応タスク（アクション・進捗・期限種別）。固定識別子列 `a`/`p`/`d` により 3 軸の語彙整合性を SQLite 層で強制。 |
| `prior_observations` | `body.sql` | `WITHOUT ROWID`; PK: `(file_key, source)`; FK: `file_key -> files` | `file_key`, `source`, `observation` | 過去の調査や別系統からの事前観察メモを情報源別に不変保存。後続の自動分類で上書きしない。 |

---

### ドメイン 4: 現行状態・手動編集保護・アクティブ投影（6 テーブル）

検索・UI 表示・分類投影の現在値を保持しつつ、人の手動編集を機械分類から厳格に隔離する層。

| テーブル名 | 定義元 | 主キー・外部キー・制約 | 主要カラム | 役割・更新ライフサイクル |
|---|---|---|---|---|
| `current` | `empty.sql` | PK: `file_key`; FK: `file_key -> files`; `revision DEFAULT 0` | `file_key`, `revision`, `status`, `topic`, `search_text`, `data`, `changed_at` | 全ファイルの現行投影状態。`revision=0 AND data IS NULL` の行のみ自動分類投影を許可し、手動編集済みの行は上書き禁止。 |
| `revisions` | `empty.sql` | PK: `(file_key, revision)`; FK: `file_key -> files` | `file_key`, `revision`, `data`, `changed_at` | 手動編集の完全履歴。`catalog.py verify` は `current.revision > 0` の全行について `revisions.data IS current.data` を検証する。 |
| `active_kinds` | `empty.sql` | FK: `file_key -> files`, `kind -> kinds` | `file_key`, `kind`, `position` | `current` に同期された現行の有効種別投影。`catalog`, `kind_use`, `kind_counts` ビューが参照。 |
| `active_roles` | `empty.sql` | FK: `file_key -> files`, `role -> roles` | `file_key`, `role` | `current` に同期された現行の有効ロール投影。 |
| `active_tags` | `empty.sql` | FK: `file_key -> files`, `axis -> axes`, `(axis, opt) -> options(axis, opt)` | `file_key`, `axis`, `opt`, `value`, `position` | `current` に同期された現行の有効タグ投影。 |
| `new_baselines` | `refresh.sql` | PK: `file_key`; `UNIQUE(record_id)`; FK: `file_key -> files`, `record_id -> content_records` | `file_key`, `record_id`, `status`, `summary`, `data` | 本文抽出後のルール分類（`evidence*`）が生成した最新ベースライン JSON。本文更新時には古いポインタを残さず削除し再確認へ戻す。 |

---

### ドメイン 5: 実行履歴・観測証跡（3 テーブル）

すべての取り込み・分類・監査バッチを `run_id` 単位で追跡し、閉じた実行（`state='closed'`）の改ざんを防ぐ監査証跡層。

| テーブル名 | 定義元 | 主キー・外部キー・制約 | 主要カラム | 役割・更新ライフサイクル |
|---|---|---|---|---|
| `ingestion_runs` | `body.sql` | PK: `run_id`; `CHECK(complete_scan IN (0,1))` | `run_id`, `start_utc`, `finish_utc`, `description`, `complete_scan`, `state`, `facts_json` | 実行バッチ台帳。`start_run()` で `'open'` 作成、`catalog.py finish` で整合性検証後に `'closed'` と検証結果 JSON を確定（以降再利用不可）。 |
| `drive_events` | `body.sql` | PK: `event_id`; FK: `run_id -> ingestion_runs`; `UNIQUE(run_id, drive_id, entity, fingerprint)` | `event_id`, `run_id`, `drive_id`, `entity`, `observed_at`, `payload`, `fingerprint` | Drive から取得したサニタイズ済み生メタデータ観測ログ（不変）。`fingerprint` は `payload` の SHA-256 で、`verify --deep` で全件照合。 |
| `run_manifests` | `refresh.sql` | `WITHOUT ROWID`; PK: `(run_id, sha256)`; FK: `run_id -> ingestion_runs` | `run_id`, `sha256`, `observed_at`, `complete`, `root_id`, `counts_json`, `proof_json` | インベントリ入力マニフェストの SHA-256・完全走査証跡（`proof_json`）・集計値を記録し、同一マニフェストの二重適用を冪等に防止。 |

---

### ドメイン 6: 本文抽出・チャンク重複排除・品質検証（7 テーブル）

複数抽出器（Drive MCP / PyMuPDF / tesserocr / Office 等）から得られた本文・原文・詳細メタデータをバージョン管理しつつ重複排除保存する層。

| テーブル名 | 定義元 | 主キー・外部キー・制約 | 主要カラム | 役割・更新ライフサイクル |
|---|---|---|---|---|
| `content_records` | `body.sql` | PK: `record_id`; FK: `run_id -> ingestion_runs`, `file_key -> files`; `CHECK(chars>=0)`; `UNIQUE(file_key, payload_sha256)`; `UNIQUE(file_key, record_id)` | `record_id`, `run_id`, `file_key`, `source_modified`, `collected_at`, `sha256`, `extractor`, `extraction_state`, `scope`, `error`, `page_total`, `ocr_score`, `chars`, `source_chars`, `meta_chars`, `text_sha256`, `payload_sha256`, `origin` | 抽出実行 1 回分の不変ヘッダー記録。同一ファイルの再抽出や OCR 改善も上書きせず新 `record_id` として履歴保存。`verify --deep` で文字数とハッシュを再計算検証。 |
| `content_sources` | `body.sql` | PK: `file_key`; `UNIQUE(record_id)`; FK: `file_key -> files`, 複合 FK `(file_key, record_id) -> content_records(file_key, record_id)` | `file_key`, `record_id` | 各ファイルの「現行採用レコード」ポインタ（1 ファイル高々 1 件）。複合 FK により他ファイルの `record_id` 誤参照を構造的に防止。 |
| `content_queue` | `body.sql` | PK: `file_key`; FK: `file_key -> files`, `last_run -> ingestion_runs` | `file_key`, `last_run`, `state`, `detail`, `last_attempt`, `attempts` | 抽出ワークキュー（`pending`, `refresh`, `done`, `partial`, `error`, `structure`, `changed`, `denied`, `missing`, `unsupported`, `deferred` 等）。`catalog.py plan` の対象選定元。 |
| `body_blocks` | `body.sql` | PK: `block_id`; `UNIQUE(digest)` | `block_id`, `digest` (SHA-256 BLOB), `characters`, `body` | 32 KiB（32,768 文字上限、改行境界調整あり）のコンテンツアドレスド文字列チャンク格納庫。重複文書・再抽出間で共通チャンクを自動共有。 |
| `content_parts` | `body.sql` | `WITHOUT ROWID`; PK: `(record_id, stream, part_no)`; FK: `record_id -> content_records`, `block_id -> body_blocks`; `CHECK(stream IN ('body','source','details'))` | `record_id`, `stream`, `part_no`, `offset_chars`, `block_id` | 抽出レコードの 3 ストリーム（`body`: 正規化本文、`source`: 原文/構造表現、`details`: 抽出器メタデータ・レイアウト）を順序付きチャンク列として結合。 |
| `content_locations` | `body.sql` | `WITHOUT ROWID`; PK: `(record_id, seq)`; FK: `record_id -> content_records` | `record_id`, `seq`, `label`, `method`, `start_char`, `char_count`, `score`, `detail` | ページ番号・見出し段落・シート名・スライド番号等の 0 始まり文字オフセット対応表。`verify` で範囲逸脱を検証。 |
| `content_checks` | `body.sql` | `WITHOUT ROWID`; PK: `(record_id, rule)`; FK: `record_id -> content_records` | `record_id`, `rule`, `status`, `reason` | 取り込み時品質チェック（文字化け・空白率・欠落ページ等）のルール別診断結果。 |

---

### ドメイン 7: ルール分類・派生キーワード・ブラインド監査（6 テーブル）

決定論的ルール分類の履歴・最新ポインタ、NLP/LLM 由来の派生キーワード、および再現可能なブラインド標本監査を分離管理する層。

| テーブル名 | 定義元 | 主キー・外部キー・制約 | 主要カラム | 役割・更新ライフサイクル |
|---|---|---|---|---|
| `classification_log` | `body.sql` | PK: `decision_id`; FK: `run_id -> ingestion_runs`, `file_key -> files`, `record_id -> content_records`; `UNIQUE(file_key, record_id, rule_set)` | `decision_id`, `run_id`, `file_key`, `record_id`, `rule_set`, `action`, `kinds_json`, `tags_json`, `reason`, `prior_json`, `saved_utc` | ルール版（`evidence-1.3`, `evidence-1.4` 等）ごとの分類判定履歴。`UNIQUE(file_key, record_id, rule_set)` により新ルール版を非破壊で追記保存。 |
| `classification_latest` | `body.sql` | PK: `file_key`; `UNIQUE(decision_id)`; FK: `file_key -> files`, `decision_id -> classification_log` | `file_key`, `decision_id`, `action` | 各ファイルの最新分類ポインタ。`verify` で `content_sources.record_id` との一致を強制。本文更新時は古いポインタを削除。 |
| `derived_keywords` **[v4 拡張]** | `empty.sql` / `body.sql` | PK: `(file_key, keyword, method)`; FK: `file_key -> files(file_key)`, `record_id -> content_records(record_id)`; `CHECK(length(trim(keyword))>0)` | `file_key`, `record_id`, `keyword`, `method`, `model`, `score`, `created_utc` | NLP/LLM 等による派生キーワードを抽出手法・モデル名・スコア・対象 `record_id` のプロヴェナンス付きで分離保存。Drive メタデータや手動編集と混在させない。 |
| `audit_protocol` | `refresh.sql` | `WITHOUT ROWID`; PK: `(run_id, batch)`; FK: `run_id -> ingestion_runs` | `run_id`, `batch`, `scope`, `seed`, `method`, `population`, `sample_size`, `checked` | ブラインド標本監査の実施条件（母集団スコープ、`seed`、`sha256-order-v1`、標本数、査読完了数）。 |
| `audit_population` | `refresh.sql` | `WITHOUT ROWID`; PK: `(run_id, batch, file_key)`; FK: `run_id -> ingestion_runs`, `file_key -> files`, `record_id -> content_records` | `run_id`, `batch`, `file_key`, `record_id`, `selection_hash` | 抽選時点の適格母集団全件と決定論的ハッシュ `sha256(seed + "\n" + drive_file_id)` を凍結保存。 |
| `review_samples` | `refresh.sql` | `WITHOUT ROWID`; PK: `(run_id, batch, file_key)`; FK: `run_id -> ingestion_runs`, `file_key -> files`, `record_id -> content_records` | `run_id`, `batch`, `file_key`, `record_id`, `draw_order`, `population`, `seed`, `before_json`, `after_json`, `judgement`, `notes` | 抽選された上位 N 件の監査票。`blind` で候補・タイトルを伏せて抽出し、`review --apply` で独立判定と一致度（完全一致/一部一致/異なる候補/保留等）を追記（既存判定の上書き不可）。 |

---

### ドメイン 8: ポータブル全文検索インデックス（4 テーブル — `text_index_schema_version = 2`）

SQLite 拡張機能（FTS5 トークナイザ等）に一切依存せず、日本語を含む任意 Unicode 部分一致検索を標準ライブラリのみで実現する転置インデックス層（`scripts/body_index.py`）。

| テーブル名 | 定義元 | 主キー・外部キー・制約 | 主要カラム | 役割・更新ライフサイクル |
|---|---|---|---|---|
| `text_units` | `body_index.py` | PK: `unit`; `UNIQUE(record_id, part_no)` | `unit`, `record_id`, `part_no`, `block_id`, `start_char`, `prev_block` | `content_parts(stream='body')` の各チャンクに連番 `unit` ID を付与。チャンク境界跨ぎ照合用に `prev_block`（直前ブロック ID）を保持。 |
| `text_grams` | `body_index.py` | `WITHOUT ROWID`; PK: `(gram, batch)` | `gram` (INTEGER), `batch` (INTEGER), `data` (BLOB) | NFKC + casefold 後の隣接 2 文字（Unicode bigram）および ASCII 3 文字（trigram）の転置リスト。`array('I')` リトルエンディアンを 120B 以上で zlib 圧縮（先頭 `'Z'` / 非圧縮 `'B'`）しバッチ追記。 |
| `text_indexed` | `body_index.py` | PK: `record_id` | `record_id`, `text_hash`, `units`, `characters` | 索引構築済み `record_id` のチェックポイント。増分ビルド時の未索引差分特定と `body_index.verify()` の整合性検査に使用。 |
| `text_index_info` | `body_index.py` | PK: `name` | `name`, `value` | 索引スキーマ版（`schema`='2'）および構築時 Unicode データベース版（`unicode`）を記録。 |

---

## 4. 全 11 ビュー詳細

| ビュー名 | 定義元 | 参照テーブル / ビュー | 役割・利用場面 |
|---|---|---|---|
| `catalog` | `empty.sql` | `files`, `current`, `active_kinds`, `kinds`, `active_roles`, `roles` | UI・照会用の標準統合ビュー。ファイル基本情報、現行ステータス・主題、有効種別/ロールの区切り連結、編集リビジョン・`saved_json` を 1 行に集約。 |
| `kind_use` | `empty.sql` | `files`, `current`, `active_kinds`, `kinds` | ファイルと現行種別（`kind`, `family`, `position`）の展開ビュー。種別ごとの該当ファイル一覧抽出に使用。 |
| `kind_counts` | `empty.sql` | `kinds`, `active_kinds` | 語彙定義上の全 `kinds` に対する現行関連ファイル数の集計（0 件種別も含む `LEFT JOIN`）。 |
| `baseline` | `empty.sql` | `files` | 手動編集や後続分類前の初期メタデータ（`initial_status`, `topic`, `evidence`, `summary`）のみを切り出した読み取り専用ビュー。 |
| `additions` | `empty.sql` | `catalog`, `round3` | `round3` コホートに属するファイルを `catalog` 列 + `method` 付きで抽出するビュー。 |
| `body_parts` | `body.sql` | `content_records`, `content_parts`, `body_blocks` | 抽出レコードごとの各ストリーム・チャンク本文を結合した展開ビュー。 |
| `body_inventory` | `body.sql` | `files`, `content_sources`, `content_records`, `content_queue`, `classification_latest` | ファイルごとの現行抽出状態（`extractor`, `extraction_state`, `chars`, `ocr_score`）、キュー状態、最新分類アクション、および `same_timestamp`（`source_modified = modified_utc` 判定）を一覧化。 |
| `document_text` | `body.sql` | `body_inventory`, `content_parts`, `body_blocks` | 現行レコードを持つファイルについて、`body` ストリームの全チャンクを `part_no` 順で連結した全文ビュー（大量一括読み込みには `body_store.read_parts()` を推奨）。 |
| `body_decisions` | `body.sql` | `classification_latest`, `classification_log`, `files`, `current` | 各ファイルの最新ルール分類結果（`rule_set`, `action`, `kinds_json`, `tags_json`, `reason`, `prior_json`）を現行ステータス付きで参照するビュー。 |
| `collection_overview` | `refresh.sql` | `body_inventory`, `inventory_status` | `body_inventory` に可視性 `visibility`（既定 `'listed'`）と本文有無フラグ `has_text`（0/1）を加えた収集状況サマリービュー。 |
| `content_history` | `refresh.sql` | `content_records`, `files`, `content_sources` | 過去版を含む全抽出履歴に `drive_file_id` と現行採用フラグ `is_current`（0/1）を付与した履歴監査ビュー。 |

---

## 5. 明示的インデックス一覧（全 37 インデックス）

主キーおよび `UNIQUE` 制約由来の暗黙インデックスとは別に、正規 DDL は検索・集計・整合性のために以下の **37 個の明示的インデックス**を定義しています。

### `empty.sql` 定義（27 インデックス：v3 コア 21 + v4 拡張 6）

| インデックス名 | 対象テーブル・列・条件 | 用途 |
|---|---|---|
| `idx_terms` | `aliases(term)` | 別名から `kind` への逆引き |
| `ix_primary` | **UNIQUE** `file_kinds(file_key) WHERE representative=1` | 1 ファイルにつき代表種別を高々 1 件に制約 |
| `ix_kind` | `file_kinds(kind, file_key)` | 初期種別ごとのファイル検索 |
| `ix_role` | `file_roles(role, file_key)` | 初期ロールごとのファイル検索 |
| `ix_tags` | `tags(axis, opt, file_key)` | 初期タグの軸・選択値フィルタ |
| `ix_tags_by_file` | `tags(file_key)` | ファイル単位の初期タグ取得 |
| `ix_tree` | `folders(parent_id)` | フォルダ木の子要素走査 |
| `ix_active_k` | `active_kinds(kind, file_key)` | 現行種別ごとのファイル検索・`kind_counts` 集計 |
| `ix_active_kk` | `active_kinds(file_key)` | ファイル単位の現行種別取得 |
| `ix_active_r` | `active_roles(role, file_key)` | 現行ロールごとのファイル検索 |
| `ix_active_rr` | `active_roles(file_key)` | ファイル単位の現行ロール取得 |
| `ix_active_t` | `active_tags(axis, opt, file_key)` | 現行タグの軸・選択値フィルタ |
| `ix_active_tt` | `active_tags(file_key)` | ファイル単位の現行タグ取得 |
| `ix_current_status` | `current(status, file_key)` | 現行ステータス別フィルタ・件数集計 |
| `ix_files_parent` | `files(parent_id)` | フォルダ配下のファイル一覧取得 |
| `ix_files_name` | `files(title COLLATE NOCASE, file_key)` | 大文字小文字無視のファイル名ソート・前方一致 |
| `ix_files_time` | `files(modified_utc DESC, file_key)` | 更新日時降順ソート |
| `ix_files_bytes` | `files(size_bytes DESC, file_key)` | ファイルサイズ降順ソート |
| `ix_files_format` | `files(format, modified_utc DESC)` | 形式別・更新日時順の絞り込み |
| `ix_files_shared` | `files(shared, modified_utc DESC)` | 共有状態別・更新日時順の絞り込み |
| `ix_round3` | `round3(method)` | Round 3 コホート手法別集計 |
| `idx_inventory_hashes_sha256` **[v4 拡張]** | `inventory_hashes(sha256) WHERE sha256 IS NOT NULL` | SHA-256 完全重複検出・ローカルハッシュ照合（部分索引） |
| `idx_inventory_hashes_md5` **[v4 拡張]** | `inventory_hashes(md5) WHERE md5 IS NOT NULL` | MD5 重複検出・後方互換照合（部分索引） |
| `idx_inventory_descriptions_file_key` **[v4 拡張]** | `inventory_descriptions(file_key) WHERE file_key IS NOT NULL` | ファイル単位の Drive 説明文参照（部分索引） |
| `idx_inventory_descriptions_folder_id` **[v4 拡張]** | `inventory_descriptions(folder_id) WHERE folder_id IS NOT NULL` | フォルダ単位の Drive 説明文参照（部分索引） |
| `idx_derived_keywords_keyword` **[v4 拡張]** | `derived_keywords(keyword)` | キーワード逆引き検索 |
| `idx_derived_keywords_file_key` **[v4 拡張]** | `derived_keywords(file_key)` | ファイル単位の派生キーワード取得 |

### `body.sql` 定義（6 新規インデックス、上記 v4 拡張 6 個も冪等定義）

| インデックス名 | 対象テーブル・列・条件 | 用途 |
|---|---|---|
| `event_by_id` | `drive_events(drive_id, event_id)` | Drive ID 別の観測履歴追跡 |
| `records_by_text` | `content_records(text_sha256) WHERE chars>0` | 本文完全一致グループ検出（空本文除外の部分索引） |
| `records_by_date` | `content_records(file_key, source_modified)` | ファイル・版ごとの過去抽出レコード再利用照合 |
| `content_queue_by_state` | `content_queue(state, file_key)` | 抽出キューの状態別バッチ抽出（`plan`） |
| `decision_by_file` | `classification_log(file_key, decision_id)` | ファイル単位の分類履歴参照 |
| `decision_by_action` | `classification_latest(action, file_key)` | 最新分類アクション別の絞り込み・集計 |

### `refresh.sql` 定義（4 インデックス）

| インデックス名 | 対象テーブル・列・条件 | 用途 |
|---|---|---|
| `review_by_file` | `review_samples(file_key, record_id)` | ファイル・抽出レコード単位の監査票参照 |
| `inventory_visibility` | `inventory_status(availability, file_key)` | 可視性（`listed` 以外）の高速フィルタ |
| `records_by_run` | `content_records(run_id, record_id)` | 実行バッチ単位の抽出実績集計 |
| `records_by_method` | `content_records(extractor, extraction_state)` | 抽出器×状態別の品質集計・再試行計画 |

---

## 6. 設計の合理性（Design Rationale）

### 6.1 `body_blocks` + `content_parts` によるコンテンツアドレスド分割重複排除
- **課題**: 文書全文を 1 行の巨大 TEXT/BLOB として `content_records` に直接格納すると、(1) 同一文書のコピーや再抽出・OCR 再実行のたびに容量が線形膨張する、(2) 巨大行の読み書きで SQLite オーバーフローページが断片化する、(3) 先頭 18,000 文字のみ必要な分類処理でも数 MB の本文全体をメモリ展開してしまう。
- **解決**: `body_store.walk_blocks()` が本文・原文・詳細メタデータ（`stream IN ('body','source','details')`）を最大 32,768 文字（改行境界を考慮）のチャンクに分割し、SHA-256 ダイジェスト一意制約付きの `body_blocks` へ格納、`content_parts`（`WITHOUT ROWID`）で順序と `offset_chars` のみを参照する。これにより、コピー文書・再抽出間での自動重複排除と、`read_parts(start, limit)` によるストリーミング部分読み出し、さらに `verify --deep` でのブロック単位改ざん検知を同時に達成している。

### 6.2 `content_records` の不変履歴と `content_sources` の現行ポインタ分離
- **課題**: Tier 1（Drive スニペット）→ Tier 2（PyMuPDF）→ Tier 3（ローカル OCR）と段階的に抽出品質を引き上げる運用や、ファイル更新に伴う再取得において、既存レコードを `UPDATE` 上書きすると、以前の抽出結果・分類根拠・監査標本が参照していた本文が失われる。
- **解決**: `content_records` を追記専用の不変履歴テーブル（`UNIQUE(file_key, payload_sha256)`）とし、現在採用中の 1 レコードだけを `content_sources` に格納する。複合外部キー `FOREIGN KEY (file_key, record_id) REFERENCES content_records(file_key, record_id)` により他ファイルのレコード指し間違いを SQLite レベルで遮断し、差し替え時には `classification_latest` / `new_baselines` の古いポインタを自動失効させて不整合を防ぐ。

### 6.3 `current.revision > 0` / `current.data IS NOT NULL` + `revisions` の二重手動編集保護バリア
- **課題**: 決定論的分類ルールを `evidence-1.3` → `evidence-1.4` へ刷新・再実行する際、利用者が画面やツールで手動修正した分類結果を自動処理が誤って上書きしてはならない。
- **解決**: アプリケーション層のマージ判定（`revision > 0` または `data IS NOT NULL` なら投影スキップ）に加え、SQL 更新文でも `WHERE file_key=? AND revision=0 AND data IS NULL` を明示する**二重バリア**を採用している。さらに `revisions` が手動編集の全版を保存し、`catalog.py verify` が `current.revision > 0` の全行について `revisions.data IS current.data` を検査するため、手動編集の消失や乖離を確実に検知できる。

### 6.4 `inventory_hashes` / `inventory_descriptions` と `derived_keywords` の責務・プロヴェナンス分離
- **課題**: Drive API が返す一次観測メタデータ（チェックサム、説明文）と、ローカル NLP/LLM が本文から推論した派生キーワード、さらには手動編集を同じ列や JSON に混在させると、再スキャン時の上書き衝突・出典不明・不要なバイナリ取得を招く。
- **解決**:
  - `inventory_hashes`: Drive API メタデータの `md5`/`sha1`/`sha256` を桁数 `CHECK` 付きで保持する **Metadata-First** 設計。ハッシュ算出目的のバイナリ取得は一切行わず、メタデータ取得時点で得られたダイジェストを重複排除・変更検知・ローカル抽出 SHA-256 とのクロスチェックに活用する。
  - `inventory_descriptions`: ファイルとフォルダ双方の `description` を排他 `CHECK` 制約付きでスパース保存し、説明文のない大半の行でストレージを消費しない。
  - `derived_keywords`: 推論キーワードを `record_id`, `method`, `model`, `score`, `created_utc` とともに別テーブルへ隔離し、モデルの再実行・比較・撤回を一次データや手動編集に無影響で行える。

### 6.5 追記専用統制語彙 + `VERSIONS.json` + `settings` による単一正本管理
- **課題**: 複数エージェントや複数環境でカタログを長期運用する際、既存の `kind` / `role` / `axis` / `opt` ID を削除・再利用すると、過去の `classification_log`・`revisions`・`review_samples` の意味が破壊される。
- **解決**: 語彙マスター（`kinds`, `roles`, `axes`, `options`, `aliases`）は**追記専用（append-only）**を原則とし、`assets/VERSIONS.json` で `schema_version`, `schema_extensions`, `vocabulary_version`, `vocabulary_sha256`, `active_rule_set`, 互換範囲（`rule_set_compatibility`）を単一正本として固定する。データベース側の `PRAGMA user_version` と `settings` にも適用版を刻印し、スクリプト実行時の版不整合を未然に防ぐ。

### 6.6 `folders` の自己参照木と `shortcuts` の非追従ガードレール
- **課題**: Google Drive のショートカットを追従すると、マイドライブ外の共有アイテムや他者所有ディレクトリ、さらには循環参照へ調査範囲が意図せず拡大し、プライバシー境界と再現性が崩れる。
- **解決**: `folders` は単一ルート（`parent_id IS NULL`）を起点とする自己参照外部キー木とし、`inventory._folder_plan()` が取り込み時に BFS で循環・孤立ノードを拒否して全子孫の `path`/`depth` を一貫再計算する。一方ショートカットは `shortcuts` テーブルに存在記録のみ隔離し、リンク先への再帰走査を構造的に禁止している。

### 6.7 `text_grams` 圧縮 N-gram 索引と FTS5 ではなく独自実装を採る理由
- **課題**: SQLite 標準の FTS5 既定トークナイザは空白区切り前提のため日本語（CJK）の部分一致検索に弱く、ICU や外部形態素解析拡張は OS・Python 環境ごとの配布可搬性を損なう。また FTS5 の `trigram` トークナイザは 3 文字未満の日本語語彙（例: 「請求」「契約」「領収」の 2 文字語）を検索できない。
- **解決**: `body_index.py` は Python 標準ライブラリと SQLite のみで動作する Unicode 隣接 2 文字（bigram）+ ASCII 3 文字（trigram）転置索引を `text_units` / `text_grams`（`WITHOUT ROWID`）に構築する。NFKC + casefold 正規化、チャンク境界 192 文字オーバーラップ（`prev_block`）、最短転置リスト優先交差、120B 以上の zlib 圧縮、さらに未索引の新着レコードに対する自動フォールバック走査と原文実照合を組み合わせることで、ゼロ依存・高圧縮・CJK 2 文字部分一致の完全再現率（偽陰性ゼロ）を実現している。

### 6.8 `audit_protocol` / `audit_population` / `review_samples` による決定論的ブラインド監査と閉じた実行の不変性
- **課題**: 分類ルールの精度評価を恣意的なサンプリングや候補ラベル閲覧済みの状態で行うと確証バイアスが混入し、また完了済み実行バッチの後から監査結果を書き換えられると品質証跡の信頼性が失われる。
- **解決**: `catalog.py sample` は適格母集団全件を `audit_population` に凍結し、`sha256(seed + "\n" + drive_file_id)` の辞書順上位 N 件を `review_samples` に抽選する（`verify --deep` でハッシュと順序を全件再検証）。`blind` は分類候補とファイル名を伏せた最小パケットのみを出力し、`review --apply` は既存判定の上書きを拒否して一致度を集計する。そして `finish --deep` が全整合性検査を通過した `ingestion_runs` を `'closed'` へロックするため、監査は必ず `finish` 前に完結し、確定後の改変は構造的に防止される。

### 6.9 統制語彙 `1.1.0`（`rollup_map`・`axis_tiers`）・`unit_tagging.py`・`evidence-1.5`
- **`vocabulary.json` `1.1.0`（append-only）**: 既存 162 種別を削除・変更せず 6 種別（`plan06`, `notice09`, `transaction12`, `note05`, `note06`, `dataset06`）と別名 27 件を追記し、検索・集計用の中分類集約 `rollup_map`（47 組 → 33 中分類）と全 27 軸の 3 層運用区分 `axis_tiers`（第1層: 自動基幹 12 軸、第2層: 半自動・キーワード補完 6 軸、第3層: 手動専用・格下げ 9 軸）を追加。既存 DB へは `scripts/sync_vocabulary.py` で冪等同期する。
- **`scripts/unit_tagging.py`**: `subtree_triage` のバンドル判定から `unit` を決定論付与する。`local_fields._SPECIAL` 契約に従い、正規値は `files.find_unit`・`tags(axis='unit')`・`new_baselines.data['unit']`・`current.search_text` に格納し、`active_tags` には書き込まない。
- **`scripts/evidence_v15.py`（`evidence-1.5`）**: `generated03 -> filepart05 / program02`（XML）の非破壊補足、`clip01`/`clip03` 優先順位整理、`transaction02` の `JDATE` 許容と複合帳票の `要照合` 維持、`plan06` 先行判定による `material02` ガード、および汎用フォールバック種別が既存 `prior_kind` に譲る設計を導入。
