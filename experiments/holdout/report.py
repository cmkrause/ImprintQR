"""Offline checks and exact confidence bounds. Requires scipy."""
import csv
from collections import Counter
from pathlib import Path
from scipy.stats import beta

root=Path(__file__).resolve().parent
def rows(name):
    with (root/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))

def lower(x,n):
    return beta.ppf(.05,x,n-x+1) if x else 0.

def reads(name):
    raw=rows(name)
    assert [r['file'] for r in raw]==expected
    assert all(r['status'] in '01XE' and len(r['status'])==1 for r in raw)
    print(name,Counter(r['status'] for r in raw))
    return {r['file']:r['status'] for r in raw}

assert __debug__
sample=rows('sample')
py=rows('generation')
js=rows('javascript')
ids=[str(i) for i in range(600)]
for panel in (sample,py,js):
    assert [r['id'] for r in panel]==ids
    if panel!=sample: print(Counter(r['status'] for r in panel))
available=[r['id'] for r in py if r['status']!='rejected']
recovered=[r['id'] for r in py if r['status']=='recovered']
common={a['id'] for a,b in zip(py,js) if a['status']==b['status']=='recovered' and a['rgb4']==b['rgb4']}
print('Exact release outcome and RGB matches',sum(a['status']==b['status'] and a['rgb4']==b['rgb4'] for a,b in zip(py,js)))
assert {r['id'] for r in rows('space')}==set(ids)-set(available)
expected=[f'{i}-{arm}-{tag}.png' for i in ids for arm in ('NIM' if i in available else 'N') for tag in ('up','half')]
with (root/'summary.csv').open('w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow('reader orientation group pairs I M N gain_M loss_M gain_N loss_N I_lower_pct paired_lower_pp'.split())
    for name in ['vision','mlkit']:
        raw=reads(name)
        assert not set(raw.values()) & {'E','X'}
        for tag in ('up','half'):
            def hit(i,a):
                return int(raw[f'{i}-{a}-{tag}.png']=='1')
            if tag=='up':
                common={i for i in common if hit(i,'I')}
            print(name,tag,'per 600 I N',sum(hit(i,'I') for i in available),sum(hit(i,'N') for i in ids))
            for group,part in [('available',available),('retained',[i for i in available if i not in recovered]),('recovered',recovered)]:
                n=len(part)
                totals=[sum(hit(i,a) for i in part) for a in 'IMN']
                diff=[sum(hit(i,'I')-hit(i,a)==s for i in part) for a in 'MN' for s in (1,-1)]
                w.writerow([name,tag,group,n,*totals,*diff,round(100*lower(totals[0],n),4),round(100*(lower(n-diff[1],n)-1),4)])
print('Shared recoveries exact upright on both platforms:',sorted(map(int,common)))
