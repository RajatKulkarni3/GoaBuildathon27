import { Capacitor } from "@capacitor/core";
import { Directory, Filesystem } from "@capacitor/filesystem";
import { Share } from "@capacitor/share";

/**
 * Generate a local, offline PNG warning card for High risk & Needs review results.
 *
 * PRIVACY & SAFETY GUARANTEE:
 * - Includes ONLY: verdict, headline, up to 3 plain reasons, next step,
 *   official-store reminder, and India helpline (1930 / cybercrime.gov.in).
 * - NEVER includes pasted message text, APK URLs, domains, or local file paths.
 * - Loads bundled Noto Sans Devanagari before drawing Hindi/Marathi text.
 * - On Android, uses official Capacitor Filesystem + Share plugins and deletes temp file afterwards.
 */

export interface WarningCardData {
  band: "High risk" | "Needs review" | "No major indicators found";
  headline: string;
  reasons: string[];
  nextStep: string;
  reminder: string;
  helplineText: string;
  locale?: "en" | "hi" | "mr";
  isSample?: boolean;
}

const CARD_LABELS = {
  en: { reasons: "Top reasons:", next: "What to do now:", sample: "SAMPLE ONLY", title: "Vigil — App Safety Check" },
  hi: { reasons: "मुख्य कारण:", next: "अभी क्या करें:", sample: "केवल नमूना", title: "Vigil — ऐप सुरक्षा जांच" },
  mr: { reasons: "मुख्य कारणे:", next: "आता काय करावे:", sample: "फक्त नमुना", title: "Vigil — ॲप धोका तपासणी" },
} as const;

export function wrapCanvasText(
  measure: (s: string) => number,
  text: string,
  maxWidth: number,
  maxLines = 2,
): string[] {
  const words = text.split(/\s+/).filter(Boolean);
  const lines: string[] = [];
  let line = "";
  for (const word of words) {
    const candidate = line ? `${line} ${word}` : word;
    if (measure(candidate) > maxWidth && line) {
      lines.push(line);
      line = word;
      if (lines.length === maxLines - 1) break;
    } else {
      line = candidate;
    }
  }
  const consumed = lines.join(" ").split(/\s+/).filter(Boolean).length;
  const rest = words.slice(consumed).join(" ");
  if (rest) {
    let last = rest;
    while (measure(last) > maxWidth && last.length > 4) {
      last = last.slice(0, -4) + "…";
    }
    lines.push(last);
  }
  return lines.slice(0, maxLines);
}

