from pathlib import Path
from PIL import Image, ImageOps
import io, subprocess, tempfile, urllib.parse, re
import pillow_heif
pillow_heif.register_heif_opener()
files=[Path(x) for x in subprocess.check_output(['git','ls-files','-z']).decode().split('\0') if x]
photos=[p for p in files if p.suffix.lower() in ('.jpg','.jpeg','.heic')]
docs=[p for p in files if p.suffix.lower() in ('.docx','.doc')]
before=sum(p.stat().st_size for p in photos)
converted={}
total=changed=0
for p in photos:
    size=p.stat().st_size
    heic=p.suffix.lower()=='.heic'
    if not heic and size<=215000:
        total+=size
        continue
    out=p
    with tempfile.TemporaryDirectory() as tmp:
        src=p
        if heic:
            out=p.with_suffix('.jpg')
            if out.exists(): out=p.with_suffix('.converted.jpg')
            assert not out.exists()
            print('HEIC',p,size,p.read_bytes()[:25])
            try:
                with Image.open(p) as test: test.load()
            except Exception as e:
                print('HEIC ERROR',e)
                if p.with_suffix('.jpg').is_file():
                    with Image.open(p.with_suffix('.jpg')) as test: test.load()
                    converted[p.name]=p.with_suffix('.jpg').name
                    p.unlink()
                    continue
                raise
        with Image.open(src) as im:
            pic=ImageOps.exif_transpose(im).convert('RGB')
    detail=bool(re.search('copyright|signature|isbn|title.page|publication',p.name,re.I))
    target=270000 if detail else 185000
    best=None
    for edge in ([2400,2100,1800] if detail else [2100,1800,1600]):
        frame=pic.copy()
        frame.thumbnail((edge,edge),Image.Resampling.LANCZOS)
        for q in (88,83,78,73):
            buf=io.BytesIO()
            frame.save(buf,'JPEG',quality=q,optimize=True)
            best=buf.getvalue()
            if len(best)<=target: break
        if len(best)<=target: break
    if heic or len(best)<size:
        with Image.open(io.BytesIO(best)) as check:
            check.load()
            assert check.size==frame.size
        out.write_bytes(best)
        changed+=1
        if heic:
            converted[p.name]=out.name
            p.unlink()
    total+=out.stat().st_size
for p in files:
    if p.suffix.lower() in ('.html','.htm','.md','.csv','.js','.css','.json','.txt'):
        data=p.read_bytes()
        new=data
        for old,repl in converted.items():
            new=re.sub(re.escape(old.encode()),repl.encode(),new,flags=re.I)
        if new!=data: p.write_bytes(new)
        if re.search(rb'\.docx?\b',new,re.I): print('REVIEW',p)
for p in docs: p.unlink()
print('AMI SUMMARY',len(photos),before,total,changed,converted,len(docs))
