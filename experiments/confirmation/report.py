"""Analyze the frozen confirmation archive. Run from any working directory."""
import csv
from pathlib import Path
import numpy as np
from scipy.stats import binomtest, fisher_exact, t, ttest_1samp

root = Path(__file__).resolve().parent
readers = 'cpp zbar opencv aruco wechat java jsqr zxingjs nuintun qr reader quirc'.split()


def read(name):
    with (root / name).open() as f:
        rows = list(csv.DictReader(f))
    assert [int(r['id']) for r in rows] == list(range(1000))
    return rows


def save(name, header, rows):
    with (root / (name+'.csv')).open('w') as f:
        w = csv.writer(f, lineterminator='\n')
        for row in [header.split(), *rows]:
            w.writerow(row)
            print('RESULT', name, ','.join(map(str,row)))


def paired(a, b):
    g = int((a & ~b).sum())
    l = int((~a & b).sum())
    return [len(a), int(a.sum()), int(b.sum()), g, l,
            binomtest(g,g+l).pvalue if g+l else 1]


panel = read('panel.csv')
valid = np.array([int(r['imver'])>0 for r in panel])
print('REJECTED', (~valid).sum())
families = np.array([r['family'] for r in panel])
groups = {'all':np.ones(1000,bool), **{k:families==k for k in sorted(set(families))},
          'ascii':families!='unicode'}
raw = np.array([[list(r[a]) for a in 'INM'] for r in panel]).reshape(1000,3,5,12)
assert set(np.unique(raw)) <= set('10XE-')
assert (raw[valid]!='-').all()
exact = raw=='1'
contrasts, counts, pairs = [], [], []
for group, use in groups.items():
    for label, frames in [('clean',slice(0,1)), ('stress',slice(1,5))]:
        for j, arm in [(1,'N'),(2,'M')]:
            keep = use if j==1 else use & valid
            x = exact[keep,:,frames,:]
            rates = x.mean(axis=(2,3))*100
            d = rates[:,0]-rates[:,j]
            width = t.ppf(.975,len(d)-1)*d.std(ddof=1)/np.sqrt(len(d))
            p = ttest_1samp(d,0).pvalue if d.std() else float(d.mean()==0)
            contrasts.append([group,label,arm,len(d),rates[:,0].mean(),rates[:,j].mean(),
                              d.mean(),d.mean()-width,d.mean()+width,p])
            if label=='clean':
                pairs.append([group,'unanimous','up',arm,*paired(x[:,0].all((1,2)),x[:,j].all((1,2)))])
        if group=='all':
            for a, arm in enumerate('INM'):
                for k, reader in enumerate(readers):
                    s = raw[:,a,frames,k]
                    counts.append([label,arm,reader,*[int((s==v).sum()) for v in '10XE-']])
save('contrasts','group condition control n imprint_pct control_pct delta_pp lower upper p', contrasts)
save('counts','condition arm reader exact missed nonmatch error unavailable', counts)
misses = []
for sdk in ('mlkit','vision'):
    records = read(sdk+'.csv')
    data = np.array([[list(r[a]) for a in 'INM'] for r in records])
    assert data.shape==(1000,3,4) and (data[valid]!='-').all()
    assert set(np.unique(data))<=set('10X-')
    for k, condition in enumerate(('up','half','144','192')):
        for group, use in groups.items():
            for j, arm in [(1,'N'),(2,'M')]:
                keep = use if j==1 else use & valid
                pairs.append([group,sdk,condition,arm,*paired(data[keep,0,k]=='1',data[keep,j,k]=='1')])
        if k<2:
            fail = (data[:,0,k]!='1') & valid
            long = families=='long'
            table = [[int((x&y).sum()) for x in (fail,~fail)] for y in (long&valid,~long&valid)]
            print('FISHER',sdk,condition,table,fisher_exact(table).pvalue)
            for i in np.where(fail)[0]:
                r = panel[i]
                misses.append([sdk,condition,*[r[f] for f in 'id family bytes imver ec mask style'.split()],
                               *data[i,:,k]])
    print('NONMATCH',sdk,(data=='X').sum())
save('paired','group reader condition control n imprint plain gains losses p', pairs)
save('misses','reader condition id family bytes version ec mask style I N M',misses)
