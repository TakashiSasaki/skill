"""Offline synthetic tests. No Drive account, credentials or private documents needed."""
import os,sqlite3,sys,tempfile,unittest,json,io,zipfile
from pathlib import Path
from unittest.mock import patch
LIB=Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0,str(LIB))
import catalog,inventory as inv,body_store as s,local_fields as lf,evidence,prepare,seal
from text_formats import parse_bytes,archive

T='2024-01-01T01:02:03.000Z'
T2='2024-01-02T01:02:03Z'
def folder(ident='r',name='Root',parent=None):
    return dict(id=ident,name=name,mimeType=inv.FOLDER,parents=[parent] if parent else [])
def doc(ident='x',title='無題',parent='b',mt=T):
    return dict(id=ident,name=title,parents=[parent],mimeType='application/vnd.google-apps.document',
                modifiedTime=mt,createdTime=T,shared=True,size='42',providerExtra={'a':100})
def reading(k='x',text='ご提示いただいた動画の要約です。動画の概要、タイムライン',modified=T,state='ok'):
    return dict(drive_file_id=k,method='google-docs',modified=modified,scope='テスト文書の段落',text=text,
                source_text='未加工の文字列\n🌱',status=state,raw={'documentId':k,'paragraphs':[]})


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.db=self.root/'local.sqlite3'
        inv.create(self.db)
        self.d=s.connect(self.db);self.addCleanup(self.d.close)
        self.objects=[doc(),folder('b','子','a'),folder(),folder('a','親','r'),
           dict(id='shortcut',title='別名',mime_type=inv.SHORTCUT,parent_ids=['r'],
                shortcutDetails={'targetId':'target-out-of-scope'})]
        self.seq=0
    def next(self):
        self.seq+=1;return self.root/f'batch-{self.seq}.jsonl'
    def manifest(self,items=None,full=True,t=T):
        path=self.next()
        inv.write_manifest(path,items if items is not None else self.objects,'r',full,t)
        return path
    def scan(self,items=None,full=True,run='one',t=T):
        return inv.apply_inventory(self.d,run,self.manifest(items,full,t),full=full,preview=False)
    def content(self,*items,preview=False):
        path=self.next();path.write_text(''.join(s.dumps(v)+'\n' for v in items),encoding='utf8')
        return catalog.import_bodies(self.d,path,'read1',preview=preview)
    def scalar(self,sql):
        return self.d.execute(sql).fetchone()[0]
    def test_inventory_minimum_and_retry(self):
        f=self.manifest()
        self.assertEqual(inv.apply_inventory(self.d,'test',f,full=True)['new'],1)
        self.assertEqual(self.scalar('SELECT count(*) FROM files'),0)
        inv.apply_inventory(self.d,'test',f,full=True,preview=False)
        self.assertEqual(inv.apply_inventory(self.d,'test',f,full=True,preview=False)['already_applied'],1)
        self.assertEqual(self.scalar('SELECT count(*) FROM shortcuts'),1)
        self.assertEqual(self.scalar('SELECT count(*) FROM files'),1)
        self.assertEqual(self.scalar('SELECT path FROM files'),'マイドライブ / 親 / 子')
        self.assertEqual(self.scalar('SELECT shared FROM files'),1)
        self.assertEqual(json.loads(self.scalar("SELECT payload FROM drive_events WHERE entity='file'"))['providerExtra']['a'],100)
        out=self.next()
        self.assertEqual(catalog.plan(self.d,out)['rows'],1)
        self.assertEqual(json.loads(out.read_text(encoding='utf8'))['drive_file_id'],'x')
        self.assertTrue(catalog.verify(self.d,True))
    def test_invalid_partial_cannot_remove(self):
        self.scan();self.content(reading())
        f=self.manifest([folder()],False)
        with self.assertRaises(ValueError):inv.apply_inventory(self.d,'two',f,full=True,preview=False)
        inv.apply_inventory(self.d,'two',f,preview=False)
        self.assertEqual(self.scalar('SELECT availability FROM inventory_status'),'listed')
        self.assertEqual(self.scan([folder()],run='three')['not_seen'],1)
        self.assertEqual(self.scalar('SELECT availability FROM inventory_status'),'not_seen')
        self.assertEqual(self.scalar('SELECT count(*) FROM content_records'),1)
        self.assertEqual(self.scalar('SELECT count(*) FROM files'),1)
        self.assertEqual(self.scan(run='four')['unchanged'],1)
        self.assertEqual(self.scalar('SELECT availability FROM inventory_status'),'listed')
    def test_tamper_and_cycle_and_scope_guards(self):
        self.scan();f=self.manifest()
        f.write_bytes(f.read_bytes().replace(b'Root',b'Gone'))
        with self.assertRaises(ValueError):inv.apply_inventory(self.d,'two',f,full=True,preview=False)
        for invalid in [[folder('a','bad','b')],[doc(parent='unknown')],[folder('different')],[doc(),doc()]]:
            with self.assertRaises(ValueError):self.scan(invalid,full=False,run='invalid')
        with self.assertRaises(ValueError):self.manifest([dict(doc(),access_token='fake')])
        self.assertEqual(self.scalar('SELECT count(*) FROM files'),1)
        self.assertTrue(catalog.verify(self.d,True))
    def test_raw_unicode_chunking_idempotent(self):
        self.scan()
        a=reading(text=('テスト📝'*8201)+'\n\n終端\u0000')
        a['extra']={'grid':[[1,'=1+1','\n']], 'blank':None}
        self.content(a,preview=True)
        self.assertEqual(self.scalar('SELECT count(*) FROM content_records'),0)
        self.assertEqual(self.content(a),{'added':1})
        self.assertEqual(self.content(a),{'same':1})
        rec=self.scalar('SELECT record_id FROM content_sources')
        self.assertEqual(''.join(s.read_parts(self.d,rec)),a['text'])
        self.assertEqual(''.join(s.read_parts(self.d,rec,'source')),a['source_text'])
        self.assertEqual(''.join(s.read_parts(self.d,rec,'body',32766,12)),a['text'][32766:32778])
        self.assertEqual(json.loads(''.join(s.read_parts(self.d,rec,'details')))['extra'],a['extra'])
        self.assertEqual(self.scalar('SELECT body FROM document_text'),a['text'])
        x=self.next();catalog.inspect_stream(self.d,x,rec,'body')
        self.assertEqual(x.read_bytes(),a['text'].encode())
        self.assertEqual(catalog.verify(self.d,True)['verified_records'],1)
        self.d.execute("UPDATE body_blocks SET body='tampered' WHERE block_id=1")
        with self.assertRaises(ValueError):catalog.verify(self.d,True)
        self.d.rollback()
    def test_rollback_bad_id_and_preserve_history(self):
        self.scan()
        with self.assertRaises(ValueError):self.content(reading(),reading('unknown'))
        self.assertEqual(self.scalar('SELECT count(*) FROM content_records'),0)
        with self.assertRaises(ValueError):self.content(dict(reading(),key=9999))
        with self.assertRaises(ValueError):self.content(dict(reading(),metadata={'download_url':'private'}))
        self.content(reading())
        rec=self.scalar('SELECT record_id FROM content_sources')
        self.content(reading(text='別版',modified=T2))
        self.content(reading(text='',state='error'))
        self.content(reading(text='短',state='partial'))
        self.assertEqual(self.scalar('SELECT count(*) FROM content_records'),4)
        self.assertEqual(self.scalar('SELECT record_id FROM content_sources'),rec)
        self.assertTrue(catalog.verify(self.d,True))
    def test_parent_change_rename_and_new_version(self):
        self.scan();self.content(reading())
        self.scan([folder('a','名称変更','r')],False,'second')
        self.assertIn('名称変更',self.scalar('SELECT path FROM files'))
        self.assertIn('名称変更',self.scalar('SELECT search_text FROM current'))
        self.scan([doc(title='改名後')],False,'3')
        self.assertEqual(self.scalar('SELECT count(*) FROM content_sources'),1)
        self.assertEqual(self.scalar('SELECT state FROM content_queue'),'ok')
        self.assertEqual(self.scan([doc(mt=T2)],False,'4',T2)['changed'],1)
        self.assertEqual(self.scalar('SELECT state FROM content_queue'),'refresh')
        self.assertEqual(self.scalar('SELECT count(*) FROM content_sources'),0)
        self.assertEqual(self.scalar('SELECT count(*) FROM content_records'),1)
        self.content(reading(modified=T2,text='新しい本文'))
        self.assertEqual(self.scalar('SELECT count(*) FROM content_records'),2)
        self.assertEqual(self.scalar('SELECT body FROM document_text'),'新しい本文')
        self.assertTrue(catalog.verify(self.d,True))
    def test_classification_and_protect_user(self):
        self.scan();self.content(reading())
        self.assertEqual(evidence.assess(self.d,'suggest')['assessed'],1)
        self.assertEqual(self.scalar('SELECT count(*) FROM classification_log'),0)
        self.assertEqual(evidence.assess(self.d,'suggest',False)['assessed'],1)
        self.assertEqual(evidence.assess(self.d,'suggest',False)['assessed'],0)
        self.assertEqual(self.scalar('SELECT status FROM current'),'本文候補')
        self.assertEqual(self.scalar('SELECT kind FROM active_kinds'),'clip01')
        self.assertEqual(self.scalar('SELECT count(*) FROM file_kinds'),0)
        self.assertEqual(catalog.sample(self.d,'random','A',100,'seed')['drawn'],1)
        k=self.scalar('SELECT file_key FROM files')
        data=json.loads(self.scalar('SELECT data FROM new_baselines'))
        data.update(note='本人が追記',reviewed=True)
        with self.d:
            self.d.execute('INSERT INTO revisions VALUES(?,1,?,?)',(k,s.dumps(data),T))
            self.d.execute("UPDATE current SET revision=1,status='本人確認済み',data=?",(s.dumps(data),))
        self.scan([doc(mt=T2)],False,'after',T2)
        self.content(reading(modified=T2,text='議事録\n出席者1\n議題'))
        evidence.assess(self.d,'more',False)
        self.assertEqual(self.scalar('SELECT status FROM current'),'本人確認済み')
        self.assertEqual(self.scalar('SELECT kind FROM active_kinds'),'clip01')
        self.assertEqual(self.scalar('SELECT action FROM classification_latest'),'本人編集を保護')
        self.assertEqual(self.scalar('SELECT count(*) FROM revisions'),1)
        self.assertTrue(catalog.verify(self.d,True))
    def test_copy_and_reopen(self):
        self.scan();self.content(reading())
        bak=self.root/'copy'
        catalog.copy_db(self.db,bak)
        with self.assertRaises(FileExistsError):catalog.copy_db(self.db,bak)
        with self.assertRaises(FileExistsError):inv.create(bak)
        d=s.connect(bak,True);self.addCleanup(d.close)
        self.assertEqual(catalog.verify(d,True)['with_text'],1)
    def test_seal_after_empty_page(self):
        p=self.next();out=self.next()
        packets=[dict(packet='root',root_id='r',item=folder())]
        for idx,rows in enumerate([[],[doc(parent='r')]],1):
            packets.append(dict(packet='folder',root_id='r',folder_id='r',attempt='a',page=idx,last=idx==2,payload=dict(files=rows)))
        packets.append(dict(packet='checkpoint',root_id='r',complete=True,remaining=0,processed=1,observed_at=T))
        p.write_text(''.join(s.dumps(x)+'\n' for x in packets),encoding='utf-8')
        self.assertEqual(seal.seal(p,out)['pages'],2)
        inv.apply_inventory(self.d,'test',out,full=True,preview=False)
        self.assertEqual(self.scalar('SELECT count(*) FROM files'),1)
        p.write_text(''.join(s.dumps(x)+'\n' for x in packets[:-2]),encoding='utf-8')
        with self.assertRaises(ValueError):seal.seal(p,self.next())
    def test_blind_review_and_population_proof(self):
        self.scan();self.content(reading())
        evidence.assess(self.d,'rules1',False)
        sample=catalog.sample(self.d,'r1','b1',10,'seed2')
        out=self.next()
        self.assertEqual(catalog.blind(self.d,'r1','b1',out),{'pending':1})
        row=json.loads(out.read_text(encoding='utf8'))
        self.assertNotIn('title',row);self.assertNotIn('action',row)
        a={k:row[k] for k in ('i','k','r')}
        a.update(kinds=['clip01'],note='独立点検')
        source=self.next();source.write_text(s.dumps(a),encoding='utf8')
        self.assertEqual(catalog.review(self.d,'r1','b1',source)['counts'],{'完全一致':1})
        self.assertEqual(self.scalar('select checked from audit_protocol'),0)
        catalog.review(self.d,'r1','b1',source,True)
        self.assertEqual(catalog.verify(self.d,True)['verified_draws'],1)
        source.write_text(s.dumps(dict(a,kinds=[])),encoding='utf8')
        with self.assertRaises(ValueError):catalog.review(self.d,'r1','b1',source,True)
        self.d.execute("update audit_population set selection_hash='different'")
        with self.assertRaises(ValueError):catalog.verify_draws(self.d)
    def test_ambiguous_and_independent_signals(self):
        self.scan()
        self.content(reading(text='記事の要約\nこの記事の内容についての要点と概要'))
        evidence.assess(self.d,'verify1',False)
        self.assertEqual(self.scalar('select action from classification_latest'),'要照合')
        self.assertEqual(self.scalar('select count(*) from active_kinds'),0)
        self.content(reading())
        with self.d:
            self.d.execute("""insert into review_samples(run_id,batch,file_key,record_id,draw_order,population,seed,before_json,after_json)
                select 'verify1','judge',file_key,record_id,1,1,'sample','{}',? from content_sources""",(s.dumps(dict(independent=['log01'])),))
        evidence.assess(self.d,'verify2',False)
        self.assertEqual(self.scalar('select action from classification_latest'),'要照合')
        self.assertEqual(self.scalar('select count(*) from active_kinds'),0)
        self.assertTrue(catalog.verify(self.d,True))
    def test_revalidate_after_metadata(self):
        self.scan();item=reading(text='新しい原稿',modified=T2)
        self.assertEqual(self.content(item),{'held':1})
        self.assertEqual(self.scalar('select count(*) from content_sources'),0)
        self.scan([dict(doc(mt=T2)),*self.objects[1:]],run='next1',t=T2)
        self.assertEqual(self.content(item),{'added':1})
        self.assertEqual(self.content(item),{'same':1})
        self.assertEqual(self.scalar('select count(*) from content_sources'),1)
        self.assertEqual(self.scalar('select count(*) from content_records'),2)
        self.assertTrue(catalog.verify(self.d,True))
    def test_search_index(self):
        import body_index as idx
        self.scan()
        t=('段'*32767)+'境界を確認😀\nＡＢＣ 住所と地図\n'+('甲'*70)
        self.content(reading(text=t))
        for _ in range(2):
            for text in ('住所','ABC','Ａｂｃ 確認😀','境界'):
                hits=idx.find(self.d,idx.query_words(text))
                self.assertEqual(len(hits),1)
                if text=='境界':self.assertEqual(next(iter(hits.values()))['start'],32767)
            self.assertFalse(idx.find(self.d,('該当なし',)))
            idx.build(self.d,step=1)
            self.assertEqual(idx.verify(self.d),{'pending':0,'indexed':1})
        self.content(reading(text='差し替え原稿'))
        self.assertEqual(idx.verify(self.d)['pending'],1)
        self.assertEqual(len(idx.find(self.d,('原稿',))),1)
        self.assertFalse(idx.find(self.d,('住所',)))
        idx.build(self.d)
        self.assertTrue(catalog.verify(self.d,True))
        for word in ('語','abc x','aa bb cc dd ee ff gg','a'*81):
            with self.assertRaises(ValueError):idx.query_words(word)
    def test_static_technical(self):
        src=b'%!PS\n%%Title: Title\n(Visible) show\n'
        p=self.next();p.write_bytes(src)
        result=prepare.extract_file(p,dict(doc(title='test.eps'),size=str(len(src)),mimeType='application/postscript'))
        self.assertEqual(result['status'],'partial')
        self.assertIn('Visible',result['text'])
    def test_safe_local_text_archive_and_formulas(self):
        raw='<h1>表題</h1><p>本文</p><script>never()</script>'
        result=parse_bytes(raw.encode(),'html')
        self.assertNotIn('never',result['text'])
        self.assertEqual(result['source_text'],raw)
        csv='項目,値\r\n試験,=1+1\r\n'.encode('cp932')
        f=self.next();f.write_bytes(csv)
        obj=prepare.extract_file(f,dict(doc(title='data.csv'),size=str(len(csv)),mimeType='text/csv'))
        self.assertEqual(obj['text'],csv.decode('cp932'))
        self.assertEqual(obj['extra']['row_count'],2)
        a=io.BytesIO()
        with zipfile.ZipFile(a,'w') as z:
            z.writestr('notebook.txt','本文')
            z.writestr('images/one.png',b'fake')
            z.writestr('../../unsafe.txt','never extracted to disk')
        data=archive(a.getvalue())
        self.assertEqual(len(data['extra']['members']),3)
        self.assertIn('本文',data['text'])
        self.assertFalse((self.root/'unsafe.txt').exists())


if __name__=='__main__':unittest.main()
