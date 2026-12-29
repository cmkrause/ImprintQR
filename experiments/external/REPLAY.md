# Reproduction and attribution

## Offline check

From this directory, run `python report.py` with assertions enabled and Python 3.12. It checks coverage, recomputes the paired summaries and counts returned nonmatching strings. No images or external dependencies are needed for the saved results. The following instructions are only for fresh measurements. Use a scratch copy of this directory for outputs, keep the sibling variants folder available, and compare with the original results. Inputs contain third-party text. No QR destinations need to be opened.

## Sources and environment

- [ImprintQR 0.7 at aa7d325](https://github.com/cmkrause/ImprintQR/commit/aa7d3253604b8a3562387bd6acfb99f02e231c67). Python 3.12.16, qrcode 8.3.1, segno 1.6.6, zxing-cpp 3.2.2 and Pillow 13.0.0. Set PYTHONPATH to the checkout's python/src, with these versions installed. The application never imports OpenQR code.
- Sam Moreton, OpenQR Research, [Decoder Robustness of Stylised QR Codes under Controlled Image Degradation](https://github.com/open-qr/scannability-benchmark/tree/8653cff4ff233ad64954f088160b76ae09132349), v1.1 preprint. The [protocol](https://github.com/open-qr/scannability-benchmark/blob/8653cff4ff233ad64954f088160b76ae09132349/PROTOCOL.md), harness and main results.parquet are read from this revision. The published outcomes summarized and compared in replication.csv and agreement.csv are adapted under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The upstream Apache-2.0 harness is imported separately. This independent application of its method does not imply endorsement.
- [BoofCV v3](https://github.com/paulmillr/qr-code-vectors/tree/879c6b9d1f446d0cea3a4f908077d87902eea34d/boofcv-v3/detection) photographic benchmark, hand-marked polygons. [pyqrbench](https://github.com/Lucas-Steinmann/pyqrbench/tree/80bee8d7ca15be3dfab599b4f3144010fc2c03e9) reader adapters, dataset parser and scorer. No photographs or decoded strings redistributed. This corpus overlaps the earlier archive URL sources and is used to characterize readers only.
- Separate benchmark environment with numpy 2.5.0, opencv-contrib-python-headless 4.13.0.92, Pillow 12.2.0, pyarrow 24.0.0, pyzbar 0.1.9, qrcode 8.2, segno 1.6.6, zxing-cpp 3.0.0, shapely 2.2.0, pandas 2.2.3, libzbar 0.23. OpenQR pins the GUI-enabled contrib build and a newer pandas. This run used the same OpenCV version headless, single-threaded, and Arrow for reading published labels. Exact platform-dependent reproduction is checked empirically. Install jsqr 1.4.0 and pngjs 5.0.0 in an isolated Node prefix and set NODE_PATH to its node_modules for the supplemental run.

## Fresh run

In the generator environment, run in a scratch copy of experiments/external. P is a new local output directory. Supply the private 188-row inputs.csv reconstructed via [4J.1–3](../variants/REPLAY.md) only for the full regression run. Compare baseline.csv by default. The initial freeze used --baseline and requires that file to be absent. Use --recover only when testing a prospective fallback. The checker supplements the cross-language and export checks in [ACCEPTANCE.md](ACCEPTANCE.md).

```sh
python panel.py "$P"
python audit.py "$P"
python regression.py "$INPUTS"
```

In the benchmark environment set O to the pinned OpenQR root, Q to a **disposable copy** of pyqrbench and B to boofcv-v3/detection. The optional commercial and Java adapters import eagerly. Empty the readers package initializer only in the disposable copy to import the four open readers individually. No reader or scoring implementation changed. Put the four [WeChat model files](https://github.com/WeChatCV/opencv_3rdparty/tree/wechat_qrcode) in the OpenQR harness/models directory before parallel use. Match SHA-256 against models.sha256. The benchmark environment is separate from the generator environment.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH="$O/harness:$Q/src"
export XDG_CACHE_HOME="$P/cache"
mkdir -p "$XDG_CACHE_HOME/qrbench/wechat_qrcode"
cp "$O"/harness/models/* "$XDG_CACHE_HOME/qrbench/wechat_qrcode/"
: > "$Q/src/qrbench/readers/__init__.py"
python replicate.py
python repeat.py
python compare.py "$P"
python studio.py "$P"
python photos.py "$B"
python orientation.py "$B"
python report.py
```

## Reading the files

- replication.csv contains each original cell and decoder with counts out of 16 and the indices of any changed outcomes. All 907 main cells were compared against the published per-sample labels. The separate supplementary cliff sweep, timing, model fitting and physical pilot were outside scope. repeat.py isolates the single changed cell and prints 16 OpenCV outcomes per fresh decoder instance.
- panel.csv has two designs per URL. source campaignN means line N of [campaigns.txt](../variants/campaigns.txt). Geometry and baseline hashes cover row-major RGB bytes at one pixel per module with the border. The baseline CSV references earlier trial IDs and artwork indices. The 28 smaller ceilings are deliberately constructed constraints.
- reads.csv stores one four-character result per arm in ZBar, OpenCV, WeChat, ZXing-C++ order. studio.csv uses jsQR with inversion disabled on losslessly regenerated captures. It measures the reader on Python-generated images, not the browser generation path. 1 = exact, 0 = no text returned by the adapter, X = other nonempty text. Only the first result reported by each OpenQR adapter is evaluated. cases.csv breaks down the main four by design. paired.csv includes jsQR separately. all_openqr means all four original readers exact on one image. Gains and losses are relative to M or N at the same seed.
- compare.py substitutes the source image via run.render_cell and uses OpenQR's work function for all stressed captures. Only decoding and the image are used, not the synthetic cell metadata. The 16 deterministic seeds start at 17440000 + 1000 × design ID + 100 × condition index. Order is clean, p3, p4, p6, p8, w192. Clean is one straight 4 px/module sample. Others use the upstream rotation, perspective, noise, JPEG and blur draws. Sampling width is measured before warp padding. Matched grids share dimensions, noise and transformations. At equal pitch ordinary symbols may differ in physical width and the noise array changes shape. At w192 all arms start at the same 192-pixel width including quiet zone.
- photos.csv uses normal cv2.imread and the exact pyqrbench match_image default. One-to-one matching requires intersection greater than 10% of annotated area. with_text requires a matched polygon with nonempty text, not verified content. extra counts unmatched predictions, not necessarily false positives. stored.csv retests all EXIF-6 images without auto-rotation. aligned.csv replaces only those rows in categories.csv. No outcome-based choice of orientation. OpenCV uses the multi-code API here and the single-code API in OpenQR.

For the stored-orientation sensitivity check, the 60-symbol lots/image001 job did not return all four results within six minutes. Its three individually available results are excluded alongside the missing OpenCV result to keep denominators identical. The corrected summary covers 535 photos. The as-loaded summary retains all 536. Archive the completed set separately if a fresh replay finishes this item. The scorer supports either set.