function sanitizeCardText(raw: string): string {
  // Defence-in-depth: strip URLs and filesystem paths if ever passed accidentally
  return raw
    .replace(/https?:\/\/\S+/gi, "")
    .replace(/(?:\/[\w.-]+){2,}/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

async function ensureFontsLoaded(): Promise<void> {
  if (typeof document !== "undefined" && "fonts" in document && typeof document.fonts.load === "function") {
    try {
      await Promise.all([
        document.fonts.load('400 28px "Noto Sans Devanagari"'),
        document.fonts.load('700 34px "Noto Sans Devanagari"'),
      ]);
    } catch {
      // Proceed gracefully with system fallback
    }
  }
}

export async function renderWarningCardBlob(data: WarningCardData): Promise<Blob | null> {
  if (typeof document === "undefined") return null;
  await ensureFontsLoaded();

  const canvas = document.createElement("canvas");
  const width = 1080;
  const height = 1350;
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  if (!ctx) return null;

  const fontStack = '"Noto Sans Devanagari", system-ui, -apple-system, sans-serif';
  const labels = CARD_LABELS[data.locale ?? "en"];
  const palette =
    data.band === "High risk"
      ? { bg: "#FEF2F2", border: "#B42318", ink: "#7A140D", badge: "HIGH RISK" }
      : { bg: "#FFFBEB", border: "#B54708", ink: "#7A2E0E", badge: "NEEDS REVIEW" };

  ctx.fillStyle = "#F6F7F5";
  ctx.fillRect(0, 0, width, height);

  ctx.fillStyle = "#175CD3";
  ctx.fillRect(60, 56, 56, 56);
  ctx.fillStyle = "#FFFFFF";
  ctx.font = `bold 34px ${fontStack}`;
  ctx.fillText("V", 76, 97);
  ctx.fillStyle = "#16201B";
  ctx.font = `bold 34px ${fontStack}`;
  ctx.fillText(labels.title, 136, 98);

  if (data.isSample) {
    ctx.fillStyle = "#F3E8FF";
    ctx.fillRect(width - 280, 62, 220, 48);
    ctx.strokeStyle = "#6B21A8";
    ctx.lineWidth = 3;
    ctx.strokeRect(width - 280, 62, 220, 48);
    ctx.fillStyle = "#4C1D95";
    ctx.font = `bold 24px ${fontStack}`;
    ctx.fillText(labels.sample, width - 256, 95);
  }

  ctx.fillStyle = palette.bg;
  ctx.fillRect(60, 148, width - 120, 230);
  ctx.strokeStyle = palette.border;
  ctx.lineWidth = 6;
  ctx.strokeRect(60, 148, width - 120, 230);

  ctx.fillStyle = palette.ink;
  ctx.font = `bold 30px ${fontStack}`;
  ctx.fillText(palette.badge, 100, 212);

  ctx.font = `bold 48px ${fontStack}`;
  const measure = (s: string) => ctx.measureText(s).width;
  const headLines = wrapCanvasText(measure, sanitizeCardText(data.headline), width - 200, 2);
  let hy = 276;
  for (const hl of headLines) {
    ctx.fillText(hl, 100, hy);
    hy += 58;
  }

  let y = 448;
  ctx.fillStyle = "#16201B";
  ctx.font = `bold 32px ${fontStack}`;
  ctx.fillText(labels.reasons, 60, y);
  y += 52;
  ctx.font = `28px ${fontStack}`;
  ctx.fillStyle = "#3F4D45";
  for (const reason of data.reasons.slice(0, 3)) {
    const rLines = wrapCanvasText(measure, `• ${sanitizeCardText(reason)}`, width - 140, 2);
    for (const rl of rLines) {
      ctx.fillText(rl, 72, y);
      y += 40;
    }
    y += 18;
  }

  y = Math.max(y + 20, 815);
  ctx.fillStyle = "#FFFFFF";
  ctx.fillRect(60, y, width - 120, 150);
  ctx.strokeStyle = "#CFD6CE";
  ctx.lineWidth = 3;
  ctx.strokeRect(60, y, width - 120, 150);
  ctx.fillStyle = "#16201B";
  ctx.font = `bold 28px ${fontStack}`;
  ctx.fillText(labels.next, 92, y + 48);
  ctx.font = `26px ${fontStack}`;
  ctx.fillStyle = "#3F4D45";
  const nsLines = wrapCanvasText(measure, sanitizeCardText(data.nextStep), width - 190, 2);
  let nsy = y + 92;
  for (const nl of nsLines) {
    ctx.fillText(nl, 92, nsy);
    nsy += 36;
  }

  const footerY = 1040;
  ctx.fillStyle = "#ECEFE9";
  ctx.fillRect(60, footerY, width - 120, 240);
  ctx.fillStyle = "#16201B";
  ctx.font = `bold 25px ${fontStack}`;
  const remLines = wrapCanvasText(measure, sanitizeCardText(data.reminder), width - 180, 3);
  let ry = footerY + 52;
  for (const rl of remLines) {
    ctx.fillText(rl, 92, ry);
    ry += 36;
  }
  ctx.fillStyle = "#7A140D";
  ctx.font = `bold 28px ${fontStack}`;
  ctx.fillText(data.helplineText, 92, footerY + 204);

  return new Promise<Blob | null>((resolve) => {
    canvas.toBlob((blob) => resolve(blob), "image/png");
  });
}

function blobToBase64(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onloadend = () => {
      const res = String(reader.result || "");
      resolve(res.includes(",") ? res.split(",")[1] : res);
    };
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(blob);
  });
}

export async function shareOrDownloadWarningCard(
  data: WarningCardData,
  textFallback: string,
): Promise<"shared_image" | "downloaded_image" | "copied_text" | "failed"> {
  if (data.band === "No major indicators found") {
    if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
      try {
        await navigator.clipboard.writeText(textFallback);
        return "copied_text";
      } catch {
        return "failed";
      }
    }
    return "failed";
  }

  try {
    const blob = await renderWarningCardBlob(data);
    if (blob) {
      // Official Capacitor Filesystem + Share plugins on Android
      if (Capacitor.isNativePlatform()) {
        const tempName = `vigil-card-${Date.now()}.png`;
        const b64 = await blobToBase64(blob);
        const written = await Filesystem.writeFile({
          path: tempName,
          data: b64,
          directory: Directory.Cache,
        });
        try {
          await Share.share({
            title: "Vigil App Check",
            text: textFallback,
            url: written.uri,
            dialogTitle: "Send warning card",
          });
          return "shared_image";
        } finally {
          // Delete temp image after a short delay so share intent finishes reading it
          setTimeout(() => {
            void Filesystem.deleteFile({ path: tempName, directory: Directory.Cache }).catch(() => {});
          }, 15000);
        }
      }

      const file = new File([blob], "vigil-warning-card.png", { type: "image/png" });
      if (
        typeof navigator !== "undefined" &&
        typeof navigator.canShare === "function" &&
        navigator.canShare({ files: [file] }) &&
        typeof navigator.share === "function"
      ) {
        try {
          await navigator.share({ files: [file], title: "Vigil App Check" });
          return "shared_image";
        } catch {
          // Fall through to PNG download
        }
      }
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "vigil-warning-card.png";
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      return "downloaded_image";
    }
  } catch {
    // Fall back to text share below
  }

  if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(textFallback);
      return "copied_text";
    } catch {
      return "failed";
    }
  }
  return "failed";
}
