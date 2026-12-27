"""Test a local single-error correction hypothesis on synthetic samples only."""

from audit import (
    images,
    root,
    cases,
    subprocess,
    base64,
    json,
    csv,
    core,
    matrix,
    history,
)
from pathlib import Path
import tempfile


def run():
    folder = Path("build/compat")
    path = folder / "node_modules/qrcode-reader/dist/index.js"
    code = path.read_text()
    expr = "new Array(errorLocator.getCoefficient(1))"
    assert code.count(expr) == 1
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        local = Path(tmp)
        (local / "reader.cjs").write_text(
            code.replace(expr, "[errorLocator.getCoefficient(1)]")
        )
        script = local / "test.mjs"
        script.write_text(
            (root / "trace.mjs").read_text().replace("qrcode-reader", "./reader.cjs")
        )
        with subprocess.Popen(
            ["node", str(script)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        ) as node, (root / "control.csv").open("w") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["id", "mode", "index", "original", "adjusted"])

            def check(im, i, mode, j, old):
                print(
                    json.dumps(
                        [
                            "reader",
                            cases[i]["data"],
                            base64.b64encode(im.convert("RGBA").tobytes()).decode(),
                        ]
                    ),
                    file=node.stdin,
                    flush=True,
                )
                w.writerow([i, mode, j, old, json.loads(node.stdout.readline())[0]])

            with (root.parent / "compatibility/panel.csv").open() as p:
                for r in csv.DictReader(p):
                    if "X" in r["reader"]:
                        i = int(r["id"])
                        for j, im in enumerate(images(i, r["mode"])):
                            if r["reader"][j] == "X":
                                check(im, i, r["mode"], j, "X")
            with (root / "probe.csv").open() as p:
                for r in csv.DictReader(p):
                    if r["eci"] == "1":
                        continue
                    i = int(r["id"])
                    a = history[i, "resilient"]
                    mat = matrix(
                        cases[i],
                        int(a["version"]),
                        a["ec"],
                        int(r["mask"]),
                        r["kind"] == "plain",
                    )
                    for j, s in enumerate([4, 8, 16]):
                        check(
                            core._render(mat, s),
                            i,
                            r["kind"] + r["mask"],
                            j,
                            r["reader"][j],
                        )
            node.stdin.close()


if __name__ == "__main__":
    run()
