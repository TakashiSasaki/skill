-- Empty DriveCatalog schema. User data and account settings are deliberately excluded.
BEGIN IMMEDIATE;
PRAGMA user_version=3;
CREATE TABLE axes(axis TEXT PRIMARY KEY, section TEXT NOT NULL, name TEXT NOT NULL UNIQUE, cardinality TEXT NOT NULL, advice TEXT NOT NULL);
CREATE TABLE options(axis TEXT NOT NULL REFERENCES axes, opt TEXT NOT NULL, label TEXT NOT NULL, PRIMARY KEY(axis,opt), UNIQUE(axis,label));
CREATE TABLE roles(role TEXT PRIMARY KEY, name TEXT NOT NULL UNIQUE, meaning TEXT NOT NULL, boundary TEXT NOT NULL);
CREATE TABLE kinds(kind TEXT PRIMARY KEY, family TEXT NOT NULL, prior_group TEXT NOT NULL, name TEXT NOT NULL UNIQUE, meaning TEXT NOT NULL, boundary TEXT NOT NULL, default_role TEXT NOT NULL REFERENCES roles);
CREATE TABLE aliases(kind TEXT NOT NULL REFERENCES kinds, term TEXT NOT NULL, PRIMARY KEY(kind,term));
CREATE TABLE files(file_key INTEGER PRIMARY KEY, sample_id TEXT UNIQUE, drive_file_id TEXT UNIQUE, batch TEXT, format TEXT,
 prior_kind TEXT, prior_other TEXT, topic TEXT, detail TEXT, review TEXT, evidence TEXT, find_unit TEXT, common_term TEXT,
 prior_state TEXT, target_time TEXT, title TEXT, parent_id TEXT REFERENCES folders(folder_id), path TEXT, mime_type TEXT, modified_utc TEXT, created_utc TEXT, day TEXT, size_bytes INTEGER, shared INTEGER CHECK(shared IN(0,1)), initial_status TEXT, summary TEXT, format_code TEXT, extension TEXT, CHECK(sample_id IS NOT NULL OR drive_file_id IS NOT NULL));
CREATE TABLE file_kinds(file_key INTEGER NOT NULL REFERENCES files, kind TEXT NOT NULL REFERENCES kinds,
 position TEXT NOT NULL DEFAULT '', representative INTEGER NOT NULL CHECK(representative IN(0,1)),
 status TEXT NOT NULL, PRIMARY KEY(file_key,kind,position));
CREATE TABLE file_roles(file_key INTEGER NOT NULL REFERENCES files, role TEXT NOT NULL REFERENCES roles,
 position TEXT NOT NULL DEFAULT '', basis TEXT NOT NULL, status TEXT NOT NULL,
 PRIMARY KEY(file_key,role,position));
CREATE TABLE tags(tag_id INTEGER PRIMARY KEY,file_key INTEGER NOT NULL REFERENCES files, axis TEXT NOT NULL REFERENCES axes,
 opt TEXT, value TEXT, position TEXT NOT NULL DEFAULT '', status TEXT NOT NULL, source TEXT, checked_at TEXT,
 FOREIGN KEY(axis,opt) REFERENCES options(axis,opt), CHECK(opt IS NOT NULL OR value IS NOT NULL));
CREATE TABLE relations(source_key INTEGER NOT NULL REFERENCES files, target_key INTEGER NOT NULL REFERENCES files,
 axis TEXT NOT NULL DEFAULT 'relation' CHECK(axis='relation'), opt TEXT NOT NULL, evidence TEXT, status TEXT NOT NULL,
 FOREIGN KEY(axis,opt) REFERENCES options(axis,opt), PRIMARY KEY(source_key,target_key,opt), CHECK(source_key<>target_key));
CREATE TABLE tasks(task_id INTEGER PRIMARY KEY,file_key INTEGER NOT NULL REFERENCES files,
 a TEXT DEFAULT 'action' NOT NULL CHECK(a='action'),action TEXT NOT NULL,
 p TEXT DEFAULT 'progress' NOT NULL CHECK(p='progress'), progress TEXT,
 d TEXT DEFAULT 'due' NOT NULL CHECK(d='due'),deadline_type TEXT,deadline TEXT, evidence TEXT, checked_at TEXT,
 FOREIGN KEY(a,action) REFERENCES options(axis,opt),FOREIGN KEY(p,progress) REFERENCES options(axis,opt),
 FOREIGN KEY(d,deadline_type) REFERENCES options(axis,opt));
