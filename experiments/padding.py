"""Isolate byte alignment in Segno 1.6.6 for these full-size QR fixtures only."""
import json
import subprocess
from unittest.mock import patch
import segno
import segno.encoder

assert segno.__version__ == "1.6.6"
script = """
const qr = require('qrcode');
const cases = require('./test-vectors/cases.json');
const rows = [];
for (const [i, versions] of [[3,4],[6],[5,6]].entries())
  for (const version of versions)
    for (let mask=0; mask<8; mask++) {
      const url = cases[i].data;
      const q = qr.create(url,{version,errorCorrectionLevel:'H',maskPattern:mask});
      rows.push([url,version,mask,Array.from(q.modules.data)]);
    }
console.log(JSON.stringify(rows));
"""
rows = json.loads(subprocess.check_output(["node","-e",script]))
original = segno.encoder.write_padding_bits

def align(buff, version, length):
    if length % 8:
        original(buff, version, length)

def matches():
    return sum(list(b"".join(segno.make_qr(url, version=v, error="H", mask=m,
               boost_error=False).matrix)) == raw for url,v,m,raw in rows)

print("Original matches", matches(), "of", len(rows))
with patch.object(segno.encoder, "write_padding_bits", align):
    print("Alignment experiment matches", matches(), "of", len(rows))
