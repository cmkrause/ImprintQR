import sys, csv, fitz, zxingcpp
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
from phase1 import urls
from imprintqr import core
from PIL import Image
path=sys.argv[1]
c=Canvas(path,pagesize=(612,792))
def label(x,y,s,size=10,bold=False):
    c.setFillColorRGB(.06,.19,.28)
    c.setFont('Helvetica-Bold' if bold else 'Helvetica',size)
    c.drawString(x,y,s)
label(36,749,'ImprintQR   /   Phone scan check',22,True)
label(36,723,'Print US Letter at 100%. Cover adjacent codes. Try each three times at a comfortable distance.')
label(36,707,'Count previews showing example.com. No need to open the link. Circle any hard-to-read lettering.')
label(36,681,'Phone ______________________    Printer ______________________    Light ______________')
label(36,652,'Synthetic sample',11,True)
label(258,652,'1.25 inches',11,True)
label(435,652,'1.75 inches',11,True)
checks=[]
for i,r in enumerate(list(csv.DictReader(open('experiments/attendance.csv')))[:4]):
    y=571-143*i
    url=urls[i]
    lines=r['label'].split('|')
    colors=core._normalize_colors(['#0054a4' if j%2==0 else '#f58220' for j in range(len(lines))],len(lines))
    overlay=core._make_text_overlay([core._text_bitmap(t) for t in lines],colors,r['mode'])
    v=int(r['pythonVersion'])
    for ec in 'HQML':
        try: raw=core._encode(url,v,ec,int(r['pythonMask']),'byte')
        except core.DataOverflowError: continue
        img=core._render(core._candidate_matrix(raw,overlay))
        if core._decodes_exactly(img,url): break
    assert core._decodes_exactly(img,url)
    c.setStrokeColorRGB(.8,.85,.88)
    c.line(36,y+66,576,y+66)
    label(36,y+25,chr(65+i)+'    '+r['label'].replace('|',' / '),12,True)
    label(36,y+5,f'{len(url)} bytes   /   Version {v}   /   {r["mode"]}')
    label(36,y-21,'Small ____ / 3        Large ____ / 3')
    for x,d in [(289,90),(466,126)]:
        c.drawImage(ImageReader(img),x-d/2,y-d/2,d,d)
        checks.append((url,fitz.Rect(x-d/2,792-y-d/2,x+d/2,792-y+d/2)))
label(36,32,'Notes ______________________________________________________________________________')
c.save()
doc=fitz.open(path)
for url,rect in checks:
    pix=doc[0].get_pixmap(clip=rect,dpi=300)
    result=zxingcpp.read_barcode(Image.frombytes('RGB',(pix.width,pix.height),pix.samples))
    assert result and result.text==url
doc[0].get_pixmap(matrix=fitz.Matrix(.6,.6)).save('/tmp/check.png')
print('8/8')
