"""Prepare a new photo folder before building its HTML gallery.
Install Pillow and pillow-heif, then run python .github/ami_gallery.py FOLDER.
Keep originals. Review optimized/ at full size for text legibility.
Aim for a 150–200 KB average, allowing larger detail photos.
"""
from pathlib import Path
from PIL import Image, ImageOps
import io, tempfile, re
import pillow_heif
pillow_heif.register_heif_opener()
import sys
root=Path(sys.argv[1]).resolve()
assert root.is_dir()
dest=root/'optimized'
dest.mkdir(exist_ok=False)
files=[p for p in root.iterdir() if p.is_file()]
photos=[p for p in files if p.suffix.lower() in ('.jpg','.jpeg','.heic')]

before=sum(p.stat().st_size for p in photos)

total=changed=0
for p in photos:
    out=dest/p.with_suffix('.jpg').name
    if out.exists(): out=dest/(p.name+'.jpg')
    assert not out.exists()
    size=p.stat().st_size
    heic=p.suffix.lower()=='.heic'
    if not heic and size<=215000:
        out.write_bytes(p.read_bytes())
        total+=size
        continue
    with tempfile.TemporaryDirectory() as tmp:
        src=p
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
    else:
        out.write_bytes(p.read_bytes())
    total+=out.stat().st_size
print('Photo count, original bytes, optimized bytes, changes:',len(photos),before,total,changed)
