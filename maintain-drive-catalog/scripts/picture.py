"""Local OCR only. Retain each recognized variant and its layout, never export the bitmap."""
from __future__ import annotations
from pathlib import Path
import re,sys,os
sys.path.insert(0,str(Path(__file__).resolve().parent/'pdf'))
from extract_pdf import Reader
from PIL import Image,ImageOps,ImageStat

def read_image(path,lang='jpn',engine='cli',tessdata=None):
    if not re.fullmatch('[A-Za-z0-9_+]{1,50}',lang):raise ValueError('Invalid language')
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except ImportError:
        pass
    with Image.open(path) as im:
        if im.width*im.height>85_000_000:raise ValueError('Check pixel count before dedicated image processing')
        info={'original':[im.width,im.height],'format':im.format,'frames':getattr(im,'n_frames',1),'mode':im.mode}
        try:
            ex=im.getexif()
            for k,label in [(271,'make'),(272,'model'),(274,'orientation'),(306,'date'),(305,'software'),(36867,'taken_at')]:
                if k in ex and isinstance(ex[k],(int,str)):info[label]=ex[k]
        except Exception:info['exif_unavailable']=True
        im.draft('L',(1600,1600))
        img=ImageOps.exif_transpose(im)
        img.thumbnail((1600,1600),Image.Resampling.LANCZOS)
        if img.mode in ('RGBA','LA') or img.info.get('transparency') is not None:
            rgba=img.convert('RGBA')
            img=Image.alpha_composite(Image.new('RGBA',rgba.size,'white'),rgba)
        img=img.convert('L')
        if ImageStat.Stat(img.resize((140,140))).median[0]<80:
            img=ImageOps.invert(img);info['inverted']=True
        info['working']=[img.width,img.height]
        attempts=[]
        for mode in [3,11]:
            reader=Reader(engine=engine,lang=lang,tessdata=tessdata,psm=mode)
            try:
                t,c,layout=reader(img)
                attempts.append(dict(text=t,score=c,layout=layout,psm=mode))
                if c>=45 or len(t)>=65 or max(img.size)<500:break
            finally:reader.close()
    best=max(attempts,key=lambda a:(bool(a['text'].strip()),a['score'],len(a['text'])))
    attempts.remove(best)
    state='partial' if info['frames']>1 else ('ok' if best['text'].strip() else 'empty')
    if not best['text'].strip():scope='文字を認識できず。画像が空白かは不明'
    elif info['frames']>1:scope='先頭フレームの自動OCR'
    else:scope='画像の自動OCR。認識は推定'
    return dict(text=best['text'],method='image-ocr',status=state,error='',scope=scope,
                ocr_confidence=best['score'],extra={'image':info,'local_layout':best['layout'],
                'psm':best['psm'],'ocr_engine':'Tesseract-'+engine+'-'+lang,'alternates':attempts})
