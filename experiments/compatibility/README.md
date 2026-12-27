# Phase 3E.5a · Reader compatibility

The two [historical ZBar failures](../validation/README.md) are reproducible. For both and six related payloads, a small search found grids that returned the exact destination on every clean check. This is a feasibility result. The search used the readers to pick winners, so these eight examples cannot estimate future success. No production code, defaults or release criteria changed.

## Historical panel

Each cell shows exact clean reads out of **216**, then exact simulated reads out of **1,152**. We reconstructed both strict Python outputs from the recorded version, level and mask and compared their RGB grids with the original run. The plain control removes only the resilient imprint. The two implementations agreed in 3E.5. Counting their duplicate grids twice would add no evidence.

| Reader | Resilient | Fast | Plain |
|---|---:|---:|---:|
| ZXing C++ | 216 / 1136 | 216 / 1137 | 216 / 1146 |
| ZBar | 210 / 884 | 210 / 872 | 216 / 1086 |
| OpenCV | 190 / 428 | 183 / 381 | 213 / 834 |
| OpenCV ArUco | 193 / 323 | 188 / 281 | 216 / 697 |
| WeChat QR via OpenCV | 212 / 1150 | 209 / 1152 | 209 / 1152 |
| ZXing Java | 213 / 963 | 213 / 960 | 214 / 966 |
| jsQR | 216 / 1051 | 216 / 1051 | 216 / 1079 |
| ZXing JS | 207 / 951 | 207 / 946 | 209 / 953 |
| @nuintun/qrcode | 170 / 891 | 170 / 895 | 180 / 932 |
| qr | 216 / 967 | 216 / 966 | 216 / 1004 |
| qrcode-reader | 190 / 872 | 183 / 866 | 186 / 755 |
| Quirc | 216 / 506 | 216 / 510 | 216 / 563 |

Across all 12 configurations at all three clean sizes, 37/72 resilient, 34/72 fast and 46/72 plain designs passed. OpenCV variants share decoding logic and ZXing ports are related. These counts describe a demanding intersection of software checks, with no weighting by camera usage. Fast and resilient each win some comparisons.

Exact text matters. All 36 clean Unicode checks on each arm returned different text with @nuintun/qrcode. A trace of case 4 showed UTF-8 interpreted as Latin-1. The legacy qrcode-reader returned different text on case 5 at all three clean scales in both imprinted arms. Keep mismatches separate from missed reads and investigate character encoding and the legacy result before making compatibility claims. No URL normalization or fallback decoding was used.

## Mechanism and alternatives

Replica 0 is historical. Replicas 1–3 replace the repeated token with a seeded token of the same length for each URL family. Each retains TEST, its line background and original color. These are deliberately narrow diagnostics. The families differ in multiple ways, so differences cannot be attributed to color alone.

At eight pixels per module, diagnosis.csv covers 1,408 grids including controls. We tried all eight masks and fitting levels at versions 7–10 and 14 for black case 32, and 11–14 for orange case 35. For centered designs with at least one spare correctable codeword in every block, ZBar read **0/223** black cases at versions 7–10 and **35/160** orange cases at versions 11–13. At version 14 it read all 192 eligible centered grids across both families. More correction alone was insufficient.

The central alignment pattern lost 9 or 17 binary modules respectively. With only that central patch copied onto plain level-L grids at the original versions, ZBar read 32/32 in each family, just like the plain controls. This rules out that patch alone as a sufficient explanation in those examples. At version 9 for black and 11 for orange, moving the complete imprint down eight modules gave 32/32 ZBar reads each at L. Movement also changes affected codewords. At version 7 that large shift failed the reserve on every black example. No pattern was restored through lettering.

| Eight diagnostic payloads | Clean exact / 288 | Simulated exact / 1,536 |
|---|---:|---:|
| Original version, centered L, ranked by reserve then damage then mask | 236 | 857 |
| Version 14, centered M, same ranking | 262 | 615 |
| Nearby search using clean readers | 288 | 876 |

The first row reproduces the original two selections and applies a diagnostic ranking to the six replicas. Version 14 removes the central pattern but also changes density and correction. At fixed physical width a larger version makes every letter smaller. Avoid unconditional growth.

The nearby search tries L, original version then one larger, centered then one or two modules horizontally or vertically. It sorts masks by greatest minimum reserve, fewest damaged codewords and mask index. It screens ZBar and both OpenCV detectors at 8, then tests the full clean panel, stopping at the first unanimous pass. It examined 3–27 eligible grids per payload. Two stayed centered, five moved one module horizontally and one moved two. Three grew one version. Original 32 used version 8, mask 1, one left. Original 35 kept version 11 and mask 0, one right. The verification script checks every required foreground and background pixel and replays all 288 clean reads.

The simulated gain was uneven. ZBar rose from 25 to 32 of 128, Java fell from 88 to 82, and each OpenCV detector reached only 1/128. Do not ship a twelve-reader dependency or infer physical reliability. Next compare a portable, centered-first rule with bounded offsets, review visual balance and lettering at fixed output width, and assess Unicode separately. Preserve both profiles for comparison. Require new independent cases and physical scans before generalizing.

## Reproduction

Run from the repository root on Linux with Python 3.12, Node 24, OpenJDK 21 and system libzbar. Use an isolated environment. Optional original RGBA files from 3E.5 enable identity assertions. WeChat uses no external neural models. The Java core jar comes from the Python zxing package.

```sh
export PYTHONPATH=python/src
python -m pip install qrcode==8.3.1 segno==1.6.6 pillow==13.0.0 numpy==2.3.5 zxing-cpp==3.2.2 pyzbar==0.1.9 opencv-contrib-python-headless==5.1.0.95 zxing==1.0.4 JPype1==1.8.1
python -m pip install 'cmake<4' ninja scikit-build-core==0.10.7 scikit-build==0.18.1 'pybind11<3'
python -m pip install --no-build-isolation pyquirc==0.2.0.post1
npm install --prefix build/compat jsqr@1.4.0 @zxing/library@0.23.0 @nuintun/qrcode@5.1.0 qr@0.7.2 qrcode-reader@1.0.4
cp experiments/compatibility/readers.mjs build/compat/
for script in panel extra diagnose alternatives nearby report; do
  python experiments/compatibility/"$script".py || exit 1
done
```

Join panel.csv and quirc.csv by id and mode. Each string starts with clean 4, 8 and 16 pixels/module, then [the 16 paired simulations](../resilience/sweep.py) from scale 8 with sample index 70000 + id + 100 × replica. Each size (random module pitch, then fixed 144 pixels) tests registration, blur, perspective, dark spread, light spread, motion, uneven lighting and noisy JPEG. A 1 means exact, 0 no result including caught JS errors, X nonmatching output and E OpenCV error. TRACE_QR=1 logs JS mismatch prefixes for synthetic diagnostics. In diagnosis.csv scores instead represent ZBar, OpenCV and ArUco at scale 8, with D indicating detection without text. centerFlips describes the centered imprint even on control rows. Negative or zero margins are diagnostic only. In alternatives.csv missing combinations had no eligible mask. All CSV scores must be read as strings to preserve leading zeros.
