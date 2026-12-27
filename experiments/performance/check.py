"""Compare all development profiles with the reference implementation, in isolated processes."""

import json, sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

build = sys.argv[1]
dest = Path("build/perf/base") if build == "base" else Path(".")
sys.path.insert(0, str(dest.resolve() / "python/src"))
from imprintqr import generate

folder = Path("build/perf/compare")
folder.mkdir(exist_ok=True, parents=True)
root = Path(__file__).parent.parent / "resilience"


def run(c):
    i = c["id"]
    opts = {k: c[k] for k in ("data", "imprint", "colors", "background")}
    for profile in ["fast", "resilient"]:
        q = generate(**opts, profile=profile)
        result = [
            q.version,
            q.error_correction,
            q.mask,
            q.diagnostics.weakest_margin,
            q.diagnostics.damaged_codewords,
            q.attempts,
            q.matrix,
        ]
        ref = folder / f"{profile}{i}.json"
        content = json.dumps(result)
        if build == "base":
            ref.write_text(content)
        else:
            assert content == ref.read_text(), (profile, i)


if __name__ == "__main__":
    cases = list(map(json.loads, (root / "development.jsonl").read_text().splitlines()))
    assert len(cases) == 216
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(run, cases))
    print(build, len(cases) * 2)
