"""Compare public Python qrcode and JS qrcode APIs using fixed byte segments."""
import json
import subprocess
import qrcode
from qrcode.util import QRData, MODE_8BIT_BYTE

script = """
const qr = require('qrcode');
const rows=[];
for (const url of ['https://example.com','https://example.com/2',
                   'https://example.com/12345678901234567890','https://example.com/café'])
  for(const version of [6,10,15])
    for(const level of ['H','Q','M','L'])
      for(let mask=0; mask<8; mask++){
        const q=qr.create([{data:Buffer.from(url),mode:'byte'}],
          {version,errorCorrectionLevel:level,maskPattern:mask});
        rows.push([url,version,level,mask,Buffer.from(q.modules.data).toString('hex')]);
      }
console.log(JSON.stringify(rows));
"""
rows=json.loads(subprocess.check_output(["node","-e",script]))
matches=0
for url,v,level,mask,raw in rows:
    qr=qrcode.QRCode(version=v,error_correction=getattr(qrcode.constants,"ERROR_CORRECT_"+level),
                     mask_pattern=mask,border=0)
    qr.add_data(QRData(url.encode(),mode=MODE_8BIT_BYTE))
    qr.make(fit=False)
    matches+=bytes(b for row in qr.get_matrix() for b in row).hex()==raw
print(matches,"of",len(rows),"raw matrices match")
