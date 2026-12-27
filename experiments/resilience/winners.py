"""Record the production winner and first passing level. One file per design."""

from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from imprintqr import core


def select(c):
    q = core.generate(c["data"], c["imprint"], colors=c["colors"], background=c["background"])
    record = dict(
        v=q.version,
        ec=q.error_correction,
        winner=q.mask,
        valid=q.diagnostics.valid_masks,
        pixels=bytes(channel for row in q.matrix for rgb in row for channel in rgb).hex(),
    )
    Path(f"build/3e/py{c['id']}.json").write_text(json.dumps(record))


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        list(
            pool.map(
                select,
                map(
                    json.loads,
                    Path("experiments/resilience/development.jsonl")
                    .read_text(encoding="utf8")
                    .splitlines(),
                ),
            )
        )
