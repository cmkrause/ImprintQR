"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { BackgroundMode, drawResult, generate as generateQR, GenerationProgress, QRResult } from "imprintqr";

interface EditorLine { id: string; text: string; color: string }
const MODES: Array<{ value: BackgroundMode; label: string; description: string }> = [
  { value: "box", label: "One box", description: "One clean field behind every line" },
  { value: "boxes", label: "Line boxes", description: "A fitted rectangle for each line" },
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
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const autoStarted = useRef(false);

  const generate = useCallback(async () => {
    setBusy(true); setError(null); setProgress(null);
    try {
      setResult(await generateQR({
        data: url, text: lines.map(line => line.text), colors: lines.map(line => line.color),
        background: mode, onProgress: setProgress, profile: resilient ? "resilient" : "fast",
      }));
    } catch (caught) {
      setResult(null); setError(caught instanceof Error ? caught.message : "The QR code could not be generated.");
    } finally { setBusy(false); }
  }, [url, lines, mode, resilient]);

  useEffect(() => { if (result && canvasRef.current) drawResult(canvasRef.current, result); }, [result]);
  useEffect(() => { if (!autoStarted.current) { autoStarted.current = true; void generate(); } }, [generate]);

  function submit(event: FormEvent) { event.preventDefault(); void generate(); }
  function updateLine(id: string, field: "text" | "color", value: string) {
    setLines((current) => current.map((line) => line.id === id ? { ...line, [field]: value } : line));
  }
  function addLine() {
    setLines((current) => [...current, { id: crypto.randomUUID(), text: "NEW LINE", color: current.at(-1)?.color ?? "#0054a4" }]);
  }
  function removeLine(id: string) { setLines((current) => current.length === 1 ? current : current.filter((line) => line.id !== id)); }
  function download() {
    if (!canvasRef.current) return;
    const link = document.createElement("a"); link.download = "imprintqr.png"; link.href = canvasRef.current.toDataURL("image/png"); link.click();
  }

  return <main>
    <header className="site-header">
      <a className="wordmark" href="#top"><span className="mark"><i /><i /><i /></span><span>ImprintQR Studio</span></a>
      <span className="privacy"><b>●</b> Runs entirely in your browser</span>
    </header>

    <section className="hero" id="top">
      <div><p className="eyebrow">Pixel-perfect QR lettering</p><h1>Make the message<br />part of the code.</h1></div>
      <p>Build a compact, validated QR code with exact Tiny5 lettering. Every candidate is decoded before you see it—your URL and text never leave this page.</p>
    </section>

    <section className="studio">
      <form className="controls" onSubmit={submit}>
        <Section number="01" title="Destination" note="The exact value your finished QR code will open." />
        <label className="field-label" htmlFor="destination">URL or text to encode</label>
        <textarea id="destination" value={url} onChange={(e) => setUrl(e.target.value)} rows={3} spellCheck={false} />
        <div className="divider" />

        <Section number="02" title="Lettering" note="Each font pixel becomes one QR module." />
        <div className="line-list">{lines.map((line, index) => <div className="line-editor" key={line.id}>
          <label htmlFor={`line-${line.id}`}>Line {index + 1}</label>
          <div className="line-inputs">
            <input id={`line-${line.id}`} value={line.text} onChange={(e) => updateLine(line.id, "text", e.target.value)} />
            <label className="color-control" title={`Color for line ${index + 1}`}>
              <span className="sr-only">Color for line {index + 1}</span>
              <input type="color" value={line.color} onChange={(e) => updateLine(line.id, "color", e.target.value)} />
              <span>{line.color.toUpperCase()}</span>
            </label>
            <button className="remove" type="button" onClick={() => removeLine(line.id)} disabled={lines.length === 1} aria-label={`Remove line ${index + 1}`}>×</button>
          </div>
        </div>)}</div>
        <button className="add" type="button" onClick={addLine}><span>+</span> Add another line</button>
        <div className="divider" />

        <fieldset><legend><Section number="03" title="White background" note="Choose how much of the QR pattern is cleared." /></legend>
          <div className="mode-options">{MODES.map((item) => <label key={item.value} className={mode === item.value ? "selected" : ""}>
            <input type="radio" name="mode" value={item.value} checked={mode === item.value} onChange={() => setMode(item.value)} />
            <strong>{item.label}</strong><small>{item.description}</small>
          </label>)}</div>
        </fieldset>
        <label style={{display:"block",marginTop:24}}>
          <input type="checkbox" checked={resilient} disabled={busy}
            onChange={event=>{setResilient(event.target.checked); setResult(null);}} /> Resilient mode
          <small style={{display:"block"}}>Compare readable masks under simulated blur and rotation. Takes longer.</small>
        </label>
        <button className="generate" type="submit" disabled={busy}><span>{busy ? "Testing candidates…" : "Generate validated QR"}</span><span>{busy ? "···" : "→"}</span></button>
      </form>

      <aside className="preview" aria-live="polite">
        <div className="preview-status"><span><b /> {busy ? "Searching" : result ? "Validated" : "Ready"}</span>{busy && progress && <span>V{progress.version} · {progress.errorCorrection} · {progress.attempts} tries</span>}</div>
        <div className={`canvas-stage ${busy ? "working" : ""}`}>{result ? <canvas ref={canvasRef} aria-label="Generated ImprintQR code" /> : <div className="empty"><i /><i /><i /><strong>QR</strong></div>}</div>
        {error && <p className="error"><strong>Couldn’t generate this one.</strong>{error}</p>}
        {result && <><dl className="stats">
          <div><dt>Version</dt><dd>{result.version}</dd></div><div><dt>Error correction</dt><dd>{result.errorCorrection}</dd></div>
          <div><dt>Mask</dt><dd>{result.mask}</dd></div><div><dt>Matrix</dt><dd>{result.moduleCount}×{result.moduleCount}</dd></div>
        </dl><button className="download" type="button" onClick={download}><span>Download PNG</span><span>↓</span></button></>}
        <p className="validation"><span>✓</span>The finished pixels—not just the underlying QR matrix—must decode to the exact destination.</p>
      </aside>
    </section>

    <footer><p>Static. Private. No accounts, uploads, or tracking.</p><p>Letterforms from <a href="https://github.com/Gissio/font_Tiny5" target="_blank" rel="noreferrer">Tiny5</a>, under the SIL Open Font License.</p></footer>
  </main>;
}

function Section({ number, title, note }: { number: string; title: string; note: string }) {
  return <div className="section-heading"><span>{number}</span><div><h2>{title}</h2><p>{note}</p></div></div>;
}
