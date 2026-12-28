"""Compare the two built libraries on the frozen 4H requests."""

from pathlib import Path
import base64, csv, json, subprocess, sys
from concurrent.futures import ProcessPoolExecutor

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "paired"))
from run import case, imprintqr, core


def requests():
    if "--historical" in sys.argv:
        for group in ("development", "holdout"):
            for line in (
                (root.parent / "resilience" / f"{group}.jsonl").read_text().splitlines()
            ):
                r = json.loads(line)
                yield {k: r[k] for k in ("data", "imprint", "colors", "background")}
    else:
        for i in range(1000):
            _, data, label, style, colors = case(i)
            yield dict(
                data=data, imprint=label.split("|"), colors=colors, background=style
            )


def check(shard):
    results = []
    with subprocess.Popen(
        ["node", str(root.parent / "paired/parity.mjs")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as p:
        for i, opts in enumerate(requests()):
            if i % 6 != shard:
                continue
            print(json.dumps(dict(id=i, **opts)), file=p.stdin, flush=True)
            q = imprintqr.generate(**opts)
            idx, v, e, m, b64 = json.loads(p.stdout.readline())
            assert idx == i
            pixels = core._render(q.matrix, 1, 0).convert("RGBA").tobytes()
            same = (q.version, q.error_correction, q.mask, pixels) == (
                v,
                e,
                m,
                base64.b64decode(b64),
            )
            results.append(
                (i, q.version, q.error_correction, q.mask, v, e, m, int(same))
            )
        p.stdin.close()
        assert p.wait() == 0
    return results


if __name__ == "__main__":
    name = "historical.csv" if "--historical" in sys.argv else "parity.csv"
    with ProcessPoolExecutor(6) as pool, (root / name).open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("id py_v py_ec py_mask js_v js_ec js_mask same".split())
        w.writerows(sorted(sum(pool.map(check, range(6)), [])))
