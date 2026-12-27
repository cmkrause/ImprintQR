"""Check release artifacts locally without publishing anything."""
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from tarfile import open as tar_open
from zipfile import ZipFile

def read(path):
    return Path(path).read_text().strip()

mit = read("LICENSE")
ofl = read("assets/fonts/Tiny5/OFL.txt")
with TemporaryDirectory() as folder:
    output = Path(folder)
    run(["python", "-m", "build", "--wheel", "--no-isolation", "--outdir", folder, "python"], check=True)
    with ZipFile(next(output.glob("*.whl"))) as wheel:
        meta = next(p for p in wheel.namelist() if p.endswith(".dist-info/METADATA"))
        assert "License-Expression: MIT" in wheel.read(meta).decode()
        assert wheel.read(meta.removesuffix("METADATA")+"licenses/LICENSE").decode().strip() == mit
        assert wheel.read("imprintqr/Tiny5-OFL.txt").decode().strip() == ofl
    run(["npm","pack","./javascript","--ignore-scripts","--pack-destination",folder],check=True)
    with tar_open(next(output.glob("*.tgz"))) as tar:
        def member(path):
            return tar.extractfile("package/"+path).read().decode().strip()
        assert member("LICENSE") == mit
        assert json.loads(member("package.json"))["license"] == "MIT"
        assert member("dist/Tiny5-OFL.txt") == ofl
        notices = member("dist/THIRD_PARTY_NOTICES.txt")
        assert notices == read("javascript/dist/THIRD_PARTY_NOTICES.txt")
        for bundle in ("index.js","imprintqr.min.js"):
            assert member("dist/"+bundle).startswith("/*!\n"+notices+"\n*/")
print("Wheel and npm tarball notices verified")
