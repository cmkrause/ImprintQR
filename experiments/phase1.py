"""Run from root after npm run build and Python installation."""
import csv, json, statistics, subprocess, time
from pathlib import Path
from imprintqr import core
import segno, qrcode
from qrcode.util import QRData, MODE_8BIT_BYTE
from qrcode.exceptions import DataOverflowError

def form(n):
    return 'https://example.com/Pages/ResponsePage.aspx?id='+'Ab3x'*n+'&field=GEOG%20001&date=2026-09-15&code=42AB19'

urls=[form(n) for n in (12,36,80,140)]+['https://example.com/café/東京','https://example.com/'+'1234567890'*32]
def encode(url,level,portable):
    if not portable:
        return segno.make_qr(url,error=level,mask=0,boost_error=False).matrix
    qr=qrcode.QRCode(error_correction=getattr(qrcode.constants,'ERROR_CORRECT_'+level),mask_pattern=0,border=0)
    qr.add_data(QRData(url.encode(),mode=MODE_8BIT_BYTE))
    qr.make(fit=True)
    return qr.get_matrix()

if __name__=='__main__':
    js=subprocess.check_output(['node','-e',"""
const qr=require('qrcode');
for(const s of JSON.parse(process.argv[1])) for(const errorCorrectionLevel of 'HQML'){
 const make=data=>qr.create(data,{errorCorrectionLevel,maskPattern:0});
 const x=make([{mode:'byte',data:new TextEncoder().encode(s)}]);
 console.log(JSON.stringify([make(s).version,x.version,Buffer.from(x.modules.data).toString('hex')]));
}""",json.dumps(urls)])
    it=iter(js.splitlines())
    with open('experiments/encoder-results.csv','w') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow('case bytes ec segnoVersion jsAutoVersion portableVersion segnoMs portablePythonMs'.split())
        for i,url in enumerate(urls):
            for ec in 'HQML':
                auto,v,raw=json.loads(next(it))
                times=[]
                sizes=[]
                for portable in (False,True):
                    samples=[]
                    for _ in range(5):
                        start=time.perf_counter()
                        matrix=encode(url,ec,portable)
                        samples.append((time.perf_counter()-start)*1000)
                    times.append(round(statistics.median(samples),2))
                    sizes.append((len(matrix)-17)//4)
                assert sizes[1]==v and bytes(b for row in matrix for b in row).hex()==raw
                w.writerow([i,len(url.encode()),ec,sizes[0],auto,v,*times])
