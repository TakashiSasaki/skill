"""Offline synthetic tests for inventory_hashes, inventory_descriptions, and derived_keywords."""
from __future__ import annotations
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parent.parent / 'scripts'
sys.path.insert(0, str(LIB))

import body_store as store
import catalog
import inventory as inv

T1 = '2025-01-01T00:00:00Z'
T2 = '2025-01-02T00:00:00Z'
T3 = '2025-01-03T00:00:00Z'

MD5_A = 'a' * 32
SHA1_A = 'b' * 40
SHA256_A = 'c' * 64

MD5_B = '1' * 32
SHA1_B = '2' * 40
SHA256_B = '3' * 64


def folder(ident='root', name='Root', parent=None, **extra):
    row = dict(id=ident, name=name, mimeType=inv.FOLDER, parents=[parent] if parent else [])
    row.update(extra)
    return row


def pdf_item(ident='f1', name='sample.pdf', parent='root', mt=T1, size='1024', **extra):
    row = dict(
        id=ident,
        name=name,
        parents=[parent],
        mimeType='application/pdf',
        modifiedTime=mt,
        createdTime=T1,
        shared=False,
        size=size,
    )
    row.update(extra)
    return row


class InventoryHashesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db = self.root / 'catalog.sqlite3'
        inv.create(self.db)
        self.d = store.connect(self.db)
        self.addCleanup(self.d.close)
        self.seq = 0

    def _manifest(self, items, *, full=True, observed=T1):
        self.seq += 1
        path = self.root / f'manifest-{self.seq}.jsonl'
        inv.write_manifest(path, items, 'root', complete=full, observed_at=observed)
        return path

    def _apply(self, items, *, run='run1', full=True, observed=T1, preview=False):
        path = self._manifest(items, full=full, observed=observed)
        return inv.apply_inventory(self.d, run, path, full=full, preview=preview)

    def test_all_three_checksums_stored_and_verified_deep(self):
        items = [
            folder(),
            pdf_item(
                'f1',
                md5Checksum=MD5_A.upper(),
                sha1Checksum=SHA1_A.upper(),
                sha256Checksum=SHA256_A.upper(),
                headRevisionId='rev1',
                version='10',
            ),
        ]
        res = self._apply(items, run='r1', full=True, observed=T1)
        self.assertEqual(res['new'], 1)

        row = self.d.execute(
            '''SELECT f.file_key, h.md5, h.sha1, h.sha256, h.source_modified, h.observed_utc,
                      v.content_hash, v.head_revision, v.last_version
               FROM files f
               JOIN inventory_hashes h USING(file_key)
               JOIN inventory_versions v USING(file_key)
               WHERE f.drive_file_id='f1' '''
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row['md5'], MD5_A)
        self.assertEqual(row['sha1'], SHA1_A)
        self.assertEqual(row['sha256'], SHA256_A)
        self.assertEqual(row['source_modified'], T1)
        self.assertEqual(row['observed_utc'], T1)
        self.assertEqual(row['content_hash'], f'sha256Checksum:{SHA256_A}')
        self.assertEqual(row['head_revision'], 'rev1')
        self.assertEqual(row['last_version'], '10')

        deep = catalog.verify(self.d, deep=True)
        self.assertEqual(deep['verified'], 'deep')
        self.assertEqual(deep['files'], 1)

        cli_res = catalog.main(['--db', str(self.db), 'verify', '--deep'])
        self.assertEqual(cli_res['verified'], 'deep')

    def test_partial_checksums_only_md5_or_only_sha1(self):
        items = [
            folder(),
            pdf_item('f_md5', name='only_md5.pdf', md5Checksum=MD5_A),
            pdf_item('f_sha1', name='only_sha1.pdf', sha1Checksum=SHA1_A),
            pdf_item('f_none', name='no_hash.pdf'),
        ]
        self._apply(items, run='r1', full=True, observed=T1)

        r_md5 = self.d.execute(
            '''SELECT h.md5, h.sha1, h.sha256, v.content_hash
               FROM files f JOIN inventory_hashes h USING(file_key)
               JOIN inventory_versions v USING(file_key)
               WHERE f.drive_file_id='f_md5' '''
        ).fetchone()
        self.assertEqual(r_md5['md5'], MD5_A)
        self.assertIsNone(r_md5['sha1'])
        self.assertIsNone(r_md5['sha256'])
        self.assertEqual(r_md5['content_hash'], f'md5Checksum:{MD5_A}')

        r_sha1 = self.d.execute(
            '''SELECT h.md5, h.sha1, h.sha256, v.content_hash
               FROM files f JOIN inventory_hashes h USING(file_key)
               JOIN inventory_versions v USING(file_key)
               WHERE f.drive_file_id='f_sha1' '''
        ).fetchone()
        self.assertIsNone(r_sha1['md5'])
        self.assertEqual(r_sha1['sha1'], SHA1_A)
        self.assertIsNone(r_sha1['sha256'])
        self.assertEqual(r_sha1['content_hash'], f'sha1Checksum:{SHA1_A}')

        r_none = self.d.execute(
            '''SELECT h.file_key
               FROM files f LEFT JOIN inventory_hashes h USING(file_key)
               WHERE f.drive_file_id='f_none' '''
        ).fetchone()
        self.assertIsNone(r_none['file_key'])

        self.assertEqual(catalog.verify(self.d, deep=True)['verified'], 'deep')

    def test_unchanged_preserves_hashes_and_modified_updates_or_clears(self):
        self._apply(
            [
                folder(),
                pdf_item('f1', mt=T1, md5Checksum=MD5_A, sha1Checksum=SHA1_A, sha256Checksum=SHA256_A),
            ],
            run='r1',
            full=True,
            observed=T1,
        )

        # Unchanged re-ingest omitting all checksums preserves existing inventory_hashes
        res2 = self._apply([pdf_item('f1', mt=T1)], run='r2', full=False, observed=T2)
        self.assertEqual(res2.get('unchanged'), 1)
        row2 = self.d.execute(
            '''SELECT h.md5, h.sha1, h.sha256, v.content_hash
               FROM files f JOIN inventory_hashes h USING(file_key)
               JOIN inventory_versions v USING(file_key)
               WHERE f.drive_file_id='f1' '''
        ).fetchone()
        self.assertEqual((row2['md5'], row2['sha1'], row2['sha256']), (MD5_A, SHA1_A, SHA256_A))
        self.assertEqual(row2['content_hash'], f'sha256Checksum:{SHA256_A}')

        # Modified file with only md5Checksum updates md5 and clears stale sha1/sha256
        res3 = self._apply(
            [pdf_item('f1', mt=T2, md5Checksum=MD5_B)],
            run='r3',
            full=False,
            observed=T2,
        )
        self.assertEqual(res3.get('changed'), 1)
        row3 = self.d.execute(
            '''SELECT h.md5, h.sha1, h.sha256, h.source_modified, v.content_hash
               FROM files f JOIN inventory_hashes h USING(file_key)
               JOIN inventory_versions v USING(file_key)
               WHERE f.drive_file_id='f1' '''
        ).fetchone()
        self.assertEqual(row3['md5'], MD5_B)
        self.assertIsNone(row3['sha1'])
        self.assertIsNone(row3['sha256'])
        self.assertEqual(row3['source_modified'], T2)
        self.assertEqual(row3['content_hash'], f'md5Checksum:{MD5_B}')

        # Modified file omitting all checksums clears the stale inventory_hashes row cleanly
        res4 = self._apply([pdf_item('f1', mt=T3)], run='r4', full=False, observed=T3)
        self.assertEqual(res4.get('changed'), 1)
        row4 = self.d.execute(
            '''SELECT h.md5, h.sha1, h.sha256, v.content_hash
               FROM files f LEFT JOIN inventory_hashes h USING(file_key)
               JOIN inventory_versions v USING(file_key)
               WHERE f.drive_file_id='f1' '''
        ).fetchone()
        self.assertIsNone(row4['md5'])
        self.assertIsNone(row4['sha1'])
        self.assertIsNone(row4['sha256'])
        self.assertIsNone(row4['content_hash'])
        self.assertEqual(self.d.execute('SELECT count(*) FROM inventory_hashes').fetchone()[0], 0)

        self.assertEqual(catalog.verify(self.d, deep=True)['verified'], 'deep')

    def test_cross_algorithm_diff_hash_detects_change(self):
        self._apply(
            [
                folder(),
                pdf_item('f1', mt=T1, md5Checksum=MD5_A, sha1Checksum=SHA1_A, sha256Checksum=SHA256_A),
            ],
            run='r1',
            full=True,
            observed=T1,
        )
        res = self._apply(
            [pdf_item('f1', mt=T1, md5Checksum=MD5_B)],
            run='r2',
            full=False,
            observed=T2,
        )
        self.assertEqual(res.get('changed'), 1)
        row = self.d.execute('SELECT md5, sha1, sha256 FROM inventory_hashes').fetchone()
        self.assertEqual((row['md5'], row['sha1'], row['sha256']), (MD5_B, None, None))

    def test_malformed_checksums_and_description_raise_value_error(self):
        bad_cases = [
            dict(md5Checksum='abc'),
            dict(md5Checksum='z' * 32),
            dict(md5Checksum=12345),
            dict(sha1Checksum='a' * 39),
            dict(sha1Checksum='g' * 40),
            dict(sha256Checksum='f' * 63),
            dict(sha256Checksum='0' * 63 + 'x'),
            dict(sha256Checksum=['0' * 64]),
            dict(description=123),
            dict(description=['not', 'a', 'string']),
            dict(description='bad\x00nul'),
        ]
        for extra in bad_cases:
            with self.subTest(extra=extra):
                with self.assertRaises(ValueError):
                    inv.normalize(pdf_item('f_bad', **extra))

    def test_inventory_descriptions_files_folders_preserve_update_clear_and_constraints(self):
        # Initial ingest with file + folder descriptions and whitespace-only description
        items = [
            folder('root', 'Root', modifiedTime=T1, description='  Root archive notes  '),
            folder('sub', 'Sub', parent='root', modifiedTime=T1, description='   \n\t '),
            pdf_item('f1', parent='sub', mt=T1, description='  Quarterly report summary  '),
            pdf_item('f_empty', name='empty_desc.pdf', parent='sub', mt=T1, description='   '),
        ]
        self._apply(items, run='r1', full=True, observed=T1)

        rows = {
            (r['entity_type'], r['drive_id']): dict(r)
            for r in self.d.execute('SELECT * FROM inventory_descriptions')
        }
        self.assertEqual(set(rows.keys()), {('folder', 'root'), ('file', 'f1')})
        self.assertEqual(rows[('folder', 'root')]['description'], 'Root archive notes')
        self.assertIsNone(rows[('folder', 'root')]['file_key'])
        self.assertEqual(rows[('folder', 'root')]['folder_id'], 'root')
        self.assertEqual(rows[('file', 'f1')]['description'], 'Quarterly report summary')
        self.assertIsNotNone(rows[('file', 'f1')]['file_key'])
        self.assertIsNone(rows[('file', 'f1')]['folder_id'])

        # Unchanged re-ingest omitting description preserves existing file & folder descriptions
        self._apply(
            [
                folder('root', 'Root', modifiedTime=T1),
                pdf_item('f1', parent='sub', mt=T1),
            ],
            run='r2',
            full=False,
            observed=T2,
        )
        rows2 = {
            (r['entity_type'], r['drive_id']): r['description']
            for r in self.d.execute('SELECT entity_type, drive_id, description FROM inventory_descriptions')
        }
        self.assertEqual(
            rows2,
            {('folder', 'root'): 'Root archive notes', ('file', 'f1'): 'Quarterly report summary'},
        )

        # Explicitly clearing description with '' deletes the row even when unchanged
        self._apply(
            [
                folder('root', 'Root', modifiedTime=T1, description=''),
                pdf_item('f1', parent='sub', mt=T1, description='Updated file memo'),
            ],
            run='r3',
            full=False,
            observed=T2,
        )
        rows3 = {
            (r['entity_type'], r['drive_id']): r['description']
            for r in self.d.execute('SELECT entity_type, drive_id, description FROM inventory_descriptions')
        }
        self.assertEqual(rows3, {('file', 'f1'): 'Updated file memo'})

        # Changed file omitting description clears stale description; folder description can be added
        self._apply(
            [
                folder('sub', 'Sub', parent='root', modifiedTime=T2, description='Subfolder memo'),
                pdf_item('f1', parent='sub', mt=T2),
            ],
            run='r4',
            full=False,
            observed=T2,
        )
        rows4 = {
            (r['entity_type'], r['drive_id']): r['description']
            for r in self.d.execute('SELECT entity_type, drive_id, description FROM inventory_descriptions')
        }
        self.assertEqual(rows4, {('folder', 'sub'): 'Subfolder memo'})

        # Changed folder omitting description clears stale folder description
        self._apply(
            [folder('sub', 'Sub', parent='root', modifiedTime=T3)],
            run='r5',
            full=False,
            observed=T3,
        )
        self.assertEqual(
            self.d.execute('SELECT count(*) FROM inventory_descriptions').fetchone()[0], 0
        )

        # CHECK and FK constraints reject invalid entity_type / key combinations
        fkey = self.d.execute("SELECT file_key FROM files WHERE drive_file_id='f1'").fetchone()[0]
        with self.assertRaises(sqlite3.IntegrityError):
            self.d.execute(
                '''INSERT INTO inventory_descriptions
                   (entity_type, drive_id, file_key, folder_id, description, source_modified, observed_utc)
                   VALUES('file', 'f1', ?, 'sub', 'both set', ?, ?)''',
                (fkey, T3, T3),
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.d.execute(
                '''INSERT INTO inventory_descriptions
                   (entity_type, drive_id, file_key, folder_id, description, source_modified, observed_utc)
                   VALUES('folder', 'missing_folder', NULL, 'missing_folder', 'bad fk', ?, ?)''',
                (T3, T3),
            )

        self.assertEqual(catalog.verify(self.d, deep=True)['verified'], 'deep')

    def test_derived_keywords_provenance_fk_multimethod_and_deep_verify(self):
        self._apply(
            [
                folder('root', 'Root', modifiedTime=T1, description='Top folder'),
                pdf_item(
                    'f1',
                    mt=T1,
                    md5Checksum=MD5_A,
                    sha1Checksum=SHA1_A,
                    sha256Checksum=SHA256_A,
                    description='File summary',
                ),
            ],
            run='r1',
            full=True,
            observed=T1,
        )
        fkey = self.d.execute("SELECT file_key FROM files WHERE drive_file_id='f1'").fetchone()[0]

        # Ingest a synthetic content record so record_id FK can be verified too
        content_path = self.root / 'body.jsonl'
        content_path.write_text(
            store.dumps(
                dict(
                    drive_file_id='f1',
                    method='pdf-text',
                    modified=T1,
                    scope='1-1',
                    text='Synthetic document text about quarterly budget and archive index.',
                    status='ok',
                )
            )
            + '\n',
            encoding='utf8',
        )
        catalog.import_bodies(self.d, content_path, 'read1', preview=False)
        rec_id = self.d.execute('SELECT record_id FROM content_sources WHERE file_key=?', (fkey,)).fetchone()[0]

        with self.d:
            # Same keyword across multiple methods coexists cleanly
            self.d.execute(
                '''INSERT INTO derived_keywords(file_key, record_id, keyword, method, model, score, created_utc)
                   VALUES(?, ?, 'budget', 'tfidf-v1', '', 0.82, ?)''',
                (fkey, rec_id, T1),
            )
            self.d.execute(
                '''INSERT INTO derived_keywords(file_key, record_id, keyword, method, model, score, created_utc)
                   VALUES(?, ?, 'budget', 'llm-extract-v1', 'synthetic-model-1', 0.95, ?)''',
                (fkey, rec_id, T2),
            )
            # NULL record_id allowed for metadata-only keyword methods
            self.d.execute(
                '''INSERT INTO derived_keywords(file_key, record_id, keyword, method, model, score, created_utc)
                   VALUES(?, NULL, 'archive', 'title-rule-v1', '', 1.0, ?)''',
                (fkey, T2),
            )

        kw_rows = self.d.execute(
            'SELECT keyword, method, model, score, record_id FROM derived_keywords WHERE file_key=? ORDER BY method',
            (fkey,),
        ).fetchall()
        self.assertEqual(len(kw_rows), 3)

        # Reject blank/whitespace-only keyword
        with self.assertRaises(sqlite3.IntegrityError):
            self.d.execute(
                '''INSERT INTO derived_keywords(file_key, record_id, keyword, method, model, score, created_utc)
                   VALUES(?, ?, '   ', 'tfidf-v1', '', 0.1, ?)''',
                (fkey, rec_id, T2),
            )
        # Reject unknown file_key FK
        with self.assertRaises(sqlite3.IntegrityError):
            self.d.execute(
                '''INSERT INTO derived_keywords(file_key, record_id, keyword, method, model, score, created_utc)
                   VALUES(999999, NULL, 'orphan', 'tfidf-v1', '', 0.1, ?)''',
                (T2,),
            )
        # Reject unknown record_id FK
        with self.assertRaises(sqlite3.IntegrityError):
            self.d.execute(
                '''INSERT INTO derived_keywords(file_key, record_id, keyword, method, model, score, created_utc)
                   VALUES(?, 999999, 'orphan_rec', 'tfidf-v1', '', 0.1, ?)''',
                (fkey, T2),
            )

        # Deep verification passes with inventory_hashes, inventory_descriptions, and derived_keywords all populated
        deep = catalog.verify(self.d, deep=True)
        self.assertEqual(deep['verified'], 'deep')
        self.assertEqual(deep['verified_records'], 1)
        cli_res = catalog.main(['--db', str(self.db), 'verify', '--deep'])
        self.assertEqual(cli_res['verified'], 'deep')

    def test_legacy_db_without_extension_tables_auto_migrates(self):
        self.d.execute('DROP TABLE inventory_hashes')
        self.d.execute('DROP TABLE inventory_descriptions')
        self.d.commit()

        prev_res = self._apply(
            [
                folder('root', 'Root', modifiedTime=T1, description='Root desc'),
                pdf_item('f1', md5Checksum=MD5_A, sha256Checksum=SHA256_A, description='File desc'),
            ],
            run='r1',
            full=True,
            observed=T1,
            preview=True,
        )
        self.assertEqual(prev_res['new'], 1)

        res = self._apply(
            [
                folder('root', 'Root', modifiedTime=T1, description='Root desc'),
                pdf_item('f1', md5Checksum=MD5_A, sha256Checksum=SHA256_A, description='File desc'),
            ],
            run='r1',
            full=True,
            observed=T1,
            preview=False,
        )
        self.assertEqual(res['new'], 1)
        h_row = self.d.execute('SELECT md5, sha1, sha256 FROM inventory_hashes').fetchone()
        self.assertEqual((h_row['md5'], h_row['sha1'], h_row['sha256']), (MD5_A, None, SHA256_A))
        d_count = self.d.execute('SELECT count(*) FROM inventory_descriptions').fetchone()[0]
        self.assertEqual(d_count, 2)
        self.assertEqual(catalog.verify(self.d, deep=True)['verified'], 'deep')


if __name__ == '__main__':
    unittest.main()
