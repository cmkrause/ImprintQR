// Never put a destination or query string into the suggested filename.
export function fileStem(name: string) {
  const stem = Array.from(
    name
      .normalize("NFC")
      .replace(/\.(png|svg)$/i, "")
      .replace(/[^\p{L}\p{N}\p{M}_-]+/gu, "-")
      .replace(/^-+|-+$/g, ""),
  )
    .slice(0, 60)
    .join("");
  return !stem || /^(con|prn|aux|nul|com\d|lpt\d)$/i.test(stem) ? "imprintqr" : stem;
}

export function importProblem(message: string) {
  if (message.startsWith("Unsupported ImprintQR design format"))
    return "This design uses an unsupported file version. Try the Studio version that created it.";
  if (message === "Missing or invalid ImprintQR settings")
    return "No editable settings found. Choose the original PNG or SVG downloaded with Editable file checked. Screenshots and optimized images may lose these settings.";
  return "Studio could not read this design. Try the original editable PNG or SVG, or download a fresh copy.";
}
