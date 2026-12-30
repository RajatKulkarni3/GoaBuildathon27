import QRCode from "qrcode";
import { useEffect, useState } from "react";

interface QrCodeSvgProps {
  value: string;
  size?: number;
  label?: string;
}

/** Locally rendered QR code SVG (zero external network calls). */
export function QrCodeSvg({ value, size = 180, label = "Pairing QR code" }: QrCodeSvgProps) {
  const [svgMarkup, setSvgMarkup] = useState<string>("");

  useEffect(() => {
    let active = true;
    QRCode.toString(value, { type: "svg", width: size, margin: 2 })
      .then((svg) => {
        if (active) setSvgMarkup(svg);
      })
      .catch(() => {
        if (active) setSvgMarkup("");
      });
    return () => {
      active = false;
    };
  }, [value, size]);

  if (!svgMarkup) return null;
  return (
    <div
      role="img"
      aria-label={label}
      className="inline-block bg-white p-2 rounded-lg border"
      style={{ borderColor: "var(--border-default)" }}
      dangerouslySetInnerHTML={{ __html: svgMarkup }}
    />
  );
}
