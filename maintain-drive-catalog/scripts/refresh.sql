-- Additional per-file state. A revision of zero does not grant permission to replace saved edits.
BEGIN IMMEDIATE;
CREATE TABLE IF NOT EXISTS inventory_versions(
 file_key INTEGER PRIMARY KEY REFERENCES files, event_id INTEGER REFERENCES drive_events,
 content_hash TEXT, last_version TEXT, head_revision TEXT);
CREATE TABLE IF NOT EXISTS new_baselines(
 file_key INTEGER PRIMARY KEY REFERENCES files, record_id INTEGER UNIQUE REFERENCES content_records,
 status TEXT NOT NULL, summary TEXT NOT NULL, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS run_manifests(
 run_id TEXT NOT NULL REFERENCES ingestion_runs, sha256 TEXT NOT NULL,
 observed_at TEXT NOT NULL, complete INTEGER NOT NULL, root_id TEXT NOT NULL,
 counts_json TEXT NOT NULL, proof_json TEXT NOT NULL, PRIMARY KEY(run_id,sha256)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS review_samples(
 run_id TEXT NOT NULL REFERENCES ingestion_runs, batch TEXT NOT NULL,
 file_key INTEGER NOT NULL REFERENCES files, record_id INTEGER REFERENCES content_records,
 draw_order INTEGER NOT NULL, population INTEGER NOT NULL, seed TEXT NOT NULL,
 before_json TEXT NOT NULL, after_json TEXT, judgement TEXT, notes TEXT,
 PRIMARY KEY (run_id,batch,file_key)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS audit_population(
 run_id TEXT NOT NULL REFERENCES ingestion_runs,batch TEXT NOT NULL,file_key INTEGER NOT NULL REFERENCES files,
 record_id INTEGER NOT NULL REFERENCES content_records,selection_hash TEXT NOT NULL,
 PRIMARY KEY(run_id,batch,file_key)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS audit_protocol(
 run_id TEXT NOT NULL REFERENCES ingestion_runs,batch TEXT NOT NULL,scope TEXT NOT NULL,seed TEXT NOT NULL,
 method TEXT NOT NULL,population INTEGER NOT NULL,sample_size INTEGER NOT NULL,checked INTEGER NOT NULL,
 PRIMARY KEY(run_id,batch)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS review_by_file ON review_samples(file_key,record_id);
CREATE VIEW IF NOT EXISTS collection_overview AS
 SELECT i.*,coalesce(v.availability,'listed') AS visibility,
  CASE WHEN i.record_id IS NULL THEN 0 ELSE i.chars>0 END AS has_text
 FROM body_inventory i LEFT JOIN inventory_status v USING(file_key);
CREATE VIEW IF NOT EXISTS content_history AS
 SELECT f.drive_file_id,r.*,s.record_id IS NOT NULL AS is_current
 FROM content_records r JOIN files f USING(file_key)
 LEFT JOIN content_sources s USING(file_key,record_id);
CREATE INDEX IF NOT EXISTS inventory_visibility ON inventory_status(availability,file_key);
CREATE INDEX IF NOT EXISTS records_by_run ON content_records(run_id,record_id);
CREATE INDEX IF NOT EXISTS records_by_method ON content_records(extractor,extraction_state);
INSERT OR IGNORE INTO kinds(kind,family,prior_group,name,meaning,boundary,default_role) VALUES
('report08','調べ物・メモ・索引','調査と整理','調査メモ・収集資料の整理記録','調べた問いに関して複数の情報源や会話を整理し、出典や未確認点を残した資料','単一資料の要約、対話の逐語記録、独自の評価が主の考察と区別する','R08');
INSERT OR IGNORE INTO aliases VALUES('report08','調べ物の記録'),('report08','調査整理メモ'),('report08','調査ノート');
COMMIT;
