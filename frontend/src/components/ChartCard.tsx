import * as echarts from "echarts";
import type { EChartsOption } from "echarts";
import { useEffect, useRef } from "react";

import { useAppState } from "./AppContext";

interface ChartCardProps {
  title: string;
  takeaway: string;
  option: EChartsOption;
  height?: number;
  tableHeaders: string[];
  tableRows: (string | number)[][];
}

/**
 * Expert-view chart wrapper obeying docs/DESIGN.md:
 * - Question stated in title
 * - One-line plain takeaway
 * - Responsive ECharts canvas with dark/light theme sync
 * - Accessible table fallback directly beneath every chart
 */
export function ChartCard({
  title,
  takeaway,
  option,
  height = 280,
  tableHeaders,
  tableRows,
}: ChartCardProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const { effectiveTheme } = useAppState();

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const isDark = effectiveTheme === "dark";
    const chart = echarts.init(el, isDark ? "dark" : undefined, { renderer: "canvas" });
    chart.setOption({
      backgroundColor: "transparent",
      ...option,
    });

    const onResize = () => chart.resize();
    window.addEventListener("resize", onResize);
    const ro = typeof ResizeObserver !== "undefined" ? new ResizeObserver(onResize) : null;
    ro?.observe(el);

    return () => {
      ro?.disconnect();
      window.removeEventListener("resize", onResize);
      chart.dispose();
    };
  }, [option, effectiveTheme]);

  return (
    <section className="card p-4 sm:p-5 flex flex-col gap-3">
      <div>
        <h3 className="m-0 text-lg font-semibold" style={{ color: "var(--ink-primary)" }}>
          {title}
        </h3>
        <p className="m-0 mt-1 text-sm" style={{ color: "var(--ink-secondary)" }}>
          {takeaway}
        </p>
      </div>
      <div
        ref={containerRef}
        style={{ width: "100%", height: `${height}px` }}
        role="img"
        aria-label={`${title}. ${takeaway}`}
      />
      <details className="text-sm">
        <summary
          className="cursor-pointer font-semibold min-h-[48px] inline-flex items-center"
          style={{ color: "var(--accent-action)" }}
        >
          View data table
        </summary>
        <div className="overflow-x-auto mt-2">
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr style={{ backgroundColor: "var(--bg-subtle)" }}>
                {tableHeaders.map((h) => (
                  <th
                    key={h}
                    className="border p-2 text-left font-semibold"
                    style={{ borderColor: "var(--border-default)" }}
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {tableRows.map((row, idx) => (
                <tr key={idx}>
                  {row.map((cell, ci) => (
                    <td
                      key={ci}
                      className="border p-2 font-mono-num"
                      style={{ borderColor: "var(--border-default)" }}
                    >
                      {cell}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </section>
  );
}
