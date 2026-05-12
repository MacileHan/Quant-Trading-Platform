import { useCallback, useEffect, useState } from "react";
import { apiGet } from "../api";
import type { BarOut } from "../types";

const WATCH = ["600000.SH", "000001.SZ", "600519.SH"];

type Row = { symbol: string; last: number; prev?: number };

export default function BoardPage() {
  const [rows, setRows] = useState<Row[]>([]);
  const [err, setErr] = useState<string | null>(null);

  const load = useCallback(async () => {
    setErr(null);
    const out: Row[] = [];
    for (const sym of WATCH) {
      const bars = await apiGet<BarOut[]>(
        `/api/bars?symbol=${encodeURIComponent(sym)}&timeframe=1d&limit=5000`,
      );
      if (bars.length === 0) {
        out.push({ symbol: sym, last: 0 });
        continue;
      }
      const last = bars[bars.length - 1]!.close;
      const prev = bars.length > 1 ? bars[bars.length - 2]!.close : undefined;
      out.push({ symbol: sym, last, prev });
    }
    setRows(out);
  }, []);

  useEffect(() => {
    load().catch((e: Error) => setErr(e.message));
  }, [load]);

  return (
    <div className="page">
      <h1>大盘（占位）</h1>
      <p className="sub">使用已入库占位 K 线的最新收盘价；非全市场实时行情。</p>
      {err && <div className="err card">{err}</div>}
      <div className="row" style={{ marginBottom: "0.75rem" }}>
        <button type="button" onClick={() => void load()}>
          刷新
        </button>
      </div>
      <section className="card">
        <table>
          <thead>
            <tr>
              <th>代码</th>
              <th>最新（mock 收盘）</th>
              <th>涨跌示意</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => {
              const ch =
                r.prev != null && r.prev > 0 ? ((r.last - r.prev) / r.prev) * 100 : r.last ? 0 : NaN;
              const up = !Number.isNaN(ch) && ch >= 0;
              const w = Math.min(100, Math.abs(ch) * 200);
              return (
                <tr key={r.symbol}>
                  <td>{r.symbol}</td>
                  <td>{r.last ? r.last.toFixed(4) : "—"}</td>
                  <td>
                    {r.last === 0 ? (
                      <span className="muted">无数据，请先在模拟盘入库</span>
                    ) : (
                      <div className="heat-cell">
                        <div
                          className={`heat-bar ${up ? "up" : "down"}`}
                          style={{ width: `${w}%` }}
                          title={Number.isFinite(ch) ? `${ch.toFixed(2)}%` : ""}
                        />
                        <span className="heat-label">{Number.isFinite(ch) ? `${ch.toFixed(2)}%` : ""}</span>
                      </div>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </section>
    </div>
  );
}