CREATE TABLE settings(name TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE folders(
 folder_id TEXT PRIMARY KEY, parent_id TEXT REFERENCES folders(folder_id), title TEXT NOT NULL,
 path TEXT NOT NULL, shared INTEGER CHECK(shared IN(0,1)), depth INTEGER NOT NULL,
 modified_utc TEXT, created_utc TEXT, pages INTEGER NOT NULL, indexed_children INTEGER NOT NULL);
CREATE TABLE shortcuts(
 drive_file_id TEXT PRIMARY KEY, parent_id TEXT NOT NULL REFERENCES folders(folder_id),
 title TEXT NOT NULL, modified_utc TEXT,created_utc TEXT,shared INTEGER CHECK(shared IN(0,1)));
CREATE TABLE current(file_key INTEGER PRIMARY KEY REFERENCES files, revision INTEGER NOT NULL DEFAULT 0,
 status TEXT NOT NULL, topic TEXT, search_text TEXT NOT NULL, data TEXT, changed_at TEXT);
CREATE TABLE revisions(file_key INTEGER REFERENCES files, revision INTEGER NOT NULL, data TEXT NOT NULL,
 changed_at TEXT NOT NULL, PRIMARY KEY(file_key,revision));
CREATE TABLE active_kinds(file_key INTEGER REFERENCES files, kind TEXT NOT NULL REFERENCES kinds, position TEXT NOT NULL DEFAULT '');
CREATE TABLE active_roles(file_key INTEGER REFERENCES files, role TEXT NOT NULL REFERENCES roles);
CREATE TABLE active_tags(file_key INTEGER REFERENCES files,axis TEXT NOT NULL REFERENCES axes,opt TEXT,value TEXT,position TEXT,FOREIGN KEY(axis,opt) REFERENCES options(axis,opt));
CREATE TABLE round3(file_key INTEGER PRIMARY KEY REFERENCES files,method TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS inventory_hashes(
 file_key INTEGER PRIMARY KEY REFERENCES files(file_key),
 md5 TEXT CHECK(md5 IS NULL OR length(md5)=32),
 sha1 TEXT CHECK(sha1 IS NULL OR length(sha1)=40),
 sha256 TEXT CHECK(sha256 IS NULL OR length(sha256)=64),
 source_modified TEXT,
 observed_utc TEXT NOT NULL
);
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
CREATE INDEX idx_terms ON aliases(term);
CREATE UNIQUE INDEX ix_primary ON file_kinds(file_key) WHERE representative=1;
CREATE INDEX ix_kind ON file_kinds(kind,file_key);
CREATE INDEX ix_role ON file_roles(role,file_key);
CREATE INDEX ix_tags ON tags(axis,opt,file_key);
CREATE INDEX ix_tree ON folders(parent_id);
CREATE INDEX ix_tags_by_file ON tags(file_key);
CREATE INDEX ix_active_k ON active_kinds(kind,file_key);
CREATE INDEX ix_active_kk ON active_kinds(file_key);
CREATE INDEX ix_active_r ON active_roles(role,file_key);
CREATE INDEX ix_active_rr ON active_roles(file_key);
CREATE INDEX ix_active_t ON active_tags(axis,opt,file_key);
CREATE INDEX ix_active_tt ON active_tags(file_key);
CREATE INDEX ix_current_status ON current(status,file_key);
CREATE INDEX ix_files_parent ON files(parent_id);
CREATE INDEX ix_files_name ON files(title COLLATE NOCASE,file_key);
CREATE INDEX ix_files_time ON files(modified_utc DESC,file_key);
CREATE INDEX ix_files_bytes ON files(size_bytes DESC,file_key);
CREATE INDEX ix_files_format ON files(format,modified_utc DESC);
CREATE INDEX ix_files_shared ON files(shared,modified_utc DESC);
CREATE INDEX ix_round3 ON round3(method);
CREATE INDEX IF NOT EXISTS idx_inventory_hashes_sha256 ON inventory_hashes(sha256) WHERE sha256 IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_inventory_hashes_md5 ON inventory_hashes(md5) WHERE md5 IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_inventory_descriptions_file_key ON inventory_descriptions(file_key) WHERE file_key IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_inventory_descriptions_folder_id ON inventory_descriptions(folder_id) WHERE folder_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_derived_keywords_keyword ON derived_keywords(keyword);
CREATE INDEX IF NOT EXISTS idx_derived_keywords_file_key ON derived_keywords(file_key);
CREATE VIEW catalog AS
SELECT f.file_key,f.drive_file_id,f.title,f.path,f.parent_id,f.format,f.mime_type,f.extension,f.size_bytes,
 f.created_utc,f.modified_utc,f.shared,c.status,c.topic,f.sample_id,f.batch, f.common_term, f.review,
 (SELECT group_concat(name,' ／ ') FROM (SELECT DISTINCT k.name FROM active_kinds a JOIN kinds k USING(kind) WHERE a.file_key=f.file_key)) kinds,
 (SELECT group_concat(name,' ／ ') FROM (SELECT DISTINCT r.name FROM active_roles a JOIN roles r USING(role) WHERE a.file_key=f.file_key)) roles,
 f.evidence,f.prior_state,f.target_time,f.initial_status,f.summary,c.revision,c.changed_at,c.data AS saved_json
FROM files f JOIN current c USING(file_key);
CREATE VIEW kind_use AS
SELECT f.file_key,f.sample_id,f.drive_file_id,f.title,f.format,c.topic,k.kind,k.family,k.name kind_name,t.position,c.status
FROM files f JOIN current c USING(file_key) JOIN active_kinds t USING(file_key) JOIN kinds k USING(kind);
CREATE VIEW kind_counts AS
SELECT k.family,k.kind,k.name,count(DISTINCT t.file_key) AS related_files FROM kinds k LEFT JOIN active_kinds t USING(kind) GROUP BY k.kind;
CREATE VIEW baseline AS SELECT f.file_key,f.drive_file_id,f.sample_id,f.format,f.title,f.path,f.initial_status,f.topic,f.evidence,f.summary FROM files f;
CREATE VIEW additions AS
                  SELECT c.*,r.method FROM catalog c JOIN round3 r USING(file_key);
COMMIT;
