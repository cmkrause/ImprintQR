"""Generate paired fixtures. Put selection 0.7 on PYTHONPATH as imprint07."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import csv, hashlib, sys
import qrcode
import imprint07
from imprintqr import core as c

root = Path(__file__).resolve().parent
sample = root/'sample.csv'
assert __debug__ and hashlib.sha256(sample.read_bytes()).hexdigest()=='79e7e173d17ab5e045536ec07297fad30b72cce0cfd020609e55301f0a33f13f'
assert c.ALGORITHM_VERSION=='0.8' and imprint07.core.ALGORITHM_VERSION=='0.7'

def generate(lib, data, opts):
    try:
        return lib.generate(data,**opts)
    except (lib.CapacityError,lib.GenerationError):
        return None

def source(q):
    if not q.diagnostics.encoding_recovered:
        return c._encode(q.data,q.version,q.error_correction,q.mask,q.encoding)
    imp=q.imprint
    overlay=c._make_text_overlay(tuple(c._text_bitmap(t) for t in imp.text),imp.colors,imp.background)
    for parts in c.alternatives(q.data,q.version):
        try:
            for m,raw in enumerate(c._segments(parts,q.version,q.error_correction)):
                if m==q.mask and tuple(map(tuple,c._candidate_matrix(raw,overlay)))==q.matrix:
                    return raw
        except c.DataOverflowError:
            continue
    raise AssertionError('No matching source')

def render(task):
    folder,r=task
    data=r['url']
    opts=dict(imprint=r['label'],colors=r['color'],background=r['style'],max_version=int(r['cap']))
    old=generate(imprint07,data,opts)
    q=generate(c,data,opts)
    normal=qrcode.QRCode(box_size=4,border=4)
    normal.add_data(data)
    normal.make(fit=True)
    images={'N':normal.make_image().convert('RGB')}
    if old:
        assert q and old.matrix==q.matrix and not q.diagnostics.encoding_recovered, r['id']
    status='retained' if old else 'recovered' if q else 'rejected'
    fields=['']*5
    if q:
        assert (q.module_count+8)*4<=int(r['width']) and q.diagnostics.minimum_reserve>=1
        images['I']=c._render(q.matrix,4,4)
        images['M']=c._render(c._candidate_matrix(source(q),None),4,4)
        fields=[q.version,q.error_correction,q.mask,q.diagnostics.minimum_reserve,hashlib.sha256(images['I'].tobytes()).hexdigest()]
        if not old:
            assert q.diagnostics.encoding_recovered
            with TemporaryDirectory() as tmp:
                for fmt in ('png','svg'):
                    path=Path(tmp)/('image.'+fmt)
                    q.save(path)
                    assert c.load(path).matrix==q.matrix
    lines=[]
    for arm,im in images.items():
        for tag,img in [('up',im),('half',im.rotate(180))]:
            name=f"{r['id']}-{arm}-{tag}.png"
            img.save(folder/name)
            lines.append(f'{name}\t{data}\n')
    return [r['id'],status,normal.version,*fields],''.join(lines)

if __name__=='__main__':
    folder=Path(sys.argv[1])
    folder.mkdir(parents=True,exist_ok=True)
    rows=list(csv.DictReader(sample.open()))
    assert len(rows)==600
    with ProcessPoolExecutor(4) as pool, open('generation.csv','w') as f, (folder/'cases.tsv').open('w') as cases:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('id status normal version ec mask reserve rgb4'.split())
        for row,lines in pool.map(render,[(folder,r) for r in rows]):
            w.writerow(row)
            cases.write(lines)
