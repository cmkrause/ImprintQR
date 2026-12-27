"""Generate a standalone vector specimen of actual Tiny5 module geometry."""
from pathlib import Path
from imprintqr import core
import importlib.util
import sys
import shutil

spec = importlib.util.spec_from_file_location("baseline", "build/base/imprintqr/core.py")
old = importlib.util.module_from_spec(spec)
sys.modules["baseline"] = old
spec.loader.exec_module(old)
shutil.copy("build/2.003.bdf","build/base/imprintqr/Tiny5.bdf")
parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 725" width="960" height="725" role="img" aria-label="Tiny5 comparison and symbol samples">',
         '<rect width="960" height="725" fill="#f6f7fa"/>']
def label(x,y,text,size=16,color="#45576d"):
    parts.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-weight="600" font-size="{size}" fill="{color}">{text}</text>')
def bitmap(engine,text,x,y,scale,color):
    image=engine._text_bitmap(text)
    commands="".join(f"M{u} {v}h1v1h-1z" for u in range(image.width) for v in range(image.height) if image.getpixel((u,v)))
    assert x+image.width*scale<940,(text,image.size)
    parts.append(f'<path transform="translate({x} {y}) scale({scale})" fill="{color}" d="{commands}"/>')
label(36,43,"ImprintQR   /   Tiny5 bitmap comparison",26,"#12243a")
label(36,73,"Each filled square occupies one QR module. Both columns use the same magnification.",15)
label(45,123,"2.003   /   Previous")
label(492,123,"3.003   /   Selected",16,"#006e69")
for i,text in enumerate(["C J Q V 3","GEOG 003","QUIZ","JOIN","CANVAS"]):
    y=148+i*67
    bitmap(old,text,45,y,8,"#263852")
    bitmap(core,text,492,y,8,"#006e69")
parts.append('<path d="M36 485H924" stroke="#b4c3d2"/>')
label(40,520,"Selected symbols available in Tiny5 3.003",19,"#12243a")
for i,text in enumerate(["← ↑ → ↓ ↗ ↘ ↔ ↕ ⇒ ➜","★ ☆ ♥ ♦ ♣ ♠ ● ○ ■ □ ▲ △ ▼ ◆ ◇","✓ ✕ ✚ ☎ ☀ ☁ ☂ ☃ ⚡ ① ② ③ ④ ⑤"]):
    bitmap(core,text,44,544+55*i,5,"#006e69")
parts.append('</svg>')
Path("experiments/font-specimen.svg").write_text("\n".join(parts)+"\n")
