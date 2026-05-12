import { useCallback, useMemo, useState } from "react";
import { apiGet, apiPost } from "../api";
import type { BarOut } from "../types";
import BarsChart from "./BarsChart";

const MOCK_SYMBOLS = ["600000.SH", "000001.SZ", "600519.SH"];

function isoDate(d: Date) {
  return d.toISOString().slice(0, 10);
}

export default function PaperDataPanel() {
  const [symbol, setSymbol] = useState("600000.SH");
  const [seed, setSeed] = useState("42");
  const [start, setStart] = useState(() => {
    const x = new Date();
    x.setMonth(x.getMonth() - 6);
    return isoDate(x);
  });
  const [end, setEnd] = useState(() => isoDate(new Date()));
  const [bars, setBars] = useState<BarOut[]>([]);
  const [msg, setMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const loadBars = useCallback(async () => {
    const sym = symbol.trim().toUpperCase();
    const rows = await apiGet<BarOut[]>(
      `/api/bars?symbol=${encodeURIComponent(sym)}&timeframe=1d&limit=5000`,
    );
    setBars(rows);
  }, [symbol]);

  const ingest = useCallback(async () => {
    setBusy(true);
    setMsg(null);
    try {
      const body = {
        symbol: symbol.trim(),
        timeframe: "1d" as const,
        start: new Date(start + "T00:00:00").toISOString(),
        end: new Date(end + "T23:59:59").toISOString(),
        seed: Number(seed) || 42,
      };
      const res = await apiPost<{ rows_inserted: number; message: string }>("/api/data/ingest-mock", body);
      setMsg(`已写入 ${res.rows_inserted} 根 K 线（${res.message}）`);
      await loadBars();
    } catch (e) {
      setMsg((e as Error).message);
    } finally {
      setBusy(false);
    }
  }, [symbol, start, end, seed, loadBars]);

  const presetBtns = useMemo(
    () =>
      MOCK_SYMBOLS.map((s) => (
        <button key={s} type="button" className="secondary" onClick={() => setSymbol(s)}>
          {s}
        </button>
      )),
    [],
  );

  return (
    <div className="paper-grid">
      <section className="card">
        <h2>占位 A 股入库</h2>
        <p className="muted small">可重复假数据，非真实行情；用于联调 K 线与图表。</p>
        <div className="row">
          <label>代码</label>
          <input value={symbol} onChange={(e) => setSymbol(e.target.value)} />
          {presetBtns}
        </div>
        <div className="row">
          <label>开始</label>
          <input type="date" value={start} onChange={(e) => setStart(e.target.value)} />
          <label>结束</label>
          <input type="date" value={end} onChange={(e) => setEnd(e.target.value)} />
          <label>随机种子</label>
          <input value={seed} onChange={(e) => setSeed(e.target.value)} style={{ width: "6rem" }} />
        </div>
        <div className="row">
          <button type="button" disabled={busy} onClick={() => void ingest()}>
            写入 Mock K 线
          </button>
          <button type="button" className="secondary" disabled={busy} onClick={() => void loadBars()}>
            刷新图表数据
          </button>
        </div>
        {msg && <div className={msg.includes("失败") || msg.includes("错误") ? "err" : "ok"}>{msg}</div>}
      </section>
      <section className="card chart-card">
        <h2>K 线（{symbol.trim().toUpperCase()}）</h2>
        {bars.length === 0 ? (
          <p className="muted">暂无数据，请先入库。</p>
        ) : (
          <BarsChart bars={bars} />
        )}
      </section>
    </div>
  );
}
