"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import {
  BackgroundMode,
  DestinationMismatchError,
  UnverifiedDesignError,
  load,
  drawResult,
  generate as generateQR,
  GenerationProgress,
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
    { id: "sample-1", text: "IMPRINT", color: "#0054a4" },
    { id: "sample-2", text: "QR", color: "#f58220" },
  ]);
  const [resilient, setResilient] = useState(false);
  const [mode, setMode] = useState<BackgroundMode>("outline");
  const [result, setResult] = useState<QRResult | null>(null);
  const [progress, setProgress] = useState<GenerationProgress | null>(null);
  const [warning, setWarning] = useState<{
    file: File;
    reason: DestinationMismatchError | UnverifiedDesignError;
  } | null>(null);
  const [recovered, setRecovered] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const autoStarted = useRef(false);

  const [editable, setEditable] = useState(true);
  const [source, setSource] = useState<QRResult | null>(null);
  const [plain, setPlain] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);
  const generate = useCallback(async () => {
    setWarning(null);
    setBusy(true);
    setError(null);
    setProgress(null);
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
          onProgress: setProgress,
          profile: resilient ? "resilient" : "fast",
        }),
      );
    } catch (caught) {
      setResult(null);
      setError(caught instanceof Error ? caught.message : "The QR code could not be generated.");
    } finally {
      setBusy(false);
    }
  }, [url, lines, mode, resilient, source, plain]);

  useEffect(() => {
    if (result && canvasRef.current) drawResult(canvasRef.current, result);
  }, [result]);
  useEffect(() => {
    if (!autoStarted.current) {
      autoStarted.current = true;
      void generate();
    }
  }, [generate]);

  function submit(event: FormEvent) {
    event.preventDefault();
    void generate();
  }
  function updateLine(id: string, field: "text" | "color", value: string) {
    setLines((current) => current.map((line) => (line.id === id ? { ...line, [field]: value } : line)));
  }
  function addLine() {
    setLines((current) => [
      ...current,
      { id: crypto.randomUUID(), text: "NEW LINE", color: current.at(-1)?.color ?? "#0054a4" },
    ]);
  }
  function removeLine(id: string) {
    setLines((current) => (current.length === 1 ? current : current.filter((line) => line.id !== id)));
  }
  async function openDesign(file: File, allowUnverified = false) {
    setResult(null);
    setRecovered(false);
    setWarning(null);
    setBusy(true);
    setError(null);
    setProgress(null);
    try {
      const qr = await load(file, { allowUnverified });
      setRecovered(allowUnverified);
      setSource(qr);
      setResult(qr);
      setUrl(qr.data);
      setResilient(qr.profile === "resilient");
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
    if (!result) return;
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
    }
  }

  return (
    <main>
      <header className="site-header">
        <a className="wordmark" href="#top">
          <span className="mark">
            <i />
            <i />
            <i />
          </span>
          <span>ImprintQR Studio</span>
        </a>
        <span className="privacy">
          <b>●</b> Runs entirely in your browser
        </span>
      </header>

      <section className="hero" id="top">
        <div>
          <p className="eyebrow">Pixel-perfect QR lettering</p>
          <h1>
            Make the message
            <br />
            part of the code.
          </h1>
        </div>
        <p>
          Build a compact, validated QR code with exact Tiny5 lettering. Each result is decoded before you
          see it—your URL and text never leave this page.
        </p>
      </section>

      <section className="studio">
        <form className="controls" onSubmit={submit} onChange={() => setResult(null)}>
          <fieldset disabled={busy}>
            <input
              hidden
              type="file"
              ref={fileInput}
              accept=".png,.svg"
              onChange={(e) => {
                const file = e.target.files?.[0];
                e.target.value = "";
                if (file) void openDesign(file);
              }}
            />
            <button className="add" type="button" onClick={() => fileInput.current?.click()}>
              Open editable PNG or SVG
            </button>
            <p className="file-note">
              Studio checks the original QR against the saved destination, then regenerates the pattern.
              Review the destination before sharing.
            </p>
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
            {source && (
              <p className="file-note">
                Using {source.encoding} encoding, versions {source.minVersion}–{source.maxVersion}, minimum
                correction {source.minErrorCorrection}, scale {source.scale}, border {source.border}.{" "}
                <button
                  type="button"
                  onClick={() => {
                    setSource(null);
                    setResult(null);
                  }}
                >
                  Reset export and search settings
                </button>
              </p>
            )}
            <Section
              number="01"
              title="Destination"
              note="The exact value your finished QR code will open."
            />
            <label className="field-label" htmlFor="destination">
              URL or text to encode
            </label>
            <textarea
              id="destination"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              rows={3}
              spellCheck={false}
            />
            <div className="divider" />

            <Section number="02" title="Imprint" note="Each font pixel becomes one QR module." />
            <label>
              <input type="checkbox" checked={plain} onChange={(e) => setPlain(e.target.checked)} /> No
              imprint
            </label>
            {!plain && (
              <>
                <div className="line-list">
                  {lines.map((line, index) => (
                    <div className="line-editor" key={line.id}>
                      <label htmlFor={`line-${line.id}`}>Line {index + 1}</label>
                      <div className="line-inputs">
                        <input
                          id={`line-${line.id}`}
                          value={line.text}
                          onChange={(e) => updateLine(line.id, "text", e.target.value)}
                        />
                        <label className="color-control" title={`Color for line ${index + 1}`}>
                          <span className="sr-only">Color for line {index + 1}</span>
                          <input
                            type="color"
                            value={line.color}
                            onChange={(e) => updateLine(line.id, "color", e.target.value)}
                          />
                          <span>{line.color.toUpperCase()}</span>
                        </label>
                        <button
                          className="remove"
                          type="button"
                          onClick={() => {
                            removeLine(line.id);
                            setResult(null);
                          }}
                          disabled={lines.length === 1}
                          aria-label={`Remove line ${index + 1}`}
                        >
                          ×
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
                <button
                  className="add"
                  type="button"
                  onClick={() => {
                    addLine();
                    setResult(null);
                  }}
                >
                  <span>+</span> Add another line
                </button>
                <div className="divider" />

                <fieldset>
                  <legend>
                    <Section
                      number="03"
                      title="White background"
                      note="Choose how much of the QR pattern is cleared."
                    />
                  </legend>
                  <div className="mode-options">
                    {MODES.map((item) => (
                      <label key={item.value} className={mode === item.value ? "selected" : ""}>
                        <input
                          type="radio"
                          name="mode"
                          value={item.value}
                          checked={mode === item.value}
                          onChange={() => setMode(item.value)}
                        />
                        <strong>{item.label}</strong>
                        <small>{item.description}</small>
                      </label>
                    ))}
                  </div>
                </fieldset>
              </>
            )}
            <label style={{ display: "block", marginTop: 24 }}>
              <input
                type="checkbox"
                checked={resilient}
                disabled={busy}
                onChange={(event) => {
                  setResilient(event.target.checked);
                  setResult(null);
                }}
              />{" "}
              Resilient mode
              <small style={{ display: "block" }}>
                Prefer masks that leave more error correction available behind the lettering.
              </small>
            </label>
            <button className="generate" type="submit" disabled={busy}>
              <span>{busy ? "Testing candidates…" : "Generate validated QR"}</span>
              <span>{busy ? "···" : "→"}</span>
            </button>
          </fieldset>
        </form>

        <aside className="preview" aria-live="polite">
          <div className="preview-status">
            <span>
              <b /> {busy ? "Searching" : result ? "Validated" : "Ready"}
            </span>
            {busy && progress && (
              <span>
                V{progress.version} · {progress.errorCorrection} · {progress.attempts} tries
              </span>
            )}
          </div>
          <div className={`canvas-stage ${busy ? "working" : ""}`}>
            {result ? (
              <canvas ref={canvasRef} aria-label="Generated ImprintQR code" />
            ) : (
              <div className="empty">
                <i />
                <i />
                <i />
                <strong>QR</strong>
              </div>
            )}
          </div>
          {error && (
            <p className="error">
              <strong>Couldn’t complete this action.</strong>
              {error}
            </p>
          )}
          {result && (
            <>
              <dl className="stats">
                <div>
                  <dt>Version</dt>
                  <dd>{result.version}</dd>
                </div>
                <div>
                  <dt>Error correction</dt>
                  <dd>{result.errorCorrection}</dd>
                </div>
                <div>
                  <dt>Mask</dt>
                  <dd>{result.mask}</dd>
                </div>
                <div>
                  <dt>Matrix</dt>
                  <dd>
                    {result.moduleCount}×{result.moduleCount}
                  </dd>
                </div>
              </dl>
              <label>
                <input type="checkbox" checked={editable} onChange={(e) => setEditable(e.target.checked)} />{" "}
                Include editable design information
              </label>
              <small className="file-note">
                Stores the destination and settings in the file for reopening.
              </small>
              <div className="exports">
                {(["png", "svg"] as const).map((f) => (
                  <button
                    key={f}
                    className="download"
                    disabled={busy}
                    type="button"
                    onClick={() => download(f)}
                  >
                    Download {f.toUpperCase()}
                  </button>
                ))}
              </div>
            </>
          )}
          <p className="validation">
            <span>✓</span>The finished pixels—not just the underlying QR matrix—must decode to the exact
            destination.
          </p>
        </aside>
      </section>

      <footer>
        <p>Static. Private. No accounts, uploads, or tracking.</p>
        <p>
          <a href="./LICENSE" download>
            MIT license
          </a>{" "}
          · <a href="./THIRD_PARTY_NOTICES.txt">Third-party notices</a>
        </p>
        <p>
          Letterforms from{" "}
          <a href="https://github.com/Gissio/font_Tiny5" target="_blank" rel="noreferrer">
            Tiny5
          </a>
          , under the SIL Open Font License.
        </p>
      </footer>
    </main>
  );
}

function Section({ number, title, note }: { number: string; title: string; note: string }) {
  return (
    <div className="section-heading">
      <span>{number}</span>
      <div>
        <h2>{title}</h2>
        <p>{note}</p>
      </div>
    </div>
  );
}
