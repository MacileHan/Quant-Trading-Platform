import { useEffect, useRef } from "react";
import { ColorType, createChart } from "lightweight-charts";
import type { BarOut } from "../types";

type Props = { bars: BarOut[] };

export default function BarsChart({ bars }: Props) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const chart = createChart(el, {
      height: 360,
      layout: {
        background: { type: ColorType.Solid, color: "#0f1115" },
        textColor: "#c9d1d9",
      },
      grid: {
        vertLines: { color: "#21262d" },
        horzLines: { color: "#21262d" },
      },
      rightPriceScale: { borderColor: "#30363d" },
      timeScale: { borderColor: "#30363d" },
      width: el.clientWidth,
    });
    const series = chart.addCandlestickSeries({
      upColor: "#f85149",
      downColor: "#3fb950",
      borderVisible: false,
      wickUpColor: "#f85149",
      wickDownColor: "#3fb950",
    });
    series.setData(
      bars.map((b) => ({
        time: b.bar_start.slice(0, 10) as string,
        open: b.open,
        high: b.high,
        low: b.low,
        close: b.close,
      })),
    );
    chart.timeScale().fitContent();
    const ro = new ResizeObserver(() => {
      chart.applyOptions({ width: el.clientWidth });
    });
    ro.observe(el);
    return () => {
      ro.disconnect();
      chart.remove();
    };
  }, [bars]);

  return <div ref={ref} className="chart-host" />;
}
