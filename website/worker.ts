import {
  generate,
  load,
  drawResult,
  DestinationMismatchError,
  UnverifiedDesignError,
  type GenerateOptions,
  type QRResult,
} from "imprintqr";

export type Job =
  | { kind: "generate"; options: Omit<GenerateOptions, "onProgress"> }
  | { kind: "open"; file: File; allowUnverified: boolean }
  | { kind: "export"; format: "png" | "svg"; metadata: boolean; revision: number };

export type Preview = Pick<
  QRResult,
  | "recommendedPixels"
  | "preferredPixels"
  | "moduleCount"
  | "scale"
  | "border"
  | "version"
  | "mask"
  | "diagnostics"
  | "algorithmVersion"
  | "errorCorrection"
  | "data"
  | "imprint"
  | "encoding"
  | "minVersion"
  | "maxVersion"
  | "minErrorCorrection"
> & { image: ImageBitmap; revision: number };
export type Warning = { stored: string; decoded?: string };
export type Reply = { id: number } & (
  { preview: Preview } | { blob: Blob } | { error: string; warning?: Warning }
);

let current: { revision: number; qr: QRResult } | undefined;
const worker = self as unknown as { postMessage(reply: Reply, transfer?: Transferable[]): void };
self.onmessage = async ({ data: { id, job } }: MessageEvent<{ id: number; job: Job }>) => {
  try {
    if (job.kind === "export") {
      if (!current || current.revision !== job.revision)
        throw new Error("The design changed. Please refresh the preview.");
      const options = { metadata: job.metadata };
      const blob =
        job.format === "png"
          ? new Blob([await current.qr.toPNG(options)], { type: "image/png" })
          : new Blob([current.qr.toSVG(options)], { type: "image/svg+xml" });
      worker.postMessage({ id, blob });
      return;
    }
    // Keep the validated design exportable until a replacement is ready.
    if (job.kind === "generate") current = undefined;
    const qr =
      job.kind === "open"
        ? await load(job.file, { allowUnverified: job.allowUnverified })
        : await generate(job.options);
    const canvas = new OffscreenCanvas(1, 1);
    drawResult(canvas, qr);
    const image = canvas.transferToImageBitmap();
    current = { revision: id, qr };
    worker.postMessage({ id, preview: {
      ...qr, image, revision: id, recommendedPixels: qr.recommendedPixels, preferredPixels: qr.preferredPixels,
    } }, [image]);
  } catch (e) {
    const warning =
      e instanceof DestinationMismatchError
        ? { stored: e.stored, decoded: e.decoded }
        : e instanceof UnverifiedDesignError
          ? { stored: e.stored }
          : undefined;
    worker.postMessage({
      id,
      error: e instanceof Error ? e.message : "Could not process this design.",
      warning,
    });
  }
};
