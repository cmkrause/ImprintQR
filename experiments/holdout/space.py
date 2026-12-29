"""Exploratory sizing diagnostic for remaining rejections only, after the primary run."""
from pathlib import Path
import csv, sys
from concurrent.futures import ProcessPoolExecutor
from imprintqr import core

root=Path(__file__).resolve().parent

def size(r):
    try:
        q=core.generate(r['url'],r['label'],background=r['style'],colors=r['color'])
        return [r['id'],r['width'],q.version,q.recommended_pixels,q.preferred_pixels]
    except (core.CapacityError,core.GenerationError):
        return [r['id'],r['width'],'','','']

if __name__=='__main__':
    rejected={r['id'] for r in csv.DictReader((root/'generation.csv').open()) if r['status']=='rejected'}
    rows=[r for r in csv.DictReader((root/'sample.csv').open()) if r['id'] in rejected]
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow('id slot uncapped_version width4 width6'.split())
    with ProcessPoolExecutor(3) as pool:
        w.writerows(pool.map(size,rows))
