from pathlib import Path
import subprocess, io, re
from PIL import Image, ImageChops, ImageStat
files=[Path(x) for x in subprocess.check_output(['git','ls-files','-z']).decode().split('\0') if x]
assert not any(p.suffix.lower() in ('.doc','.docx','.heic') for p in files)
for p in files:
    if p.name.endswith('.converted.jpg'):
        orig=p.with_name(p.name.replace('.converted.jpg','.jpg'))
        with Image.open(orig) as a, Image.open(p) as b:
            err=max(ImageStat.Stat(ImageChops.difference(a.convert('RGB').resize((64,64)),b.convert('RGB').resize((64,64)))).rms)
        print('AMI comparison',p,err)
        if err<6 and not any(p.name.encode() in h.read_bytes() for h in files if h.suffix.lower() in ('.html','.csv','.js','.md','.txt','.json')):
            p.unlink()
imgs=[p for p in files if p.suffix.lower() in ('.jpg','.jpeg') and p.exists()]
for p in imgs:
    with Image.open(p) as im: im.load()
print('AMI SUMMARY',len(imgs),sum(p.stat().st_size for p in imgs),sum(p.stat().st_size>400000 for p in imgs),sum(p.stat().st_size for p in files if p.exists() and '.github' not in p.parts))
