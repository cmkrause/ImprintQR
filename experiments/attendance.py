"""Build paired Python and JS samples and check them with both decoders."""
import json, subprocess, csv
from phase1 import urls
from imprintqr import generate
from PIL import Image, ImageOps
import zxingcpp

js = """
import {generate} from 'imprintqr';
import jsQR from 'jsqr';
const {url,lines,mode}=JSON.parse(process.argv[1]);
const qr=await generate({data:url,imprint:lines.map(l=>l.text),colors:lines.map(l=>l.color),background:({box:"block",boxes:"lines"})[mode]??mode,profile:'fast'});
const data=Buffer.from(await new Response(process.stdin).arrayBuffer());
const side=Math.sqrt(data.length/4);
console.log(JSON.stringify([qr.version,qr.mask,Buffer.from(qr.pixels).toString('hex'),
  jsQR(new Uint8ClampedArray(data),side,side)?.data===url]));
"""
labels=['LAB|05','ACCESS|K7M4','GEOG 001|LAB|A1','ACCESS CODE|HELLO','CAFE','MAP|2026']
with open('experiments/attendance.csv','w') as out:
    w=csv.writer(out,lineterminator='\n')
    w.writerow('case label mode pythonVersion pythonMask jsVersion jsMask pythonReadByJS jsReadByPython'.split())
    for i,(url,label) in enumerate(zip(urls,labels,strict=True)):
        mode=['outline','boxes','box'][i%3]
        lines=[dict(text=t,color=['#0054a4','#f58220'][j%2]) for j,t in enumerate(label.split('|'))]
        qr=generate(url,label.split('|'),colors=[l['color'] for l in lines],background={"box":"block","boxes":"lines"}.get(mode,mode),profile='fast')
        payload=json.dumps(dict(url=url,lines=lines,mode=mode))
        v,m,pixels,ok=json.loads(subprocess.check_output(['node','--input-type=module','-e',js,payload],
            input=qr.render(6).convert('RGBA').tobytes()))
        n=17+4*v
        image=Image.frombytes('RGBA',(n,n),bytes.fromhex(pixels)).convert('RGB')
        image=ImageOps.expand(image,4,'white').resize(((n+8)*6,)*2,Image.Resampling.NEAREST)
        result=zxingcpp.read_barcode(image)
        w.writerow([i,label,mode,qr.version,qr.mask,v,m,ok,bool(result and result.text==url)])
        out.flush()
