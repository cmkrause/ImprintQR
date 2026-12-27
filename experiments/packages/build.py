"""Build isolated artifacts using the pinned 3E.5d prototypes."""

import ast, shutil, subprocess, sys, tarfile
from pathlib import Path

base = Path("build/package-study")
base.mkdir(parents=True, exist_ok=True)
for name in ["python", "javascript", "tools", "assets", "website", "node_modules"]:
    shutil.copytree(
        name,
        base / name,
        symlinks=True,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("__pycache__", "*.egg-info", "dist", "build"),
    )
for name in [
    "package.json",
    "package-lock.json",
    "build.mjs",
    "LICENSE",
    "THIRD_PARTY_NOTICES.md",
]:
    shutil.copy(name, base / name)


def extract(path, name):
    src = Path(path).read_text()
    return ast.get_source_segment(
        src, next(n for n in ast.parse(src).body if getattr(n, "name", None) == name)
    )


def patch(path, old, new):
    p = base / path
    s = p.read_text()
    assert s.count(old) == 1, old
    p.write_text(s.replace(old, new))


enc = extract("experiments/destinations/probe.py", "encode").replace(
    "assert len(buf) <= capacity",
    'if len(buf)>capacity: raise DataOverflowError("ECI capacity")',
)
sig = "def _masks(data, version, error, encoding):"
patch(
    "python/src/imprintqr/core.py",
    sig,
    "from qrcode import QRCode, util, base, constants\n" + enc + "\n\n" + sig + """
    if encoding=="byte" and not data.isascii():
        for mask in range(8):
            yield encode(data,version,error,mask,True)
        return""",
)
js = "node_modules/qrcode/lib/core/qrcode.js"
patch(js, "errorCorrectionLevel, segments) {", "errorCorrectionLevel, segments, eci) {")
patch(
    js,
    "const buffer = new BitBuffer()",
    "const buffer = new BitBuffer(); if(eci){buffer.put(7,4);buffer.put(26,8)}",
)
patch(
    js,
    "// Add a terminator.",
    "if(buffer.getLengthInBits()>dataTotalCodewordsBits)throw new Error('code length overflow');",
)
patch(
    js,
    "= createData(version, errorCorrectionLevel, segments)",
    "= createData(version, errorCorrectionLevel, segments, Array.isArray(data) && segments.length===1 && segments[0].data.some(b=>b>127))",
)


def run(*cmd):
    subprocess.run(cmd, cwd=base, check=True)


run("node", "build.mjs")
run("npm", "pack", "./javascript", "--silent")
run(
    sys.executable,
    "-m",
    "pip",
    "wheel",
    "--no-deps",
    "--no-build-isolation",
    "./python",
)
run(
    sys.executable,
    "-m",
    "pip",
    "install",
    "--no-deps",
    "--upgrade",
    "--target",
    "installed",
    next(base.glob("imprintqr*.whl")).name,
)
with tarfile.open(next(base.glob("imprintqr*.tgz"))) as f:
    f.extractall(base, filter="data")
