"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import {
  BackgroundMode,
  DestinationMismatchError,
  UnverifiedDesignError,
  load,
  drawResult,
  generate as generateQR,
  QRResult,
} from "imprintqr";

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

export default function Home() {
  const [url, setUrl] = useState("https://example.com");
  const [lines, setLines] = useState<EditorLine[]>([
    { id: "sample-1", text: "SCAN", color: "#202020" },
    { id: "sample-2", text: "ME", color: "#202020" },
  ]);
  const [mode, setMode] = useState<BackgroundMode>("outline");
  const [result, setResult] = useState<QRResult | null>(null);

  const [warning, setWarning] = useState<{
    file: File;
    reason: DestinationMismatchError | UnverifiedDesignError;
  } | null>(null);
  const [recovered, setRecovered] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const scrollAfterGeneration = useRef(false);
  const autoStarted = useRef(false);

  const [editable, setEditable] = useState(true);
  const [source, setSource] = useState<QRResult | null>(null);
  const [plain, setPlain] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);
  const generate = useCallback(async () => {
    if (busy) return;
    setWarning(null);
    setBusy(true);
    setError(null);

    try {
      const build = source ? source.regenerate.bind(source) : generateQR;
      setResult(
        await build({
          data: url,
          imprint: plain
            ? null
            : {
                type: "text",
                text: lines.map((line) => line.text),
                colors: lines.map((line) => line.color),
                background: mode,
              },
        }),
      );
    } catch (caught) {
      scrollAfterGeneration.current = false;
      setResult(null);
      setError(caught instanceof Error ? caught.message : "The QR code could not be generated.");
    } finally {
      setBusy(false);
    }
  }, [url, lines, mode, source, plain]);

  useEffect(() => {
    if (result && canvasRef.current) {
      drawResult(canvasRef.current, result);
      if (scrollAfterGeneration.current && matchMedia("(max-width: 850px)").matches)
        preview.current?.scrollIntoView({ block: "nearest" });
      scrollAfterGeneration.current = false;
    }
  }, [result]);
  useEffect(() => {
    if (!autoStarted.current) {
      autoStarted.current = true;
      void generate();
    }
  }, [generate]);

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!busy) {
      scrollAfterGeneration.current = true;
      void generate();
    }
  }
  function updateLine(id: string, field: "text" | "color", value: string) {
    setLines((current) => current.map((line) => (line.id === id ? { ...line, [field]: value } : line)));
  }
  function addLine() {
    setLines((current) => [
      ...current,
      { id: String(nextId.current++), text: "", color: current.at(-1)?.color ?? "#202020" },
    ]);
  }
  function removeLine(id: string) {
    setLines((current) => (current.length === 1 ? current : current.filter((line) => line.id !== id)));
  }
  async function openDesign(file: File, allowUnverified = false) {
    setResult(null);
    setRecovered(false);
    if (busy) return;
    setWarning(null);
    setBusy(true);
    setError(null);

    try {
      const qr = await load(file, { allowUnverified });
      setRecovered(allowUnverified);
      setSource(qr);
      setResult(qr);
      setUrl(qr.data);
      setPlain(!qr.imprint);
      const i = qr.imprint;
      if (i) {
        setMode(i.background);
        setLines(i.text.map((text, k) => ({ id: "opened-" + k, text, color: i.colors[k] })));
      }
    } catch (e) {
      if (e instanceof DestinationMismatchError || e instanceof UnverifiedDesignError)
        setWarning({ file, reason: e });
      else setError(e instanceof Error ? e.message : "Cannot open this design.");
    } finally {
      setBusy(false);
    }
  }

  async function download(format: "png" | "svg") {
    if (!result || busy) return;
    setBusy(true);
    setError(null);
    try {
      const options = { metadata: editable };
      const blob =
        format === "png"
          ? new Blob([await result.toPNG(options)], { type: "image/png" })
          : new Blob([result.toSVG(options)], { type: "image/svg+xml" });
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = "imprintqr." + format;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 30000);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Export failed.");
    } finally {
      setBusy(false);
    }
  }
  const nextId = useRef(1);
  const dialog = useRef<HTMLDialogElement>(null);
  const [panel, setPanel] = useState("Help");
  const [details, setDetails] = useState(() => {
    try {
      return localStorage.getItem("imprintqr.details") === "yes";
    } catch {
      return false;
    }
  });
  const [dirty, setDirty] = useState(false);
  const preview = useRef<HTMLElement>(null);
  function show(name: string) {
    setPanel(name);
    dialog.current?.showModal();
  }
  function changed() {
    setResult(null);
    setError(null);
    setWarning(null);
    setDirty(true);
  }
  function reset() {
    dialog.current?.close();
    changed();
    setDirty(false);
    setUrl("");
    setSource(null);
    setRecovered(false);
    setPlain(false);
    setMode("block");
    setLines([{ id: "first", text: "", color: "#000000" }]);
    document.getElementById("destination")?.focus();
  }
  function move(i: number, delta: number) {
    changed();
    const copy = [...lines];
    [copy[i], copy[i + delta]] = [copy[i + delta], copy[i]];
    setLines(copy);
  }
  const side = result && (result.moduleCount + 2 * result.border) * result.scale;
  return (
    <div className="shell">
      <header>
        <button className="brand" onClick={() => show("ImprintQR")} aria-label="Enlarge ImprintQR logo">
          <img src="./logo.svg" width="66" height="66" alt="" />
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
            const f = e.target.files?.[0];
            e.target.value = "";
            if (f && !busy) void openDesign(f);
          }}
        />
      </header>
      <main>
        <form onSubmit={submit}>
          <fieldset disabled={busy}>
            {warning && (
              <div className="import-warning" role="alert">
                <strong>
                  {warning.reason instanceof DestinationMismatchError
                    ? "Import blocked. Destinations differ."
                    : "Original QR could not be verified."}
                </strong>
                {warning.reason instanceof DestinationMismatchError && (
                  <p>
                    Encoded destination<code>{warning.reason.decoded}</code>
                  </p>
                )}
                <p>
                  Stored destination<code>{warning.reason.stored}</code>
                </p>
                {warning.reason instanceof UnverifiedDesignError && (
                  <>
                    <p>
                      Only continue if you trust these settings. Studio will generate a new QR from the stored
                      destination.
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
                        }}
                      >
                        <Icon id="delete" />
                      </button>
                    </div>
                  ))}
                </div>
                <button
                  type="button"
                  className="add"
                  onClick={() => {
                    changed();
                    addLine();
                    requestAnimationFrame(() =>
                      document.querySelector<HTMLInputElement>(".line:last-child .letter")?.focus(),
                    );
                  }}
                >
                  <Icon id="plus" />
                  Add line
                </button>
                <fieldset className="section">
                  <legend>Text background</legend>
                  <div className="modes">
                    {MODES.map((item) => (
                      <label key={item.value} title={item.description}>
                        <input
                          type="radio"
                          name="mode"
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
                  }}
                >
                  Use defaults
                </button>
              </p>
            )}
            <button className="primary generate" disabled={!url.trim()}>
              {busy ? "Working…" : "Generate QR code"}
              <Icon id="arrow" />
            </button>
          </fieldset>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
        </form>
        <aside ref={preview} aria-label="Preview">
          <div className="row">
            <h2>Preview</h2>
            <span role="status">
              {busy ? (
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
              <p>{busy ? "Checking the QR code…" : "Generate a QR code to preview it here."}</p>
            )}
          </div>
          {result && (
            <>
              <div className="row export">
                <label title="Save settings inside the image so you can reopen it in Studio.">
                  <input type="checkbox" checked={editable} onChange={(e) => setEditable(e.target.checked)} />
                  Editable file
                </label>
                <span>
                  {side} × {side} px
                </span>
              </div>
              <div className="downloads">
                {(["png", "svg"] as const).map((fmt) => (
                  <button key={fmt} disabled={busy} onClick={() => download(fmt)}>
                    <Icon id="download" />
                    Download {fmt.toUpperCase()}
                  </button>
                ))}
              </div>
              {details && (
                <dl>
                  {Object.entries({
                    "QR version": result.version,
                    "Error correction": result.errorCorrection,
                    Mask: result.mask,
                    Matrix: result.moduleCount + " × " + result.moduleCount,
                    "Damaged codewords": result.diagnostics.damagedCodewords,
                    "Minimum reserve": result.diagnostics.weakestMargin ?? "—",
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
        <div>
          <a href="https://github.com/cmkrause/ImprintQR">GitHub</a>
          <a href="./LICENSE">License</a>
          <a href="./THIRD_PARTY_NOTICES.txt">Credits</a>
        </div>
      </footer>
      <dialog ref={dialog} aria-labelledby="dialog-title">
        <div className="row">
          <h2 id="dialog-title">{panel}</h2>
          <button aria-label="Close" onClick={() => dialog.current?.close()}>
            <Icon id="close" />
          </button>
        </div>
        {panel === "Settings" ? (
          <>
            <label className="toggle setting">
              Show technical details
              <input
                type="checkbox"
                role="switch"
                checked={details}
                onChange={(e) => {
                  setDetails(e.target.checked);
                  try {
                    localStorage.setItem("imprintqr.details", e.target.checked ? "yes" : "no");
                  } catch {}
                }}
              />
            </label>
            <p>Show QR version, mask and error correction information below the downloads.</p>
          </>
        ) : panel === "ImprintQR" ? (
          <>
            <img className="large" alt="QR code containing the text ImprintQR" src="./logo.svg" />
            <p>
              Scan the logo to read the text <strong>ImprintQR</strong>.
            </p>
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
            <h3>Make a QR code</h3>
            <p>
              Enter a destination, then add the words people will see. Turn off lettering for a standard code.
              Choose Generate after making changes.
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
              settings. Use Open to recreate it here. Check the destination before sharing.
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
  return (
    <svg aria-hidden="true" width="70" height="38" viewBox="0 0 35 19" shapeRendering="crispEdges">
      {Array.from({ length: 665 }, (_, i) =>
        Math.sin(i * 37 + i * i) > 0 ? (
          <rect key={i} x={i % 35} y={Math.floor(i / 35)} width="1" height="1" fill="#999" />
        ) : null,
      )}
      <path
        fill="white"
        d={
          mode === "block"
            ? "M6 2h23v15H6z"
            : mode === "lines"
              ? "M6 2h23v8H6zM12 9h11v8H12z"
              : "M9 2h17v2h3v6h-7v7h-9v-7H6V4h3z"
        }
      />
      <path
        fill="#202020"
        d="M10 3h3v1h-2v1h2v3h-3V7h2V6h-2zM14 3h3v1h-2v3h2v1h-3zM18 8V3h3v5h-1V6h-1v2zM19 4v1h1V4zM22 8V3h1l2 3V3h1v5h-1l-2-3v3zM14 11h1l1 2 1-2h1v5h-1v-3l-1 2-1-2v3h-1zM19 11h3v1h-2v1h2v1h-2v1h2v1h-3z"
        fillRule="evenodd"
      />
    </svg>
  );
}
