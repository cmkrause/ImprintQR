// Build standalone resource pages. Gallery images are actual editable library exports.
import { readFileSync, writeFileSync } from "node:fs";
import { generate } from "../javascript/dist/index.js";
import examples from "./examples.json" with { type: "json" };

const repo = "https://github.com/cmkrause/ImprintQR";
const pages = ["Examples", "Guide", "Developers", "About"];
const head = readFileSync("website/index.html", "utf8").split("<title>")[0];
const css = readFileSync("website/resources.css", "utf8");
const esc = (s) =>
  s.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;");
function page(title, summary, content) {
  const links = pages
    .map(
      (label) =>
        `<a href="./${label.toLowerCase()}.html" ${label === title ? 'aria-current="page"' : ""}>${label}</a>`,
    )
    .join("");
  writeFileSync(
    "dist/" + title.toLowerCase() + ".html",
    `${head.replace(/<meta\s+name="description"[^>]*>/, '<meta name="description" content="' + esc(summary) + '">')}
  <title>${title} · ImprintQR</title><style>${css}</style></head><body>
  <header><a class="brand" href="./"><img src="./logo.svg?v=outline" width="56" height="56" alt="">ImprintQR Studio</a>
  <nav aria-label="Resources">${links}</nav></header>
  <main><h1>${title}</h1><p class="intro">${summary}</p>${content}</main>
  <footer><a href="./">← Back to Studio</a><a href="${repo}">GitHub</a><a href="./LICENSE">MIT license</a><a href="./THIRD_PARTY_NOTICES.txt">Credits</a></footer></body></html>`,
  );
}
const styles = ["block", "lines", "outline"];
const cards = [];
for (const { id, title, data, imprint, colors, tip } of examples) {
  const versions = [];
  for (const background of styles) {
    const qr = await generate({ data, imprint, colors, background });
    const file = id + "-" + background + ".svg";
    writeFileSync("dist/example-" + file, qr.toSVG());
    const side = qr.moduleCount + 2 * qr.border;
    versions.push(`<div class="variant" data-mode="${background}" ${background === "block" ? "" : "hidden"}>
      <div class="crop"><img alt="${esc(imprint.join(" "))} with ${background} background" style="--side:${side}" width="224" height="224" src="./example-${file}"></div>
      <div class="payload">Scans to <code>${esc(data)}</code></div>
      <p>${esc(tip)}</p>
      <div class="actions"><a class="button" href="./?example=${id}&amp;background=${background}" aria-label="Edit in Studio — ${esc(title)} (${background})">Edit in Studio</a>
      <a href="./example-${file}" download="${file}" aria-label="Save SVG — ${esc(title)} (${background})">Save SVG</a></div></div>`);
  }
  cards.push(`<article><h2>${esc(title)}</h2>${versions.join("")}</article>`);
}
page(
  "Examples",
  "Switch backgrounds to compare the same six designs. Look beside IN on the class check-in code or follow the edges of the Y in TRY.",
  `
<div class="compare">
<div class="choices" role="radiogroup" aria-label="Text background">
${styles.map((mode) => `<label><input type="radio" name="background" value="${mode}" ${mode === "block" ? "checked" : ""}>${mode[0].toUpperCase() + mode.slice(1)}</label>`).join("")}
</div>
<label class="zoom"><input type="checkbox"> Close-up</label>
</div>
<p class="explain" role="status">Block clears one rectangle around the entire imprint.</p>
<details class="algorithm"><summary>Why can the QR pattern change?</summary>
<p>The white background clears QR squares to make room for the letters. Block and Lines clear the same area for a single line. Outline follows the outer edges of the letters, so it can leave more squares untouched.</p>
<p>ImprintQR checks how many errors each part of the code can still correct. A different background can lead it to choose a different pattern or a larger grid. The destination stays the same. Studio checks that the finished code decodes correctly before you can download it.</p>
<a href="./guide.html#validation">Validation and print tips</a> · <a href="${repo}/blob/main/specification/algorithm.md">Full algorithm</a></details>
<section class="gallery" aria-label="Example designs">${cards.join("")}</section>

<p>Replace example.com addresses before sharing. Close-up shows only the center. Downloads always include the full code.</p>
<script>
const choices=document.querySelector(".compare");
const notes={
 block:"Block clears one rectangle around the entire imprint.",
 lines:"Each line gets its own rectangle. On one line, Lines and Block look identical.",
 outline:"Outline follows the outer edges of the lettering, leaving more of the pattern where it fits."
};
function refresh(){
 const mode=choices.querySelector("input[type=radio]:checked").value;
 const zoom=choices.querySelector("input[type=checkbox]").checked;
 for(const item of document.querySelectorAll(".variant"))item.hidden=item.dataset.mode!==mode;
 document.querySelector(".gallery").classList.toggle("magnified",zoom);
 document.querySelector(".explain").textContent=notes[mode]+(zoom?" Close-up shows the center only.":"");
}
choices.addEventListener("change",refresh);
window.addEventListener("pageshow",refresh);
refresh();
</script>`,
);
page(
  "Guide",
  "The destination is what a scanner reads. The imprint is what people see before they scan.",
  `
<div class="guide"><section><h2>Make your first code</h2>
<ol><li>Enter a complete web address, including <code>https://</code>, or the exact text you want a scanner to return.</li>
<li>Use a short label in a dark color. Select <strong>Add line</strong> to split a phrase. Studio centers the lines together. Turn off <strong>Show lettering</strong> for a plain QR code.</li>
<li>Choose a background. Pause typing and wait for <strong>Validated</strong>. If Studio cannot find a working code, shorten the label or destination.</li>
<li>Choose the pixel dimensions under the preview. Download PNG for screens or SVG for scalable artwork.</li></ol>
<a class="button" href="./?example=check-in">Try the check-in design</a></section>
<figure><img src="./example-check-in-lines.svg" width="240" height="240" alt="CHECK IN in two colors"><figcaption>Scans to https://example.com/check-in</figcaption></figure></div>
<section><h2>Compare backgrounds</h2>
<p>In Studio, yellow marks the squares that will be white around the letters. Gray shows the surrounding QR pattern.</p>
<dl><dt>Block</dt><dd>One white rectangle surrounds all lines. Start here for a strong, simple label.</dd>
<dt>Lines</dt><dd>Each line gets a rectangle of its own. Shorter lines leave room for more of the pattern.</dd>
<dt>Outline</dt><dd>The white area follows the left and right edges of the lettering row by row. Gaps inside the line stay clear.</dd></dl>
<a href="./examples.html">Compare real examples →</a></section>
<section id="validation"><h2>What validation checks</h2>
<p>Each Tiny5 font pixel occupies one QR square. ImprintQR tries different QR patterns, tracks how much error correction the lettering uses in each block and checks that a decoder reads the intended destination. If needed, it tries a larger grid. A larger grid at the same print width means smaller letters.</p>
<p>Validation checks the encoded text. It cannot confirm that a link works or that every camera will read a print. Compare the scan with your intended destination.</p></section>
<section><h2>Before printing</h2><ul><li>Keep the white margin on all four sides. Avoid cropping, stretching or adding another logo.</li>
<li>Use SVG when possible. For PNG, choose a larger export instead of enlarging a small image.</li>
<li>Print one copy at the final size. Check the words by eye, then scan with several phones at the expected distance and lighting. If scanning is unreliable, enlarge the whole code or simplify the imprint.</li></ul></section>
<section><h2>Keep an editable copy</h2><p>Leave <strong>Editable file</strong> checked to include the destination and design settings. Anyone with the file can read those settings. Clearing the box still leaves the destination scannable.</p>
<p>Use <strong>Open</strong> or drop an original editable PNG or SVG into Studio. Reopening regenerates the pattern, so keep the original file for identical reprints. Screenshots and image optimizers may remove the settings.</p>
<p>Studio blocks a mismatch between the scanned and stored destinations. If the original is unreadable, only recover settings from a trusted source. Check the destination before using the replacement.</p></section>`,
);
function snippet(code) {
  return `<pre tabindex="0"><code>${esc(code)}</code></pre>`;
}
page(
  "Developers",
  "Generate a labeled QR code in Python or JavaScript. Both libraries are development previews. Start from the repository while registry releases are pending.",
  `
<div class="jump"><a href="#python">Python</a><a href="#javascript">JavaScript</a><a href="#options">Options</a><a href="#results">Results</a></div>
<p>Download or clone the <a href="${repo}">ImprintQR repository</a>. Run the setup commands from its root. Both examples below make the <a href="./?example=menu">menu design</a>.</p>
<section id="python"><h2>Python</h2>
<p>Use Python 3.10 or later in a virtual environment.</p>
${snippet("python -m pip install ./python")}
${snippet(`from imprintqr import generate, load

qr = generate(
    data="https://example.com/menu",
    imprint="MENU",
    colors="#17482f",
    background="block",
)
qr.save("menu.png")
qr.save("menu.svg")
print(qr.version, qr.error_correction, qr.mask)

saved = load("menu.png")
updated = saved.regenerate(data="https://example.com/lunch")
updated.save("lunch.png", metadata=False)`)}
<p>Use <code>to_png()</code> for bytes or <code>to_svg()</code> for text. For common <code>qrcode.make</code> calls, <code>imprintqr.make</code> accepts an optional imprint. The image returned by this helper does not include editable settings.</p></section>
<section id="javascript"><h2>JavaScript</h2>
<p>Build with Node 24. The standalone browser bundle includes the QR engine and the Tiny5 bitmap.</p>
${snippet("npm ci\nnpm run build")}
<p>Copy <code>javascript/dist/imprintqr.min.js</code> beside your HTML. Include the license and notice files from that directory when redistributing it.</p>
${snippet(`<canvas id="code"></canvas>
<script src="./imprintqr.min.js"></script>
<script type="module">
  const qr = await ImprintQR.generate({
    data: "https://example.com/menu",
    imprint: "MENU",
    colors: "#17482f",
    background: "block"
  });
  ImprintQR.drawResult(document.querySelector("#code"), qr);
  const png = await qr.toPNG();
  const saved = await ImprintQR.load(png);
  const updated = await saved.regenerate({
    data: "https://example.com/lunch"
  });
  const svg = updated.toSVG({ metadata: false });
</script>`)}
<p>For a bundler, the typed ES module is <code>javascript/dist/index.js</code>. Use its named exports instead of the browser global. <code>load</code> accepts a File, Blob or Uint8Array. PNG export needs CompressionStream. The Promise helpers <code>toCanvas</code> and <code>toDataURL</code> produce ordinary images.</p></section>
<section id="options"><h2>Generation options</h2>
<p>Python accepts the destination first and styling options by keyword. JavaScript takes one options object. The library defaults below are independent of Studio preferences.</p>
<table><thead><tr><th>Python</th><th>JavaScript</th><th>Meaning</th></tr></thead><tbody>
${[
  ["data", "data", "Required nonblank text to encode."],
  ["imprint", "imprint", "One string or a list of lines. Omit for a plain code."],
  ["colors", "colors", "A hex color or one per line. Defaults to black."],
  ["background", "background", "block (default), lines or outline."],
  ["scale", "scale", "Pixels per square. Default 16, minimum 1."],
  ["border", "border", "White margin in squares. Default and minimum 4."],
  ["encoding", "encoding", "byte (default) or auto."],
  ["min_version", "minVersion", "Smallest QR version to try. Default 1."],
  ["max_version", "maxVersion", "Largest version allowed. Default 40."],
  ["min_error_correction", "minErrorCorrection", "Minimum correction level. L (default), M, Q or H."],
  ["—", "onProgress", "Optional callback for generation progress."],
]
  .map(([py, js, help]) => `<tr><td><code>${py}</code></td><td><code>${js}</code></td><td>${help}</td></tr>`)
  .join("")}
</tbody></table>
<p>Use integer sizes. The output side is (grid width + twice the border) × scale, up to 8,192 pixels. The library selects a mask and correction level within the allowed limits.</p></section>
<section id="results"><h2>Results and errors</h2><p>Read the selected <code>version</code>, <code>mask</code> and <code>error_correction</code> (JavaScript <code>errorCorrection</code>) from the result. For screen width including the border, use <code>recommended_pixels</code> or <code>recommendedPixels</code> for four pixels per module and <code>preferred_pixels</code> or <code>preferredPixels</code> for six. With a maximum version below 40, failed lettered ASCII destinations in byte mode can retry alternate segmentations automatically. Expect a Python exception or rejected JavaScript generation promise if no validated design fits. Shorten the imprint or relax the version limit before retrying.</p>
<p>Native PNG and SVG exports include editable settings by default. Set <code>metadata</code> to false to omit them. Regeneration preserves the design intent but can change individual squares. The two implementations may produce different patterns.</p>
<a href="${repo}/blob/main/specification/algorithm.md">Algorithm specification</a> · <a href="${repo}/blob/main/specification/design.md">Editable file format</a></section>`,
);

