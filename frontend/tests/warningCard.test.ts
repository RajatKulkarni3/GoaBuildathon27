import { describe, expect, it } from "vitest";

import { wrapCanvasText } from "../src/components/warningCard";

const monoMeasure = (s: string) => s.length * 10;

describe("warningCard wrapping and safety", () => {
  it("wraps long EN, HI, and MR strings cleanly without exceeding maxLines", () => {
    const cases = [
      "It claims to be a wedding invitation, but it can read your bank OTP text messages and tap buttons on your screen automatically.",
      "यह एक शादी का निमंत्रण होने का दावा करता है, लेकिन यह आपके बैंक के ओटीपी संदेश पढ़ सकता है और आपकी स्क्रीन को नियंत्रित कर सकता है।",
      "हे लग्नाची पत्रिका असल्याचा दावा करते, परंतु ते तुमचे बँकेचे ओटीपी संदेश वाचू शकते आणि तुमच्या स्क्रीनवर आपोआप क्लिक करू शकते.",
    ];
    for (const sample of cases) {
      const lines = wrapCanvasText(monoMeasure, sample, 420, 2);
      expect(lines.length).toBeLessThanOrEqual(2);
      expect(lines.every((l) => l.length > 0)).toBe(true);
      expect(lines[lines.length - 1].length).toBeLessThanOrEqual(45);
    }
  });

  it("handles hostile app names cleanly without throwing", () => {
    const hostile = "<script>alert(1)</script> https://evil.example /data/user/0/secret/app.apk";
    const lines = wrapCanvasText(monoMeasure, hostile, 300, 2);
    expect(lines.length).toBeGreaterThan(0);
    expect(lines.length).toBeLessThanOrEqual(2);
  });
});
