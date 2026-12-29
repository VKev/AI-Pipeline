"""Validate an inspected VFX sequence and put it into the shared pipeline page.

  render.py INPUT_DIR MANIFEST.json         write the BBox step of INPUT_DIR/.output/vfx-pipeline-visualization.html
  render.py INPUT_DIR MANIFEST.json --quality 92   long video: keep the pictures as WebP, a page of 200 frames is a tenth as heavy
  render.py INPUT_DIR MANIFEST.json --plan  recover the manifest of the current page into a new file
"""
import argparse, base64, io, json, re, sys
from pathlib import Path
from PIL import Image, ImageOps
from families import check_families, doubts

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'vfx-pipeline-visualization' / 'scripts'))
try:
    from book import Book
except ImportError:
    sys.exit('The skill vfx-pipeline-visualization must sit next to vfx-bbox: every VFX skill writes into its page.')

def check(value, message):
    if not value:
        raise ValueError(message)

def nonempty(value):
    return isinstance(value,str) and bool(value.strip())

def build(folder, data, quality=0):
    folder=folder.resolve()
    files=data['files']
    check(isinstance(files,list) and files and all(nonempty(f) for f in files),'Provide frame filenames')
    check(nonempty(data['title']) and isinstance(data.get('notes',''),str),'Invalid title or notes')
    images=[]
    paths=set()
    for file in files:
        path=(folder/file).resolve()
        check(not Path(file).is_absolute() and folder in path.parents and path not in paths, f'Invalid or repeated source {file}')
        paths.add(path)
        with Image.open(path) as im:
            check(im.format in ('PNG','JPEG','WEBP','GIF','BMP') and not getattr(im,'is_animated',False),f'Expected a still image {file}')
            w,h=im.size
            if im.getexif().get(274,1) in (5,6,7,8):w,h=h,w
            mime=Image.MIME[im.format]
            im.load()
            raw=path.read_bytes()
            if quality:
                buf=io.BytesIO(); ImageOps.exif_transpose(im).convert('RGB').save(buf,'WEBP',quality=quality,method=4)
                if buf.tell()<len(raw):raw,mime=buf.getvalue(),'image/webp'
        images.append(dict(w=w,h=h,src='data:'+mime+';base64,'+base64.b64encode(raw).decode('ascii')))
    ids=set()
    counts=[0]*len(files)
    seen=set()
    check(isinstance(data['tracks'],list),'Invalid tracks')
    for t in data['tracks']:
        key=t['id']
        check(nonempty(key) and re.fullmatch(r'[A-Za-z0-9_-]{1,12}',key) and key.lower() not in ids,f'Invalid or duplicate ID {key}')
        ids.add(key.lower())
        check(nonempty(t['type']) and nonempty(t['name']),f'Invalid description {key}')
        boxes=t['boxes']
        check(isinstance(boxes,list) and len(boxes)==len(files) and any(boxes),f'Frame count or empty track {key}')
        for i,box in enumerate(boxes):
            if box is None:continue
            msg=f'{key} in {files[i]} — invalid box {box}'
            check(isinstance(box,list) and len(box) in (4,5) and all(type(x)==int for x in box[:4]),msg)
            x,y,w,h=box[:4]
            check(x>=0 and y>=0 and w>0 and h>0 and x+w<=images[i]['w'] and y+h<=images[i]['h'],msg)
            check(len(box)==4 or nonempty(box[4]),msg)
            geom=(i,t['type'],x,y,w,h)
            check(geom not in seen,f'Duplicate box {key} in {files[i]}')
            seen.add(geom)
            counts[i]+=1
    # optional: "in" names the track a detail is painted inside of, "look" says how it is drawn, "solid" marks one plain shape
    for t in data['tracks']:
        check('look' not in t or isinstance(t['look'],str),f"Invalid look {t['id']}")
        inside=t.get('in')
        check(inside is None or (nonempty(inside) and inside!=t['id'] and inside.lower() in ids),f"{t['id']}: unknown container {inside}")
    for s in data.get('skip',[]):
        check(type(s.get('image'))==int and 1<=s['image']<=len(files) and nonempty(s.get('why')) and isinstance(s.get('box'),list) and len(s['box'])==4,f'Invalid skip entry {s}')
    loose,_=check_families(data)
    data['images']=images
    json.dumps(data,allow_nan=False)
    book=Book(folder)
    book.put('bbox',data)
    print('IDs',len(ids),'boxes',counts,'details inside a container',sum('in' in t for t in data['tracks']),'dismissed spots',len(data.get('skip',[])),'families',len(data.get('families',[])))
    if loose: print('strokes without a family',len(loose),', '.join(loose[:30]),'| see references/families.md')
    for q in doubts(data,(images[0]['w'],images[0]['h'])): print('LOOK',*q,sep=' | ')
    if not quality and len(files)>60:print(f'NOTE {len(files)} pictures at full weight. --quality 92 makes the page about ten times lighter')
    book.save()

if __name__=='__main__':
    try:  # the command, its output and its pictures appear on the shared page (journal.py of vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__, 1)
    except ImportError:
        pass
    for stream in (sys.stdout,sys.stderr):stream.reconfigure(encoding='utf-8')
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('folder',type=Path)
    p.add_argument('manifest',type=Path)
    p.add_argument('--quality',type=int,default=0,help='0 keeps the exact files. 90..95 for a video of more than about 60 frames: later steps measure on these pictures, so not lower')
    p.add_argument('--plan',action='store_true',help='write the manifest of the current page to MANIFEST.json')
    args=p.parse_args()
    if args.quality and not 85<=args.quality<=100:p.error('--quality is 85..100')
    try:
        if args.plan:
            check(not args.manifest.exists(),f'{args.manifest} exists. Choose another name.')
            data=Book(args.folder).need('bbox')
            args.manifest.write_text(json.dumps({k:v for k,v in data.items() if k!='images'},ensure_ascii=False,indent=1),'utf-8')
            print(args.manifest)
        else:
            build(args.folder,json.loads(args.manifest.read_text('utf-8-sig')),args.quality)
    except (ValueError,KeyError) as e:sys.exit(f'error: {e}')
