"""Compare fixed, label-free mask rules using archived paired SDK scans."""
import csv
import sys
from pathlib import Path
from collections import defaultdict


root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / 'alternatives'))
from trial import rows, targets, case
from probes import grid

def read(name):
    with (root.parent / name).open() as f:
        return list(csv.DictReader(f))

def save(name, fields, values):
    with (root / name).open('w') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(fields.split())
        writer.writerows(values)

def features(i, v, e, m):
    g = grid(i, v, e, m)[0]
    bits = [[int(299*r + 587*green + 114*blue < 128000) for r,green,blue in line] for line in g]
    n = len(bits)
    lines = [''.join(map(str, line)) for line in bits + list(zip(*bits))]
    # Count overlapping 1:1:3:1:1 cores and dark/light runs near real finders.
    cores = sum(s.startswith('1011101', j) for s in lines for j in range(n-6))
    ring = sum(int(s[j]) for s in lines[:7]+lines[n:n+7] for j in (8,n-9))
    isolated = squares = crosses = 0
    for y in range(1,n-1):
        for x in range(1,n-1):
            b = bits[y][x]
            diff = sum(t != b for t in (bits[y-1][x], bits[y+1][x], bits[y][x-1], bits[y][x+1]))
            isolated += diff == 4
            squares += b == bits[y-1][x] == bits[y][x-1] == bits[y-1][x-1]
            if b and diff == 4 and 2 <= x < n-2 and 2 <= y < n-2:
                crosses += all((bits[y-2][x],bits[y+2][x],bits[y][x-2],bits[y][x+2]))
    return dict(cores=cores, ring=ring, isolated=isolated, squares=squares, crosses=crosses)

sdk = ['mlkit','vision']
scans = [{r['file']:r['status'] for r in read('mask-blur/'+s+'.csv')} for s in sdk]
groups = defaultdict(list)
outcomes = {}
raw = []
def add(group,k,i,v,e,m,cur,margin,words,labels):
    f = features(i,v,e,m)
    raw.append([group,k,m,*f.values()])
    groups[group,k].append((m,cur,margin,words,f))
    outcomes[group,k,m] = labels

for r in read('mask-blur/scores.csv'):
    if r['eligible'] != '1' or r['group']=='diagnostic' or r['id'] in ('1150','1318'):
        continue
    i,v,m,cur,margin,words = [int(r[t]) for t in 'id version mask current spare words'.split()]
    labels = [d[f'{i}-{m}-{tag}.png']=='1' for tag in ('clean','blur') for d in scans]
    add(r['group'],str(i),i,v,r['ec'],m,cur,margin,words,labels)

alt = {(r['key'],r['version'],r['mask']): r for r in read('alternatives/candidates.csv')}
keys = list(targets())
for r in read('alternatives/eligibility.csv'):
    k = r['key']
    a = rows[k]
    if r['version'] != a['version'] or r['eligible']!='1':
        continue
    z = alt[k,r['version'],r['mask']]
    labels = [z[s][0]=='1' for s in sdk]+[z[s]=='111111' for s in sdk]
    add('control' if keys.index(k)%2 else 'miss', k, int(a['id']),int(a['version']),a['ec'],
        int(r['mask']),int(a['mask']),int(r['margin']),int(r['words']),labels)

names = list(next(iter(groups.values()))[0][-1])
save('features.csv','group key mask '+' '.join(names),raw)
assert len(groups)==318
assert len({case(int(k.split('v')[0]))[1] for _,k in groups})==318
records = []
for (group,k),opts in groups.items():
    cur = opts[0][1]
    floor, cost = next(t[2:4] for t in opts if t[0]==cur)
    for name in names:
        for direction in (1,-1):
            def rank(t):
                m,_,margin,words,f=t
                return (direction*f[name],m!=cur,-margin,words,m)
            for ties in (False, True):
                pool = [t for t in opts if t[2]>=floor and (not ties or t[3]==cost)]
                chosen = min(pool,key=rank)[0]
                before,after = [outcomes[group,k,m] for m in (cur,chosen)]
                label = ('tie_' if ties else '') + ('min_' if direction==1 else 'max_') + name
                records.append([group,k,label,cur,chosen,*[int(x) for x in before+after]])
                if k=='877v7':
                    print('CASE877',label,chosen,after)
save('paired.csv','group key rule original chosen g0 a0 g1 a1 new_g0 new_a0 new_g1 new_a1',records)

summary=[]
for group in dict.fromkeys(r[0] for r in records):
    for rule in dict.fromkeys(r[2] for r in records):
        sub=[r for r in records if r[0]==group and r[2]==rule]
        result=[group,rule,len(sub),sum(r[3]!=r[4] for r in sub)]
        for j in range(5,9):
            result.extend([sum(r[j]<r[j+4] for r in sub),sum(r[j]>r[j+4] for r in sub)])
        summary.append(result)
header='group rule n changed gc_gain gc_loss ac_gain ac_loss gs_gain gs_loss as_gain as_loss'
save('summary.csv',header,summary)
print('TABLE',header)
for r in summary:
    print('TABLE',','.join(map(str,r)))
