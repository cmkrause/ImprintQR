"""Run from repo root after npm run build. No uploads or registry publishing."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess
import sys
from playwright.sync_api import sync_playwright

repo = Path.cwd()
with TemporaryDirectory() as temp:
    project = Path(temp)
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "NODE_PATH")}

    def run(*args):
        subprocess.run(args, check=True, cwd=project, env=env)

    shutil.copytree(
        repo / "python",
        project / "python",
        ignore=shutil.ignore_patterns("build", "dist", "*.egg-info", "__pycache__", ".venv"),
    )
    run(sys.executable, "-m", "build", "--no-isolation", "--outdir", project, "python")
    run(sys.executable, "-m", "venv", "env")
    py = project / "env" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    run(py, "-m", "pip", "install", "--disable-pip-version-check", next(project.glob("*.whl")))
    run(py, "-m", "pip", "check")
    for f in ["boundaries.py", "boundaries.mjs", "package-client.ts"]:
        shutil.copy(repo / "tools" / f, project)
    run(py, "-I", "boundaries.py", "write")

    (project / "package.json").write_text('{"type":"module","private":true}')
    npm = shutil.which("npm")
    run(npm, "pack", repo / "javascript", "--ignore-scripts")
    run(
        npm,
        "install",
        "--offline",
        "--no-fund",
        "--no-audit",
        "--ignore-scripts",
        next(project.glob("*.tgz")),
    )
    run(
        "node",
        repo / "node_modules/typescript/bin/tsc",
        "--strict",
        "--target",
        "es2022",
        "--module",
        "nodenext",
        "package-client.ts",
    )
    run("node", "package-client.js")
    run("node", "boundaries.mjs")
    run(py, "-I", "boundaries.py", "read")

    # Load only the standalone script from the installed tarball, without a server.
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=env.get("CHROME"))
        page = browser.new_page()
        requests = []
        page.on("request", lambda request: requests.append(request.url))
        page.context.set_offline(True)
        page.add_script_tag(path=project / "node_modules/imprintqr/dist/imprintqr.min.js")
        result = page.evaluate("""async () => {
          const q=await ImprintQR.generate({data:"Offline 🌎",imprint:"QR",profile:"fast"});
          const canvas=document.createElement("canvas");
          ImprintQR.drawResult(canvas,q);
          const png=await ImprintQR.load(new Blob([await q.toPNG()]));
          const svg=await ImprintQR.load(new Blob([q.toSVG()]));
          return [png.data,svg.data,canvas.width===(8+q.moduleCount)*16];
        }""")
        assert result == ["Offline 🌎", "Offline 🌎", True] and not requests
        print("Offline bundle passed in Chromium", browser.version)
        browser.close()
