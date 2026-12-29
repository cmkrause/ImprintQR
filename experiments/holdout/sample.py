"""Reconstruct the frozen CSV from IPEDS HD2024.zip and private 4J.1 input CSV."""
import csv, hashlib, io, re, sys, zipfile, urllib.parse
from pathlib import Path

def key(s):
    return hashlib.sha256(('4J.6|'+s).encode()).hexdigest()

def domain(url):
    return '.'.join(urllib.parse.urlsplit(url).hostname.lower().split('.')[-2:])

assert hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest() == 'd98425c123d7c0e872aec6e83960dfb501884818bf17385c340790f3d1f28345'
prior = list(csv.reader(open(sys.argv[2])))
assert len(prior) == 188
seen = {domain(s) for _,_,s in prior}
rows = list(csv.DictReader(io.TextIOWrapper(zipfile.ZipFile(sys.argv[1]).open('HD2024.csv'),encoding='utf-8-sig',errors='replace')))
w = csv.writer(sys.stdout,lineterminator='\n')
w.writerow('id unitid field url label style color width cap'.split())
for j,(field,label) in enumerate(zip(['WEBADDR','ADMINURL','FAIDURL','APPLURL','NPRICURL'],['INFO','JOIN','AID','APPLY','COST'])):
    offers = sorted((key(r[field]),r[field],r['UNITID']) for r in rows if re.fullmatch(r'https://[A-Za-z0-9.-]+\.edu(?:/[A-Za-z0-9._~/%+-]*)?',r[field]) and len(r[field])<=180)
    n=0
    for _,url,unit in offers:
        if domain(url) in seen: continue
        seen.add(domain(url))
        width=[168,180,216,256][n%4]
        w.writerow([120*j+n,unit,field,url,label,['outline','lines','block'][n%3],['#202020','#1b4840','#0054a4'][(n//12)%3],width,(width//4-25)//4])
        n+=1
        if n==120: break
    assert n==120
