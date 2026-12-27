"""Linux process high-water RSS in KiB, including generation and export."""

from pathlib import Path
import sys, resource, time

build, fmt, size = sys.argv[1:]
dest = Path("build/perf") / build if build != "after" else Path(".")
sys.path.insert(0, str(dest.resolve() / "python/src"))
from imprintqr import generate

q = generate("https://example.org/menu", "MENU")
scale = int(size) // (q.module_count + 8)
start = time.perf_counter()
file = getattr(q, "to_" + fmt)(scale=scale)
print(
    "python",
    build,
    fmt,
    scale * (q.module_count + 8),
    round((time.perf_counter() - start) * 1000),
    resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    len(file),
    sep=",",
)
