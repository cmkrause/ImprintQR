"""Phase 4I.4d.9–10. Payload-grouped selection followed by a fresh paired scan challenge."""
import csv
import sys
from pathlib import Path
from time import perf_counter
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import KFold

root = Path(__file__).resolve().parent
archive = root.parent / "mask-blur"
sys.path.insert(0, str(archive))
from study import case, core, grid, blur, shift
import score


def read(name):
    with (archive / name).open() as f:
        return list(csv.DictReader(f))


def fresh():
    for family, count in (("long", 180), ("attendance", 60)):
        ids = [i for i in range(6000, 9500) if case(i)[0] == family]
        assert len(ids) >= count
        for i in ids[:count]:
            yield i, family


def worker(shard):
    score.sample_ids = fresh
    return score.worker(shard)


def option(row):
    i, _, v, ec, current, m, spare, words, low, ok, penalty, edges, blend = row[:13]
    modules = 17 + 4 * int(v)
    x = [int(spare), int(words), int(low), int(penalty)/modules**2,
         int(edges)/modules**2, int(blend), *[int(int(m)==j) for j in range(8)]]
    return int(m), np.array(x, dtype=float)


def model(name):
    if name == "logistic":
        return make_pipeline(StandardScaler(), LogisticRegression(C=0.1))
    if name == "tree":
        return DecisionTreeClassifier(max_depth=3, min_samples_leaf=20, random_state=42)
    if name == "forest":
        return RandomForestClassifier(n_estimators=80, max_depth=5, min_samples_leaf=8, random_state=42)
    return GradientBoostingClassifier(n_estimators=40, max_depth=2, learning_rate=.06,
                                      min_samples_leaf=10, random_state=42)


def train(name, ids):
    x, y, w = [], [], []
    for i in ids:
        pairs = [(a,b) for a in options[i] for b in options[i] if utility[i,a]>utility[i,b]]
        for a,b in pairs:
            delta = options[i][a]-options[i][b]
            x.extend([delta, -delta])
            y.extend([1,0])
            w.extend([1/len(pairs)]*2)
    kw = "logisticregression__sample_weight" if name=="logistic" else "sample_weight"
    return model(name).fit(x, y, **{kw:w})


def choose(clf, opts, current):
    if len(opts)==1:
        return current
    masks = list(opts)
    delta = np.array([opts[m]-opts[current] for m in masks])
    p = clf.predict_proba(np.vstack([delta,-delta]))[:,1]
    confidence = (1+p[:len(masks)]-p[len(masks):])/2
    j = int(np.argmax(confidence))
    return masks[j] if confidence[j] >= .60 else current


def selection():
    readers = [{r['file']:r['status'] for r in read(s+'.csv')} for s in ('mlkit','vision')]
    for r in read("scores.csv"):
        if r['eligible']!='1' or r['group']=='diagnostic':
            continue
        i = int(r['id'])
        m, values = option(list(r.values()))
        options.setdefault(i,{})[m] = values
        current[i] = int(r['current'])
        labels[i,m] = np.array([int(d[f'{i}-{m}-{t}.png']=='1')
                                for t in ('clean','blur') for d in readers])
        utility[i,m] = labels[i,m] @ [5,5,1,1]
    ids = np.array(sorted(options))
    assert len(ids)==300 and len({case(i)[1] for i in [*map(int,ids), *[k for k,_ in fresh()]]})==540
    results = []
    for name in ('logistic','tree','forest','boost'):
        gain, loss = np.zeros(4,dtype=int), np.zeros(4,dtype=int)
        changed = 0
        for tr, test in KFold(5,shuffle=True,random_state=42).split(ids):
            clf = train(name,ids[tr])
            for i in ids[test]:
                m = choose(clf,options[i],current[i])
                changed += int(m!=current[i])
                diff = labels[i,m]-labels[i,current[i]]
                gain += diff>0
                loss += diff<0
        print('CVROW',name,changed,*gain,*loss,flush=True)
        results.append((sum(loss[:2]),sum(loss[2:]-gain[2:]),-sum(gain[:2]),name))
    winner = min(results)[-1]
    print('WINNER',winner,flush=True)
    return train(winner,ids)


options, current, labels, utility = {}, {}, {}, {}
if __name__=='__main__':
    clf = selection()
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        scored = sorted(sum(pool.map(worker,range(5)),[]))
    times = []
    with (folder/'cases.tsv').open('w') as f:
        for i, family in fresh():
            group = [r for r in scored if r[0]==i and r[9]]
            _,_,v,ec,cur = group[0][:5]
            opts = dict(map(option,group))
            assert cur in opts
            start = perf_counter()
            chosen = choose(clf,opts,cur)
            times.append(1000*(perf_counter()-start))
            print('CHOICE',i,family,v,ec,cur,chosen,len(opts))
            for m in dict.fromkeys((cur,chosen)):
                g = grid(i,v,ec,m)[0]
                clean = core._render(g,4)
                src = core._render(g,8)
                xy = shift(i,src.width)
                images = [clean,clean.rotate(180),blur(src,144,xy),blur(src,192,xy)]
                for t,im in zip(('clean','half','small','large'),images):
                    name = f'{i}-{m}-{t}.png'
                    im.save(folder/name)
                    print(name,case(i)[1],sep='\t',file=f)
    print('PREDICT_MS',np.median(times),np.percentile(times,95))
