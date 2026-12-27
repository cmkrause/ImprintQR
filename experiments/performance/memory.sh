set -eu
dir=experiments/performance
{
echo runtime,build,format,side,ms,rssKiB,bytes
for size in 1024 4096; do
 for format in png svg; do
    python "$dir/export.py" "$1" "$format" "$size"
    node "$dir/export.mjs" "$1" "$format" "$size"
 done
done
} > "$dir/memory-$1.csv"
