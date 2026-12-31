-- Extension to a DriveCatalog v3 database. No content is deleted.
BEGIN IMMEDIATE;
PRAGMA user_version=4;
UPDATE settings SET value='4' WHERE name='schema';
CREATE TABLE ingestion_runs(
 run_id TEXT PRIMARY KEY, start_utc TEXT NOT NULL, finish_utc TEXT, description TEXT NOT NULL,
 complete_scan INTEGER NOT NULL DEFAULT 0 CHECK(complete_scan IN (0,1)),
 state TEXT NOT NULL, facts_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE drive_events(
 event_id INTEGER PRIMARY KEY,
 run_id TEXT NOT NULL REFERENCES ingestion_runs, drive_id TEXT NOT NULL, entity TEXT NOT NULL,
 observed_at TEXT, payload TEXT NOT NULL, fingerprint TEXT NOT NULL,
 UNIQUE(run_id,drive_id,entity,fingerprint)
);
CREATE INDEX event_by_id ON drive_events(drive_id, event_id);
CREATE TABLE inventory_status(
 file_key INTEGER PRIMARY KEY REFERENCES files, run_id TEXT NOT NULL REFERENCES ingestion_runs, availability TEXT NOT NULL, note TEXT
);
CREATE TABLE IF NOT EXISTS inventory_hashes(
 file_key INTEGER PRIMARY KEY REFERENCES files(file_key),
 md5 TEXT CHECK(md5 IS NULL OR length(md5)=32),
 sha1 TEXT CHECK(sha1 IS NULL OR length(sha1)=40),
 sha256 TEXT CHECK(sha256 IS NULL OR length(sha256)=64),
 source_modified TEXT,
 observed_utc TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_inventory_hashes_sha256 ON inventory_hashes(sha256) WHERE sha256 IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_inventory_hashes_md5 ON inventory_hashes(md5) WHERE md5 IS NOT NULL;
CREATE TABLE IF NOT EXISTS inventory_descriptions(
 entity_type TEXT NOT NULL CHECK(entity_type IN ('file','folder')),
 drive_id TEXT NOT NULL,
 file_key INTEGER REFERENCES files(file_key),
 folder_id TEXT REFERENCES folders(folder_id),
 description TEXT NOT NULL,
 source_modified TEXT,
 observed_utc TEXT NOT NULL,
 PRIMARY KEY(entity_type, drive_id),
 CHECK((entity_type='file' AND file_key IS NOT NULL AND folder_id IS NULL)
    OR (entity_type='folder' AND folder_id IS NOT NULL AND file_key IS NULL))
);
CREATE INDEX IF NOT EXISTS idx_inventory_descriptions_file_key ON inventory_descriptions(file_key) WHERE file_key IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_inventory_descriptions_folder_id ON inventory_descriptions(folder_id) WHERE folder_id IS NOT NULL;
CREATE TABLE content_records(
 record_id INTEGER PRIMARY KEY, run_id TEXT NOT NULL REFERENCES ingestion_runs,
 file_key INTEGER NOT NULL REFERENCES files, source_modified TEXT, collected_at TEXT,
 sha256 TEXT, extractor TEXT NOT NULL, extraction_state TEXT NOT NULL,
 scope TEXT NOT NULL, error TEXT, page_total INTEGER, ocr_score REAL,
 chars INTEGER NOT NULL CHECK(chars>=0), source_chars INTEGER NOT NULL, meta_chars INTEGER NOT NULL,
 text_sha256 TEXT NOT NULL, payload_sha256 TEXT NOT NULL, origin TEXT,
 UNIQUE(file_key,payload_sha256), UNIQUE(file_key,record_id)
);
CREATE INDEX records_by_text ON content_records(text_sha256) WHERE chars>0;
CREATE INDEX records_by_date ON content_records(file_key,source_modified);
CREATE TABLE content_sources(
 file_key INTEGER PRIMARY KEY REFERENCES files, record_id INTEGER NOT NULL UNIQUE,
 FOREIGN KEY (file_key,record_id) REFERENCES content_records(file_key,record_id)
);
CREATE TABLE content_queue(
 file_key INTEGER PRIMARY KEY REFERENCES files, last_run TEXT NOT NULL REFERENCES ingestion_runs,
 state TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '', last_attempt TEXT, attempts INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX content_queue_by_state ON content_queue(state,file_key);
CREATE TABLE body_blocks(
 block_id INTEGER PRIMARY KEY, digest BLOB NOT NULL UNIQUE,
 characters INTEGER NOT NULL, body TEXT NOT NULL
);
CREATE TABLE content_parts(
 record_id INTEGER NOT NULL REFERENCES content_records, stream TEXT NOT NULL CHECK(stream IN ('body','source','details')),
 part_no INTEGER NOT NULL, offset_chars INTEGER NOT NULL,
 block_id INTEGER NOT NULL REFERENCES body_blocks,
 PRIMARY KEY (record_id,stream,part_no)
) WITHOUT ROWID;
CREATE TABLE content_locations(
 record_id INTEGER NOT NULL REFERENCES content_records,
 seq INTEGER NOT NULL, label TEXT NOT NULL, method TEXT,
 start_char INTEGER, char_count INTEGER, score REAL, detail TEXT,
 PRIMARY KEY (record_id,seq)
) WITHOUT ROWID;
CREATE TABLE content_checks(
 record_id INTEGER NOT NULL REFERENCES content_records, rule TEXT NOT NULL,
 status TEXT NOT NULL, reason TEXT NOT NULL, PRIMARY KEY (record_id,rule)
) WITHOUT ROWID;
CREATE TABLE classification_log(
 decision_id INTEGER PRIMARY KEY, run_id TEXT NOT NULL REFERENCES ingestion_runs,
 file_key INTEGER NOT NULL REFERENCES files, record_id INTEGER REFERENCES content_records,
 rule_set TEXT NOT NULL, action TEXT NOT NULL, kinds_json TEXT NOT NULL, tags_json TEXT NOT NULL,
 reason TEXT NOT NULL, prior_json TEXT NOT NULL, saved_utc TEXT NOT NULL,
 UNIQUE(file_key,record_id,rule_set)
);
CREATE INDEX decision_by_file ON classification_log(file_key,decision_id);
CREATE TABLE classification_latest(
 file_key INTEGER PRIMARY KEY REFERENCES files,
 decision_id INTEGER NOT NULL UNIQUE REFERENCES classification_log,
 action TEXT NOT NULL
);
CREATE INDEX decision_by_action ON classification_latest(action,file_key);
CREATE TABLE prior_observations(
 file_key INTEGER REFERENCES files, source TEXT NOT NULL, observation TEXT NOT NULL,
 PRIMARY KEY (file_key,source)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS derived_keywords(
 file_key INTEGER NOT NULL REFERENCES files(file_key),
 record_id INTEGER REFERENCES content_records(record_id),
 keyword TEXT NOT NULL CHECK(length(trim(keyword))>0),
 method TEXT NOT NULL,
 model TEXT NOT NULL DEFAULT '',
 score REAL,
 created_utc TEXT NOT NULL,
 PRIMARY KEY(file_key, keyword, method)
);
CREATE INDEX IF NOT EXISTS idx_derived_keywords_keyword ON derived_keywords(keyword);
CREATE INDEX IF NOT EXISTS idx_derived_keywords_file_key ON derived_keywords(file_key);
CREATE VIEW body_parts AS
 SELECT r.file_key,r.record_id,p.stream,p.part_no,p.offset_chars,b.characters,b.body
 FROM content_records r JOIN content_parts p USING(record_id) JOIN body_blocks b USING(block_id);
CREATE VIEW body_inventory AS
 SELECT f.file_key,f.drive_file_id,f.title,f.path,f.format,f.modified_utc,f.shared,
    s.record_id,r.source_modified,r.collected_at,r.sha256,r.extractor,r.extraction_state,
    r.scope,r.error,r.page_total,r.ocr_score,r.chars,r.source_chars,r.meta_chars,r.text_sha256,
    q.state AS acquisition,q.detail AS acquisition_detail,q.attempts,a.action AS classification,
    CASE WHEN s.record_id IS NULL THEN NULL WHEN r.source_modified=f.modified_utc THEN 1
         WHEN r.source_modified IS NULL THEN NULL ELSE 0 END AS same_timestamp
 FROM files f LEFT JOIN content_sources s USING(file_key) LEFT JOIN content_records r USING(record_id,file_key)
 LEFT JOIN content_queue q USING(file_key) LEFT JOIN classification_latest a USING(file_key);
CREATE VIEW document_text AS
 SELECT i.*, (SELECT group_concat(body,'') FROM
    (SELECT b.body FROM content_parts p JOIN body_blocks b USING(block_id)
     WHERE p.record_id=i.record_id AND p.stream='body' ORDER BY p.part_no)) body
 FROM body_inventory i WHERE i.record_id IS NOT NULL;
CREATE VIEW body_decisions AS
 SELECT f.drive_file_id,f.title,c.status,f.file_key,d.record_id,d.rule_set,d.action,
 d.kinds_json,d.tags_json,d.reason,d.prior_json,d.saved_utc
 FROM classification_latest a JOIN classification_log d USING(decision_id,file_key)
 JOIN files f USING(file_key) JOIN current c USING(file_key);
COMMIT;
