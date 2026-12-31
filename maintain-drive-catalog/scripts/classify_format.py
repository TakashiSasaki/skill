from __future__ import annotations
import re
def fmt(e,m):
    m=(m or '').lower()
    def raw(e):
        if m in ('application/xml-dtd','application/xsqlite-3'):return 'data'
        if m in ('application/postscript','application/x-shockwave-flash'):return 'other'
        if m in ('application/x-perl','text/x-dsrc'):return 'code'
        if m=='application/vnd.google-apps.folder':return 'folder'
        if m=='application/vnd.google-apps.shortcut':return 'link'
        if m=='application/vnd.google-apps.document':return 'doc'
        if m=='application/vnd.google-apps.spreadsheet':return 'sheet'
        if m=='application/vnd.google-apps.presentation':return 'slide'
        if m.startswith(('application/vnd.google-apps.','application/vnd.google-makersuite.')):return 'otherg'
        if m=='application/pdf' or e=='pdf':return 'pdf'
        if e in ('csv','tsv') or m in ('text/csv','text/tab-separated-values'):return 'data'
        if e in ('doc','docx','docm','dot','dotx','dotm') or re.search(r'msword|officedocument\.wordprocessingml|vnd\.ms-word',m):return 'word'
        if e in ('xls','xlsx','xlsm','xlsb','xlt','xltx','xltm','xlam') or re.search(r'ms-excel|officedocument\.spreadsheetml',m):return 'excel'
        if e in ('ppt','pptx','pptm','pps','ppsx','ppsm','pot','potx','potm') or re.search(r'ms-powerpoint|officedocument\.presentationml',m):return 'ppt'
        if e in ('gguf','safetensors','onnx','tflite','ggml','ckpt','ggufpart'):return 'model'
        if e in 'apk aab jar war exe dll so dylib deb ipa msi dmg com a o obj pyd pyc pyo class dex pdb lib vxd sys aar cab'.split() or re.search(r'android\.package-archive|x-dosexec|x-msdos-program|x-python-code|x-sharedlib|x-executable',m):return 'app'
        if e in '7z rar gz bz2 bzip2 tar tgz tbz xz lz lzh lzma lz4 lha zst txz wim cbr taz'.split() or re.search(r'x-(7z-compressed|rar|tar|gz|bz|lz|bzip|xz)|application/(gzip|zstd|vnd.rar)',m):return 'arch'
        if e in ('zip','zipx') or m in ('application/zip','application/x-zip','application/x-zip-compressed','application/zip-compressed','multipart/x-zip'):return 'zip'
        if m.startswith('image/') or e in 'jpg jpeg jpe gif png bmp tif tiff webp heif heic avif svg svgz ico dng cr2 orf arw psd nef jfif'.split():return 'image'
        if m.startswith('video/') or e in 'mp4 mov m4v mpeg mpg avi webm flv mts m2ts mkv 3gp 3gpp vob'.split():return 'video'
        if m.startswith('audio/') or e in 'mp3 wav aac flac ogg m4a oga opus mid midi wma amr aiff aif'.split():return 'audio'
        if e in 'json jsonl ndjson csv tsv parquet xlsxml xml sql sqlite db sqlite2 sqlite3 db3 h5 hdf5 xlsdb npz npy conf cfg ini yml yaml toml plist log dat kml gpx vcf properties dmp rdf xsd pkl pickle bak prefs mtl reg'.split() or re.search(r'(/|[+.-])(sqlite|json|ndjson|csv|xml|yaml|x-yaml|sql|vcard|calendar|x-plist)(;|$)',m):return 'data'
        if e in 'py pyw java js jsx ts tsx css html htm h c cc cpp cs hpp sh ps1 bash bat cmd go rs php pl r rb m mm tex latex ipynb scss vue scala dart swift kt kts gradle lua asm s pas vb f for f90 v tcl coffee jsp asp aspx vbs bashrc sty bib cls php3 inc make mk cmake xsl xsd dtd as groovy'.split() or re.search(r'javascript|ecmascript|text/(html|css|x-python|x-c|x-java)|x-sh|x-tex|colaboratory|x-ipynb',m):return 'code'
        if e in 'txt md markdown rst rtf epub mobi azw azw3 chm eml msg odt ods odp'.split() or m.startswith('text/') or re.search(r'message/rfc822|application/(rtf|epub|postscript)|opendocument\.',m):return 'text'
        return 'other'
    x=raw('')
    if x in ('folder','link','doc','slide','sheet','otherg','word','ppt','excel','pdf','zip','arch','image','video','audio','app'):return x
    if re.search(r'google\.colaboratory|text/html|message/rfc822|application/postscript',m):return x
    y=raw(e)
    if m not in ('','binary/octet-stream','application/binary','application/x-binary','application/octet-stream','application/unknown','application/x-unknown','unknown/unknown') and y in ('pdf','word','excel','ppt','image','audio','video','zip','arch','model') and x!=y:
        if y=='arch' and re.search('rar|lha|lzma|bzip2',m):return y
        return x
    return y
