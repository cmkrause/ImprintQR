import itertools, os, json, csv
from pathlib import Path
from playwright.sync_api import sync_playwright
from imprintqr import core
from PIL import Image, ImageFilter, ImageOps
import zxingcpp

def scans(data,n,url):
    im = ImageOps.expand(Image.frombytes("RGBA",(n,n),bytes(data)).convert("RGB"),4,"white")
    im = im.resize(((n+8)*12,)*2, Image.Resampling.NEAREST)
    def ok(image):
        result = zxingcpp.read_barcode(image)
        return int(result is not None and result.text == url)
    result = str(ok(im))
    for scale,angle,blur in [(4,2,.8),(3,-3,.75),(2.5,1.5,.65),(2,-2,.55),(3.5,4,1),(2.25,-4,.8)]:
        img = im.resize((round((n+8)*scale),)*2,Image.Resampling.LANCZOS)
        img = img.rotate(angle,Image.Resampling.BICUBIC,fillcolor="white")
        result += str(ok(img.filter(ImageFilter.GaussianBlur(blur))))
    return result

cases = itertools.product(["box","boxes","outline"],["A","MENU","LAB|05","GO|NOW"],["#111111","#0054a4","#f58220"],[0,24,80])
with sync_playwright() as pw, open("experiments/results.csv","w") as out:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROME"))
    page = browser.new_page()
    for file in ["build/probe.js","build/decoders.js","experiments/probe.js"]:
        page.add_script_tag(path=file)
    writer=csv.writer(out,lineterminator="\n")
    writer.writerow("mode label color extra version ec fastMask rankedMask fastMs totalMs fastScans rankedScans".split())
    for i,(mode,label,color,length) in enumerate(cases):
        url="https://example.com/"+("abcd"*(length//4))
        lines=label.split("|")
        case=dict(data=url,background={"box":"block","boxes":"lines","outline":"outline"}[mode],imprint=lines,colors=[color]*len(lines))
        total,best,score,fast,v,ec,m,a,b=page.evaluate("args=>benchmark(...args)",[case,core._RESILIENCE_PROFILES,True])
        writer.writerow([mode,label,color,length,v,ec,m,best,round(fast),round(total),scans(a,17+4*v,url),scans(b,17+4*v,url)])
        out.flush()
    browser.close()