page(
  "About",
  "ImprintQR creates QR codes that people can read before they scan.",
  `
<section><h2>How it works</h2><p>Studio uses the same JavaScript library available in the project repository. A Python implementation supports scripts and batch work. Both draw lettering on the QR grid and check the result before returning it.</p>
<p><a href="./guide.html">Read the guide</a> or <a href="./developers.html">build with the libraries</a>.</p></section>
<section><h2>Privacy</h2><p>Generation, imports and validation run in your browser. Studio stores preferences locally. It loads the interface font from Google Fonts. Editable files include the destination and design settings. A scan check does not authenticate the creator or the destination.</p></section>
<section><h2>Project and credits</h2><p>ImprintQR is developed by Christopher Krause. Original code is available under the <a href="./LICENSE">MIT license</a>. The project was inspired by <a href="https://aaronparecki.com/2015/10/05/12/fun-with-qr-codes">Aaron Parecki’s Vanity-QRCODE</a>.</p>
<p>The lettering uses the bundled <a href="https://github.com/Gissio/font_Tiny5">Tiny5</a> bitmap under the <a href="./Tiny5-OFL.txt">SIL Open Font License</a>. The interface uses Atkinson Hyperlegible Next. See the <a href="./THIRD_PARTY_NOTICES.txt">third-party notices</a> for bundled dependencies.</p>
<a class="button" href="${repo}">Explore the repository</a></section>`,
);
