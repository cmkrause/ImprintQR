"""One generation per design and profile. Capture refusals separately."""

from pathlib import Path
import json, sys, time
from concurrent.futures import ProcessPoolExecutor

legacy = sys.argv[1] == "legacy"
sys.path.insert(
    0, str(Path("build/perf/old/python/src" if legacy else "python/src").resolve())
)
import imprintqr as qr


def run(c):
    i = c["id"]
    for mode in (
        ["legacy"]
        if legacy
        else (["fast", "resilient"] if i % 2 else ["resilient", "fast"])
    ):
        path = f"build/hold/py-{mode}-{i}"
        meta = Path(path + ".json")
        if meta.exists():
            continue
        t = time.perf_counter()
        try:
            q = qr.generate(
                **{k: c[k] for k in ["data", "imprint", "colors", "background"]},
                profile="resilient" if mode == "resilient" else "fast",
            )
        except (qr.GenerationError, qr.CapacityError) as e:
            meta.write_text(json.dumps(dict(error=str(e))))
            continue
        info = dict(
            ms=round(1000 * (time.perf_counter() - t)),
            version=q.version,
            level=q.error_correction,
            mask=q.mask,
            errors={},
        )
        if not legacy:
            info.update(
                margin=q.diagnostics.weakest_margin,
                words=q.diagnostics.damaged_codewords,
            )
        Path(path + ".rgba").write_bytes(
            bytes(k for row in q.matrix for rgb in row for k in (*rgb, 255))
        )
        for scale in range(16, 0, -1):
            for ext in ["png", "svg"]:
                try:
                    data = (
                        q.to_png(scale=scale)
                        if ext == "png"
                        else q.to_svg(scale=scale).encode()
                    )
                except qr.GenerationError as e:
                    info["errors"][str(scale) + ext] = str(e)
                    continue
                Path(f"{path}-{scale}.{ext}").write_bytes(data)
        meta.write_text(json.dumps(info))


if __name__ == "__main__":
    with ProcessPoolExecutor(1 if legacy else 2) as pool:
        list(
            pool.map(
                run,
                map(
                    json.loads,
                    Path("experiments/resilience/holdout.jsonl")
                    .read_text()
                    .splitlines(),
                ),
            )
        )
