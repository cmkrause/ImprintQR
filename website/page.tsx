"use client";

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { BackgroundMode } from "imprintqr";
import type { Job, Reply, Preview, Warning } from "./worker";
import {
  defaults,
  readPreferences,
  savePreferences,
  scales,
  validColor,
  type Preferences,
} from "./preferences";
import { fileStem, importProblem } from "./files";
import examples from "./examples.json";
import { samples } from "./samples";

interface EditorLine {
  id: string;
  text: string;
  color: string;
}
const MODES: Array<{ value: BackgroundMode; label: string; description: string }> = [
  { value: "block", label: "Block", description: "One clean field behind every line" },
  { value: "lines", label: "Lines", description: "A fitted rectangle for each line" },
  { value: "outline", label: "Outline", description: "A tight silhouette around the text" },
];

// Only accept a known example ID. Never import destinations from query parameters.
const params = new URLSearchParams(location.search);
const exampleId = params.get("example");
const exampleMode = MODES.find((m) => m.value === params.get("background"))?.value;
const example = examples.find((item) => item.id === exampleId);
function Resources() {
  return (
    <div className="resources">
      {["Examples", "Guide", "Developers", "About"].map((label) => (
        <a key={label} target="_blank" rel="noopener" href={"./" + label.toLowerCase() + ".html"}>
          {label}
        </a>
      ))}
    </div>
  );
}
export default function Home() {
  const [filename, setFilename] = useState("");
  const [incoming, setIncoming] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [fileError, setFileError] = useState("");
  const fileMessage = useRef<HTMLDivElement>(null);
  const [prefs, setPrefs] = useState(readPreferences);
  const [saved, setSaved] = useState(true);
  const [colorDraft, setColorDraft] = useState(prefs.color);
  const [scale, setScale] = useState(prefs.scale);
  function updatePreferences(changes: Partial<Preferences>) {
    const next = { ...prefs, ...changes };
    setPrefs(next);
    setSaved(savePreferences(next));
  }
  function changeColor(value: string) {
    setColorDraft(value);
    if (validColor.test(value)) updatePreferences({ color: value });
  }
  const [url, setUrl] = useState(example?.data ?? "https://example.com");
  const [lines, setLines] = useState<EditorLine[]>(() =>
    example
      ? example.imprint.map((text, i) => ({ id: "example-" + i, text, color: example.colors[i] }))
      : [
          { id: "sample-1", text: "SCAN", color: prefs.color },
          { id: "sample-2", text: "ME", color: prefs.color },
        ],
  );
  const [mode, setMode] = useState<BackgroundMode>(
    example ? (exampleMode ?? (example.background as BackgroundMode)) : prefs.background,
  );
  const [result, setResult] = useState<Preview | null>(null);

  const [warning, setWarning] = useState<{
    file: File;
    reason: Warning;
  } | null>(null);
  const [recovered, setRecovered] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [editable, setEditable] = useState(prefs.editable);
  const [dirty, setDirty] = useState(false);
  const [source, setSource] = useState<Pick<
    Preview,
    "encoding" | "minVersion" | "maxVersion" | "minErrorCorrection" | "border"
  > | null>(null);
  const [plain, setPlain] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);
  const worker = useRef<Worker | null>(null);
  const revision = useRef(0);
  const pending = useRef(false);
  const [editing, setEditing] = useState(true);
  const [checking, setChecking] = useState(false);
  const ready =
    url.trim() && (plain || lines.every((line) => line.text.trim() && /^#[a-f0-9]{6}$/i.test(line.color)));

  const suggestion = plain ? "imprintqr" : fileStem(lines.map((line) => line.text).join("-"));
  const stem = fileStem(filename.trim() || suggestion);
  function run(job: Job) {
    const id = ++revision.current;
    if (pending.current) {
      // A synchronous scan cannot consume a cancellation message until it finishes.
      worker.current?.terminate();
      worker.current = null;
    }
    pending.current = true;
    setError(null);
    setBusy(job.kind !== "generate");
    setChecking(job.kind === "generate");
    function finish() {
      pending.current = false;
      setBusy(false);
      setChecking(false);
    }
    function failed() {
      if (id !== revision.current) return;
      worker.current?.terminate();
      worker.current = null;
      finish();
      setResult(null);
      setError("Studio could not start the QR processor. Reload the page or try a current browser.");
    }
    try {
      const path = document.querySelector<HTMLMetaElement>('meta[name="studio-worker"]')!.content;
      const thread = (worker.current ??= new Worker(path));
      thread.onerror = thread.onmessageerror = failed;
      thread.onmessage = ({ data }: MessageEvent<Reply>) => {
        if (data.id !== revision.current || data.id !== id) {
          if (worker.current === thread && data.id === id) pending.current = false;
          if ("preview" in data) data.preview.image.close();
          return;
        }
        finish();
        if ("error" in data) {
          if (job.kind === "open" && data.warning) setWarning({ file: job.file, reason: data.warning });
          else if (job.kind === "open") setFileError(importProblem(data.error));
          else setError(data.error);
          if (job.kind === "open" && !result) setEditing(true);
        } else if ("blob" in data && job.kind === "export") {
          const link = document.createElement("a");
          link.href = URL.createObjectURL(data.blob);
          link.download = stem + "." + job.format;
          link.click();
          setTimeout(() => URL.revokeObjectURL(link.href), 30000);
        } else if ("preview" in data) {
          const qr = data.preview;
          if (job.kind === "open") {
            const { encoding, minVersion, maxVersion, minErrorCorrection, scale, border } = qr;
            if (example) history.replaceState(null, "", location.pathname);
            setFilename(fileStem(job.file.name));
            setDirty(false);
            setScale(scale);
            setEditable(prefs.editable);
            setSource({ encoding, minVersion, maxVersion, minErrorCorrection, border });
            setRecovered(job.allowUnverified);
            setUrl(qr.data);
            setPlain(!qr.imprint);
            const i = qr.imprint;
            if (!i) {
              setMode(prefs.background);
              setLines([{ id: "first", text: "", color: prefs.color }]);
            }
            if (i) {
              setMode(i.background);
              setLines(i.text.map((text, k) => ({ id: "opened-" + k, text, color: i.colors[k] })));
            }
          }
          setResult(qr);
        }
      };
      thread.postMessage({ id, job });
    } catch {
      failed();
    }
  }

  useEffect(
    () => () => {
      worker.current?.terminate();
      worker.current = null;
    },
    [],
  );
  useLayoutEffect(() => {
    if (!result || !canvasRef.current) return;
    const canvas = canvasRef.current;
    canvas.width = result.image.width;
    canvas.height = result.image.height;
    canvas.getContext("2d")!.drawImage(result.image, 0, 0);
    return () => result.image.close();
  }, [result]);

  useEffect(() => {
    if (!editing || !ready) return;
    const token = revision.current;
    const timer = setTimeout(
      () => {
        if (token !== revision.current) return;
        run({
          kind: "generate",
          options: {
            ...source,
            scale,
            data: url,
            imprint: plain
              ? null
              : {
                  type: "text",
                  text: lines.map((l) => l.text),
                  colors: lines.map((l) => l.color),
                  background: mode,
                },
          },
        });
      },
      dirty ? 250 : 0,
    );
    return () => clearTimeout(timer);
  }, [editing, ready, url, lines, mode, plain, source, dirty, scale]);

  function requestOpen(files: FileList) {
    if (busy || dialog.current?.open || !files.length) return;
    setWarning(null);
    setFileError("");
    const file = files[0];
    if (files.length !== 1) return setFileError("Open one design at a time.");
    if (!/\.(png|svg)$/i.test(file.name) && !["image/png", "image/svg+xml"].includes(file.type))
      return setFileError("Choose an editable ImprintQR PNG or SVG file.");
    if (file.size > 16777216) return setFileError("Choose a PNG or SVG no larger than 16 MiB.");
    if (!file.size) return setFileError("This file is empty. Choose the original download.");
    if (dirty) {
      setIncoming(file);
      show("Open design");
    } else openDesign(file);
  }
  useEffect(() => {
    function over(event: DragEvent) {
      if (!event.dataTransfer?.types.includes("Files")) return;
      event.preventDefault();
      const allowed = !busy && !dialog.current?.open;
      event.dataTransfer.dropEffect = allowed ? "copy" : "none";
      setDragging(allowed);
    }
    function leave(event: DragEvent) {
      if (!event.relatedTarget) setDragging(false);
    }
    function drop(event: DragEvent) {
      setDragging(false);
      if (!event.dataTransfer?.types.includes("Files")) return;
      event.preventDefault();
      requestOpen(event.dataTransfer.files);
    }
    window.addEventListener("dragover", over);
    window.addEventListener("dragleave", leave);
    window.addEventListener("drop", drop);
    return () => {
      window.removeEventListener("dragover", over);
      window.removeEventListener("dragleave", leave);
      window.removeEventListener("drop", drop);
    };
  });
  useEffect(() => {
    if (warning || fileError) fileMessage.current?.focus();
  }, [warning, fileError]);

  function openDesign(file: File, allowUnverified = false) {
    if (busy) return;
    setEditing(false);
    setWarning(null);
    setFileError("");
    run({ kind: "open", file, allowUnverified });
  }
  function download(format: "png" | "svg") {
    if (result && !busy) run({ kind: "export", format, metadata: editable, revision: result.revision });
  }
  function updateLine(id: string, field: "text" | "color", value: string) {
    setLines((current) => current.map((line) => (line.id === id ? { ...line, [field]: value } : line)));
  }
  function focusLine(index: number) {
    requestAnimationFrame(() => document.querySelectorAll<HTMLInputElement>(".line .letter")[index]?.focus());
  }
  function addLine() {
    setLines((current) => [
      ...current,
      { id: String(nextId.current++), text: "", color: current.at(-1)?.color ?? prefs.color },
    ]);
  }
  function removeLine(id: string) {
    setLines((current) => (current.length === 1 ? current : current.filter((line) => line.id !== id)));
  }
  const nextId = useRef(1);
  const dialog = useRef<HTMLDialogElement>(null);
  const [panel, setPanel] = useState("Help");
  const preview = useRef<HTMLElement>(null);
  function show(name: string) {
    setColorDraft(prefs.color);
    setPanel(name);
    dialog.current?.showModal();
    if (dialog.current) dialog.current.scrollTop = 0;
  }
  function changed() {
    ++revision.current;
    setEditing(true);
    setChecking(false);
    setResult(null);
    setError(null);
    setWarning(null);
    setFileError("");
    setDirty(true);
  }
  function reset() {
    dialog.current?.close();
    changed();
    setDirty(false);
    if (example) history.replaceState(null, "", location.pathname);
    setFilename("");
    setUrl("");
    setSource(null);
    setRecovered(false);
    setPlain(false);
    setMode(prefs.background);
    setScale(prefs.scale);
    setEditable(prefs.editable);
    setLines([{ id: "first", text: "", color: prefs.color }]);
    document.getElementById("destination")?.focus();
  }
  function move(i: number, delta: number) {
    changed();
    const copy = [...lines];
    [copy[i], copy[i + delta]] = [copy[i + delta], copy[i]];
    setLines(copy);
    focusLine(i + delta);
  }
  return (
    <div className="shell">
      {dragging && <div className="drop-target">Drop one editable PNG or SVG to open</div>}
      <header>
        <button className="brand" onClick={() => show("ImprintQR")} aria-label="Enlarge ImprintQR logo">
          <img src="./logo.svg?v=outline" width="66" height="66" alt="" />
        </button>
        <h1>ImprintQR Studio</h1>
        <nav aria-label="Design actions">
          <button
            disabled={busy}
            title="New design"
            aria-label="New design"
            onClick={() => (dirty || source ? show("New design") : reset())}
          >
            <Icon id="plus" />
            <span>New</span>
          </button>
          <button
            disabled={busy}
            title="Open editable PNG or SVG"
            aria-label="Open editable PNG or SVG"
            onClick={() => fileInput.current?.click()}
          >
            <Icon id="open" />
            <span>Open</span>
          </button>
          <button aria-label="Help" title="Help" onClick={() => show("Help")}>
            <Icon id="help" />
          </button>
          <button aria-label="Settings" title="Settings" onClick={() => show("Settings")}>
            <Icon id="settings" />
          </button>
        </nav>
        <input
          ref={fileInput}
          hidden
          type="file"
          accept=".png,.svg"
          onChange={(e) => {
            if (e.target.files) requestOpen(e.target.files);
            e.target.value = "";
          }}
        />
      </header>
      <main>
        <form onSubmit={(e) => e.preventDefault()}>
          <fieldset disabled={busy}>
            {(warning || fileError) && (
              <div ref={fileMessage} tabIndex={-1}>
                {fileError && (
                  <div role="alert" className="import-warning">
                    {fileError}{" "}
                    <button type="button" onClick={() => setFileError("")}>
                      Dismiss
                    </button>
                  </div>
                )}
                {warning && (
                  <div className="import-warning" role="alert">
                    <strong>
                      {warning.reason.decoded !== undefined
                        ? "Import blocked. Destinations differ."
                        : "Original QR could not be verified."}
                    </strong>
                    {warning.reason.decoded !== undefined && (
                      <p>
                        Encoded destination<code>{warning.reason.decoded}</code>
                      </p>
                    )}
                    <p>
                      Stored destination<code>{warning.reason.stored}</code>
                    </p>
                    {warning.reason.decoded === undefined && (
                      <>
                        <p>
                          Only continue if you trust these settings. Studio will generate a new QR from the
                          stored destination.
                        </p>
                        <button type="button" onClick={() => void openDesign(warning.file, true)}>
                          Import unverified settings only
                        </button>
                      </>
                    )}
                    <button type="button" onClick={() => setWarning(null)}>
                      Dismiss
                    </button>
                  </div>
                )}
              </div>
            )}
            {recovered && (
              <p className="file-note" role="status">
                Recovered settings only. The original QR was unreadable. Validation applies to the new QR.
              </p>
            )}
            <label className="title" htmlFor="destination">
              Destination
            </label>
            <textarea
              id="destination"
              rows={2}
              required
              placeholder="Enter a URL or text"
              spellCheck={false}
              value={url}
              onChange={(e) => {
                changed();
                setUrl(e.target.value);
              }}
            />
            <div className="row section">
              <h2>Imprint</h2>
              <label className="toggle">
                <input
                  type="checkbox"
                  role="switch"
                  checked={!plain}
                  onChange={(e) => {
                    changed();
                    setPlain(!e.target.checked);
                  }}
                />
                Show lettering
              </label>
            </div>
            {!plain ? (
              <>
                <div className="lines">
                  {lines.map((l, i) => (
                    <div key={l.id} className="line">
                      <input
                        className="letter"
                        aria-label={"Line " + (i + 1)}
                        placeholder={"Line " + (i + 1)}
                        value={l.text}
                        required
                        onChange={(e) => {
                          changed();
                          updateLine(l.id, "text", e.target.value);
                        }}
                      />
                      <div className="color">
                        <input
                          type="color"
                          aria-label={"Pick color for line " + (i + 1)}
                          value={/^#[a-f0-9]{6}$/i.test(l.color) ? l.color : "#000000"}
                          onChange={(e) => {
                            changed();
                            updateLine(l.id, "color", e.target.value);
                          }}
                        />
                        <input
                          className="hex"
                          aria-label={"Hex color for line " + (i + 1)}
                          value={l.color}
                          aria-invalid={!validColor.test(l.color)}
                          aria-describedby={!validColor.test(l.color) ? "color-hint" : undefined}
                          pattern="#[a-fA-F0-9]{6}"
                          title="Use # followed by six hexadecimal digits"
                          maxLength={7}
                          required
                          onChange={(e) => {
                            changed();
                            updateLine(l.id, "color", e.target.value);
                          }}
                        />
                      </div>
                      <button
                        type="button"
                        aria-label={`Move line ${i + 1} up`}
                        title="Move up"
                        disabled={i === 0}
                        onClick={() => move(i, -1)}
                      >
                        <Icon id="up" />
                      </button>
                      <button
                        type="button"
                        aria-label={`Move line ${i + 1} down`}
                        title="Move down"
                        disabled={i === lines.length - 1}
                        onClick={() => move(i, 1)}
                      >
                        <Icon id="down" />
                      </button>
                      <button
                        type="button"
                        title="Remove line"
                        aria-label={`Remove line ${i + 1}`}
                        disabled={lines.length === 1}
                        onClick={() => {
                          changed();
                          removeLine(l.id);
                          focusLine(Math.min(i, lines.length - 2));
                        }}
                      >
                        <Icon id="delete" />
                      </button>
                    </div>
                  ))}
                </div>
                {lines.some((l) => !validColor.test(l.color)) && (
                  <p id="color-hint" className="error" role="alert">
                    Use # and six hexadecimal digits, like #202020.
                  </p>
                )}
                <button
                  type="button"
                  className="add"
                  onClick={() => {
                    changed();
                    addLine();
                    focusLine(lines.length);
                  }}
                >
                  <Icon id="plus" />
                  Add line
                </button>
                <fieldset className="section">
                  <legend>Text background</legend>
                  <p className="sample-key">Highlighted areas will be white in your QR code.</p>
                  <div className="modes">
                    {MODES.map((item) => (
                      <label key={item.value} title={item.description}>
                        <input
                          type="radio"
                          name="mode"
                          aria-description={item.description}
                          value={item.value}
                          checked={mode === item.value}
                          onChange={() => {
                            changed();
                            setMode(item.value);
                          }}
                        />
                        <Sample mode={item.value} />
                        {item.label}
                      </label>
                    ))}
                  </div>
                </fieldset>
              </>
            ) : (
              <p>A standard QR code will encode your destination without lettering.</p>
            )}
            {source && (
              <p>
                Using saved design settings.{" "}
                <button
                  type="button"
                  className="link"
                  onClick={() => {
                    changed();
                    setSource(null);
                    setScale(prefs.scale);
                  }}
                >
                  Use defaults
                </button>
              </p>
            )}
            <button
              type="button"
              className="primary generate"
              disabled={!result}
              onClick={() => {
                preview.current?.focus({ preventScroll: true });
                preview.current?.scrollIntoView({ block: "start" });
              }}
            >
              {checking ? "Checking…" : "View preview"}
              <Icon id="arrow" />
            </button>
          </fieldset>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
        </form>
        <aside tabIndex={-1} ref={preview} aria-label="Preview">
          <div className="row">
            <h2>Preview</h2>
            <span role="status">
              {busy || checking ? (
                "Working…"
              ) : result ? (
                <>
                  <Icon id="check" />
                  Validated
                </>
              ) : null}
            </span>
          </div>
          <div className="art">
            {result ? (
              <canvas ref={canvasRef} aria-label="Generated QR code" />
            ) : (
              <p>
                {busy || checking
                  ? "Checking the QR code…"
                  : error || warning || fileError
                    ? "Preview unavailable."
                    : !url.trim()
                      ? "Enter a destination to preview your code."
                      : !ready
                        ? "Complete each line and color to preview your code."
                        : "Updating preview…"}
              </p>
            )}
          </div>
          {result && (
            <>
              <div className="row export">
                <label title="Save settings inside the image so you can reopen it in Studio.">
                  <input
                    type="checkbox"
                    disabled={busy}
                    checked={editable}
                    onChange={(e) => setEditable(e.target.checked)}
                  />
                  Editable file
                </label>
                <select
                  className="output-size"
                  aria-label="Current export size"
                  disabled={busy}
                  value={scale}
                  onChange={(e) => {
                    changed();
                    setScale(Number(e.target.value));
                  }}
                >
                  {Array.from(new Set([...scales, scale]))
                    .sort((a, b) => a - b)
                    .map((n) => {
                      const pixels = (result.moduleCount + 2 * result.border) * n;
                      return (
                        <option key={n} value={n} disabled={pixels > 8192}>
                          {pixels} × {pixels} px
                        </option>
                      );
                    })}
                </select>
              </div>
              <label className="file-name">
                File name
                <input
                  disabled={busy}
                  placeholder={suggestion}
                  value={filename}
                  maxLength={80}
                  onChange={(e) => setFilename(e.target.value)}
                  onBlur={() => {
                    if (filename) setFilename(stem);
                  }}
                />
              </label>
              <div className="downloads">
                {(["png", "svg"] as const).map((fmt) => (
                  <button key={fmt} disabled={busy} onClick={() => download(fmt)}>
                    <Icon id="download" />
                    Download {fmt.toUpperCase()}
                  </button>
                ))}
              </div>
              <p className="save-note">
                {editable
                  ? "Includes settings so you can reopen this design."
                  : "Image only. Studio cannot reopen it for editing."}
              </p>
              <p className="save-note">
                {result.scale < 4 && "This export is below 4 pixels per module. "}
                For screens, start at {result.recommendedPixels} px wide including the border.
                Try {result.preferredPixels} px for more detail. Test at the intended distance.
              </p>
              {prefs.details && (
                <dl>
                  {Object.entries({
                    "QR version": result.version,
                    "Error correction": result.errorCorrection,
                    Mask: result.mask,
                    Matrix: result.moduleCount + " × " + result.moduleCount,
                    "Damaged codewords": result.diagnostics.damagedCodewords,
                    "Export px/module": result.scale,
                    "Nominal reserve": result.diagnostics.weakestMargin ?? "—",
                    "Minimum reserve": result.diagnostics.minimumReserve ?? "—",
                    "Alignment changes": result.diagnostics.alignmentChanges,
                    "Encoding recovery": result.diagnostics.encodingRecovered ? "Yes" : "No",
                    Algorithm: result.algorithmVersion,
                  }).map(([k, v]) => (
                    <div key={k}>
                      <dt>{k}</dt>
                      <dd>{v}</dd>
                    </div>
                  ))}
                </dl>
              )}
            </>
          )}
        </aside>
      </main>
      <footer>
        <span>
          <Icon id="lock" />
          Your designs stay in this browser.
        </span>
        <Resources />
      </footer>
      <dialog
        onClose={() => {
          if (!dialog.current?.open) setIncoming(null);
        }}
        ref={dialog}
        aria-labelledby="dialog-title"
      >
        <div className="row">
          <h2 id="dialog-title">{panel}</h2>
          <button aria-label="Close" onClick={() => dialog.current?.close()}>
            <Icon id="close" />
          </button>
        </div>
        {panel === "Settings" ? (
          <div className="preferences">
            <label className="toggle setting">
              Show technical details
              <input
                type="checkbox"
                role="switch"
                checked={prefs.details}
                onChange={(e) => updatePreferences({ details: e.target.checked })}
              />
            </label>
            <p>Show QR version and scan details below the downloads.</p>
            <h3>New designs</h3>
            <p>Applies when you choose New or reload Studio.</p>
            <label className="pref-row">
              Text background
              <select
                value={prefs.background}
                onChange={(e) => updatePreferences({ background: e.target.value as BackgroundMode })}
              >
                {MODES.map((m) => (
                  <option key={m.value} value={m.value}>
                    {m.label}
                  </option>
                ))}
              </select>
            </label>
            <div className="pref-row">
              <label htmlFor="default-color">Lettering color</label>
              <div className="color">
                <input
                  id="default-color"
                  type="color"
                  value={prefs.color}
                  onChange={(e) => changeColor(e.target.value)}
                />
                <input
                  className="hex"
                  aria-label="Default hex color"
                  value={colorDraft}
                  maxLength={7}
                  onChange={(e) => changeColor(e.target.value)}
                  onBlur={() => setColorDraft(prefs.color)}
                  aria-invalid={!validColor.test(colorDraft)}
                />
              </div>
            </div>
            {!validColor.test(colorDraft) && (
              <p role="alert">Use # and six hexadecimal digits, like #202020.</p>
            )}
            <label className="pref-row">
              Export size
              <select
                value={prefs.scale}
                onChange={(e) => updatePreferences({ scale: Number(e.target.value) })}
              >
                {scales.map((n) => (
                  <option key={n} value={n}>
                    {n} px / square
                  </option>
                ))}
              </select>
            </label>
            <p>Larger values increase PNG resolution. Opened designs keep their saved size.</p>
            <label className="toggle pref-row">
              Editable files by default
              <input
                type="checkbox"
                role="switch"
                checked={prefs.editable}
                onChange={(e) => updatePreferences({ editable: e.target.checked })}
              />
            </label>
            <p>Save the destination and settings in the file so Studio can reopen it.</p>
            <div className="pref-footer">
              <button
                className="link"
                onClick={() => {
                  updatePreferences(defaults);
                  setColorDraft(defaults.color);
                }}
              >
                Restore defaults
              </button>
              <button className="primary" onClick={() => dialog.current?.close()}>
                Done
              </button>
            </div>
            <p role="status">
              {saved
                ? "Saved automatically in this browser."
                : "Storage unavailable. Changes last until you reload."}
            </p>
          </div>
        ) : panel === "ImprintQR" ? (
          <>
            <img className="large" alt="QR code containing the text ImprintQR" src="./logo.svg?v=outline" />
            <p>
              Scan the logo to read the text <strong>ImprintQR</strong>.
            </p>
          </>
        ) : panel === "Open design" && incoming ? (
          <>
            <p>
              Replace your edits with <strong className="incoming">{incoming.name}</strong>? Download the
              current design first to keep a copy.
            </p>
            <div className="row">
              <button onClick={() => dialog.current?.close()}>Cancel</button>
              <button
                className="primary"
                onClick={() => {
                  dialog.current?.close();
                  openDesign(incoming);
                }}
              >
                Open file
              </button>
            </div>
          </>
        ) : panel === "New design" ? (
          <>
            <p>Clear this design and start again? Download it first to keep a copy.</p>
            <button className="primary" onClick={reset}>
              Start new design
            </button>
          </>
        ) : (
          <>
            <Resources />
            <h3>Make a QR code</h3>
            <p>
              Enter a destination, then add the words people will see. Turn off lettering for a standard code.
              The preview updates automatically when you pause typing.
            </p>
            <h3>Choose a background</h3>
            {MODES.map((m) => (
              <p key={m.value}>
                <strong>{m.label}.</strong> {m.description}.
              </p>
            ))}
            <h3>Save and reopen</h3>
            <p>
              Use PNG for screens or SVG for printing. An editable file includes the destination and design
              settings. Choose Open or drop one editable PNG or SVG onto Studio (up to 16 MiB). Check the
              destination before sharing.
            </p>
            <p>
              Studio checks that the generated code decodes in this browser. Test it on your phone at its
              intended size before distributing it.
            </p>
            <p>
              Lettering uses <a href="https://github.com/Gissio/font_Tiny5">Tiny5</a> under the SIL Open Font
              License.
            </p>
          </>
        )}
      </dialog>
    </div>
  );
}
const icons = {
  plus: "M12 5v14M5 12h14",
  open: "M3 18V5h7l2 3h8v3M3 19l3-8h16l-3 8z",
  help: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M9 9a3 3 0 1 1 4 3c-1 .5-1 1-1 2M12 17h.01",
  settings:
    "M5 6h-2m18 0H11M3 12h10m6 0h2M3 18h2m6 0h10M11 6a3 3 0 1 1-6 0 3 3 0 1 1 6 0M19 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0M11 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
  up: "M6 15l6-6 6 6",
  down: "M6 9l6 6 6-6",
  delete: "M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7",
  close: "M6 6l12 12M6 18L18 6",
  arrow: "M4 12h16m-6-6 6 6-6 6",
  check: "M4 12l5 5L20 6",
  download: "M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
  lock: "M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3",
};
function Icon({ id }: { id: keyof typeof icons }) {
  return (
    <svg
      aria-hidden="true"
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={icons[id]} />
    </svg>
  );
}
function Sample({ mode }: { mode: BackgroundMode }) {
  const rows = samples[mode];
  return (
    <svg aria-hidden="true" viewBox={`0 0 ${rows[0].length} ${rows.length}`} shapeRendering="crispEdges">
      {["#", "+", "X"].map((pixel) => (
        <path
          key={pixel}
          fill={pixel === "#" ? "#747474" : pixel === "+" ? "var(--highlight)" : "#101010"}
          d={rows
            .map((row, y) => [...row].map((cell, x) => (cell === pixel ? `M${x} ${y}h1v1h-1z` : "")).join(""))
            .join("")}
        />
      ))}
    </svg>
  );
}
