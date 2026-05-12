import { useEffect, useState } from "react";
import { apiGet } from "../api";

type LiveBroker = {
  live_ready: boolean;
  environment: string;
  hint: string;
};

export default function LivePage() {
  const [data, setData] = useState<LiveBroker | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    apiGet<LiveBroker>("/api/system/live-broker")
      .then(setData)
      .catch((e: Error) => setErr(e.message));
  }, []);

  return (
    <div className="page">
      <h1>交易盘（实盘）</h1>
      <p className="sub">当前后端仍为占位：未接入真实券商 API，请勿用于实盘下单。</p>
      {err && <div className="err card">{err}</div>}
      {data && (
        <section className="card">
          <div className="row">
            <span>环境</span>
            <strong>{data.environment}</strong>
          </div>
          <div className="row">
            <span>实盘就绪</span>
            <strong className={data.live_ready ? "ok" : "err"}>{data.live_ready ? "是" : "否"}</strong>
          </div>
          <p>{data.hint}</p>
          <p className="muted small">下单按钮已禁用：请仅在「模拟盘」中使用纸交易。</p>
          <button type="button" disabled title="LiveBroker 未接入">
            实盘下单（不可用）
          </button>
        </section>
      )}
    </div>
  );
}
