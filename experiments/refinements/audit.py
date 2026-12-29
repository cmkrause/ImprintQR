"""Retrospective analysis of archived SDK reads. Python 3.10+, standard library."""
import csv
from collections import defaultdict
from pathlib import Path

root = Path(__file__).resolve().parent
sdks = ('mlkit', 'vision')


def read(path):
    with (root.parent / (path + '.csv')).open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def save(name, header, rows):
    with (root / (name + '.csv')).open('w', newline='', encoding='utf8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)


def target(version, border=4):
    if type(version) is not int or not 1 <= version <= 40:
        raise ValueError('version')
    if type(border) is not int or border < 4:
        raise ValueError('border')
    return 4 * (17 + 4 * version + 2 * border)


def sizing():
    panel = read('confirmation/panel')
    for sdk in sdks:
        scans = read('confirmation/' + sdk)
        assert len(panel) == len(scans) == 1000
        groups = defaultdict(list)
        for i, (p, r) in enumerate(zip(panel, scans)):
            assert p['id'] == r['id'] == str(i)
            v = int(p['imver'])
            for arm in 'IM':
                s = r[arm]
                assert len(s) == 4 and set(s) <= set('01')
                a, b = s[2:]
                flags = (s[:2] != '11', a == '0', b == '0', a < b, a > b,
                         s[:2] != '11' and b == '0')
                keys = ['all', f'v{v}', p['family']]
                if int(p['spare']) == 1:
                    keys.append('reserve1')
                if 144 * 4 < 3 * target(v):
                    keys.append('under3')
                if 144 * 4 < 2.5 * target(v):
                    keys.append('under2.5')
                if 144 < target(v):
                    keys.append('under4')
                for key in keys:
                    groups[arm, key].append(flags)
        for (arm, key), rows in sorted(groups.items()):
            yield sdk, arm, key, len(rows), *map(sum, zip(*rows))


def masks():
    scores = defaultdict(list)
    for r in read('mask-blur/scores'):
        if r['group'] in ('long', 'attendance') and r['eligible'] == '1':
            scores[r['id']].append(r)
    assert len(scores) == 200
    for sdk in sdks:
        scans = {r['file']: r['status'] for r in read('mask-blur/' + sdk)}
        groups = defaultdict(list)
        for i, rows in scores.items():
            rows.sort(key=lambda r: (-int(r['spare']), int(r['words']), int(r['mask'])))
            assert rows[0]['mask'] == rows[0]['current']
            def outcome(r, mode):
                return scans[f"{i}-{r['mask']}-{mode}.png"]
            for mode in ('clean', 'blur'):
                old = outcome(rows[0], mode)
                for k in (1, 2):
                    options = [outcome(r, mode) for r in rows[1:k+1]]
                    assert set([old] + options) <= set('01')
                    new = options[0] if options else old
                    groups[rows[0]['group'], mode, k].append((
                        len(options) == k, old == '0', old == '0' and bool(options),
                        old == '0' and '1' in options, old > new,
                        mode == 'blur' and old == '0' and scans[i+'-I-192.png'] == '1'))
        for key, rows in sorted(groups.items()):
            yield sdk, *key, len(rows), *map(sum, zip(*rows))


def targeted():
    candidates = {(r['key'],r['version'],r['mask']): r for r in read('alternatives/candidates')}
    eligible = defaultdict(list)
    for r in read('alternatives/eligibility'):
        if r['eligible'] == '1' and r['key'].split('v')[1] == r['version']:
            eligible[r['key']].append(r)
    for p in read('alternatives/options'):
        if p['delta'] != '0':
            continue
        key = p['key']
        rows = sorted(eligible[key], key=lambda r: (-int(r['margin']), int(r['words']), int(r['mask'])))
        assert len(rows) == int(p['eligible'])
        for policy in ('original', 'preserve'):
            pool = [r for r in rows if policy == 'original' or r['margin'] == rows[0]['margin']]
            def checks(r):
                c = candidates[key, r['version'], r['mask']]
                return [c[s] for s in sdks]
            def passes(r, n):
                return all(x[:n] == '1'*n for x in checks(r))
            assert passes(pool[0], 1) == (p['group'] == 'control')
            for k in (0, 1, 2, 7):
                tried = pool[:k+1]
                yield (p['group'], key, policy, k, len(tried)-1,
                       *(int(any(passes(r, n) for r in tried)) for n in (1,4,6)))


def pairs():
    panel = read('confirmation/panel')
    g = read('confirmation/mlkit')
    a = read('confirmation/vision')
    misses = [i for i in range(1000) if g[i]['I'][:2] != '11']
    controls = {i for i in range(1000) if g[i]['I'][:2] == a[i]['I'][:2] == '11'}
    assert len(misses) == 16
    for i in misses:
        p = panel[i]
        def distance(j):
            q = panel[j]
            return (*(p[k] != q[k] for k in ('family', 'label', 'style', 'colors')),
                    abs(int(p['bytes']) - int(q['bytes'])), j)
        j = min((j for j in controls if all(panel[j][k] == p[k] for k in ('imver', 'ec'))),
                key=distance)
        controls.remove(j)
        for role, ix in [('miss', i), ('control', j)]:
            q = panel[ix]
            yield (i, role, ix, *(q[k] for k in ('family','bytes','imver','ec','mask','label','style','colors')),
                   g[ix]['I'], a[ix]['I'], target(int(q['imver'])))


if __name__ == '__main__':
    assert (target(1), target(7), target(8, 6), target(40)) == (116, 212, 244, 740)
    save('size', 'sdk arm group n clean_miss_either miss144 miss192 gains losses clean_and_192', sizing())
    save('retry', 'sdk group mode max_extra n available_k missed missed_with_option recovered first_swap_losses larger_recovered_blur', masks())
    save('targeted', 'group key policy max_extra available upright rotations all', targeted())
    save('pairs', 'pair role id family bytes version ec mask label style colors google apple target_px', pairs())
