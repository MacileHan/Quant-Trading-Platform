import { useState } from "react";
import { apiPost } from "../api";
import type { BacktestSmaResponse } from "../types";

export default function PaperBacktestPanel() {
  const [symbol, setSymbol] = useState("600000.SH");
  const [fast, setFast] = useState("5");
  const [slow, setSlow] = useState("20");
  const [res, setRes] = useState<BacktestSmaResponse | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function run() {
    setBusy(true);
    setErr(null);
    try {
      const out = await apiPost<BacktestSmaResponse>("/api/backtest/sma", {
        symbol: symbol.trim(),
        timeframe: "1d",
        fast: Number(fast),
        slow: Number(slow),
      });
      setRes(out);
    } catch (e) {
      setRes(null);
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const curve = res?.equity_curve?.slice(-80) ?? [];
  const maxEq = Math.max(...curve.map((p) => Number(p.equity ?? 0)), 1);
  const minEq = Math.min(...curve.map((p) => Number(p.equity ?? 0)), maxEq);

  return (
    <div className="paper-grid">
      <section className="card">
        <h2>双均线回测（SMA）</h2>
        <p className="muted small">基于已入库 K 线；请先完成「数据」页入库。</p>
        <div className="row">
          <label>标的</label>
          <input value={symbol} onChange={(e) => setSymbol(e.target.value)} />
          <label>快线</label>
          <input value={fast} onChange={(e) => setFast(e.target.value)} style={{ width: "4rem" }} />
          <label>慢线</label>
          <input value={slow} onChange={(e) => setSlow(e.target.value)} style={{ width: "4rem" }} />
          <button type="button" disabled={busy} onClick={() => void run()}>
            运行
          </button>
        </div>
        {err && <div className="err">{err}</div>}
        {res && (
          <div className="bt-metrics">
            <div>
              收益 <strong>{(res.total_return * 100).toFixed(2)}%</strong>
            </div>
            <div>
              最大回撤 <strong>{(res.max_drawdown * 100).toFixed(2)}%</strong>
            </div>
            <div>
              近似夏普 <strong>{res.sharpe_approx.toFixed(3)}</strong>
            </div>
            <div>
              成交笔数 <strong>{res.trades}</strong>
            </div>
            <div>
              使用 K 线 <strong>{res.bars_used}</strong>
            </div>
          </div>
        )}
      </section>
      {res && curve.length > 0 && (
        <section className="card wide">
          <h2>权益曲线（末段采样）</h2>
          <div className="equity-strip" aria-hidden>
            {curve.map((p, i) => {
              const v = Number(p.equity ?? 0);
              const h = maxEq === minEq ? 50 : ((v - minEq) / (maxEq - minEq)) * 100;
              return <div key={i} className="eq-bar" style={{ height: `${Math.max(8, h)}%` }} title={String(v)} />;
            })}
          </div>
        </section>
      )}
    </div>
  );
}
