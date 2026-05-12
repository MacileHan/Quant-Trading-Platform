import { useCallback, useEffect, useState } from "react";
import {
  apiDelete,
  apiGet,
  apiPost,
  apiPostStreamText,
  apiPostStrategyRun,
  apiPut,
} from "../api";
import type { StrategyOut } from "../types";

const AI_TEMPLATE = `{
  "tickers": ["AAPL"],
  "start_date": "2024-01-03",
  "end_date": "2024-06-01",
  "graph_nodes": [],
  "graph_edges": []
}`;

export default function PaperStrategyPanel() {
  const [rows, setRows] = useState<StrategyOut[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [sel, setSel] = useState<StrategyOut | null>(null);
  const [name, setName] = useState("新策略");
  const [type, setType] = useState<"ai" | "script">("ai");
  const [configJson, setConfigJson] = useState(AI_TEMPLATE);
  const [scriptBody, setScriptBody] = useState("# 脚本策略（首期仅存储，不执行）\nprint('hello')\n");
  const [runLog, setRunLog] = useState("");
  const [directJson, setDirectJson] = useState(AI_TEMPLATE);
  const [directLog, setDirectLog] = useState("");

  const load = useCallback(async () => {
    setErr(null);
    const list = await apiGet<StrategyOut[]>("/api/strategies");
    setRows(list);
  }, []);

  useEffect(() => {
    load().catch((e: Error) => setErr(e.message));
  }, [load]);

  function pickRow(r: StrategyOut) {
    setSel(r);
    setName(r.name);
    setType(r.type);
    setConfigJson(r.config_json || AI_TEMPLATE);
    setScriptBody(r.script_body || "");
    setRunLog("");
  }

  async function createNew(t: "ai" | "script") {
    setBusy(true);
    setErr(null);
    try {
      const body =
        t === "ai"
          ? {
              name: "AI 策略",
              type: "ai" as const,
              config_json: AI_TEMPLATE,
              script_body: "",
            }
          : {
              name: "脚本策略",
              type: "script" as const,
              config_json: "{}",
              script_body: "# 脚本策略（首期仅存储，不执行）\n",
            };
      const r = await apiPost<StrategyOut>("/api/strategies", body);
      await load();
      pickRow(r);
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function save() {
    if (!sel) {
      setErr("请先新建或点选列表中的策略");
      return;
    }
    setBusy(true);
    setErr(null);
    try {
      const r = await apiPut<StrategyOut>(`/api/strategies/${sel.id}`, {
        name,
        config_json: configJson,
        script_body: scriptBody,
      });
      await load();
      pickRow(r);
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    if (!sel) return;
    if (!confirm(`删除策略 #${sel.id}？`)) return;
    setBusy(true);
    setErr(null);
    try {
      await apiDelete(`/api/strategies/${sel.id}`);
      setSel(null);
      await load();
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function runSel() {
    if (!sel) return;
    setBusy(true);
    setErr(null);
    setRunLog("");
    try {
      const out = await apiPostStrategyRun(sel.id, (chunk) => setRunLog((l) => l + chunk));
      if (out.mode === "accepted") {
        setRunLog(out.detail);
      }
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function runDirect() {
    setBusy(true);
    setErr(null);
    setDirectLog("");
    try {
      let payload: unknown = JSON.parse(directJson);
      if (typeof payload !== "object" || payload === null) throw new Error("须为 JSON 对象");
      await apiPostStreamText("/api/integrations/ai-hedge-fund/run", payload, (c) =>
        setDirectLog((l) => l + c),
      );
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="paper-grid">
      <section className="card">
        <h2>策略列表</h2>
        <div className="row">
          <button type="button" disabled={busy} onClick={() => void createNew("ai")}>
            新建 AI
          </button>
          <button type="button" className="secondary" disabled={busy} onClick={() => void createNew("script")}>
            新建脚本
          </button>
          <button type="button" className="secondary" disabled={busy} onClick={() => void load()}>
            刷新
          </button>
        </div>
        {err && <div className="err">{err}</div>}
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>名称</th>
              <th>类型</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} className={sel?.id === r.id ? "row-active" : undefined}>
                <td>{r.id}</td>
                <td>{r.name}</td>
                <td>{r.type}</td>
                <td>
                  <button type="button" className="secondary" onClick={() => pickRow(r)}>
                    编辑
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="card wide">
        <h2>编辑 / 运行</h2>
        {!sel ? (
          <p className="muted">请选择或新建一条策略。</p>
        ) : (
          <>
            <div className="row">
              <label>名称</label>
              <input value={name} onChange={(e) => setName(e.target.value)} />
              <span className="muted small">
                类型：<strong>{type}</strong>（新建后不可在此切换，请另存为新策略）
              </span>
            </div>
            {type === "ai" ? (
              <label className="block">
                config_json（将原样 POST 到侧车 /hedge-fund/run）
                <textarea className="code" rows={12} value={configJson} onChange={(e) => setConfigJson(e.target.value)} />
              </label>
            ) : (
              <label className="block">
                脚本正文（仅存管，不执行）
                <textarea className="code" rows={12} value={scriptBody} onChange={(e) => setScriptBody(e.target.value)} />
              </label>
            )}
            <div className="row">
              <button type="button" disabled={busy} onClick={() => void save()}>
                保存
              </button>
              <button type="button" className="secondary" disabled={busy} onClick={() => void remove()}>
                删除
              </button>
              <button type="button" disabled={busy} onClick={() => void runSel()}>
                运行一次
              </button>
            </div>
            {runLog && (
              <pre className="sse-log" role="log">
                {runLog}
              </pre>
            )}
          </>
        )}
      </section>

      <section className="card wide">
        <h2>侧车直发（可选）</h2>
        <p className="muted small">不经过策略表，直接 POST /api/integrations/ai-hedge-fund/run；需配置 AI_HEDGE_FUND_BASE_URL。</p>
        <textarea className="code" rows={8} value={directJson} onChange={(e) => setDirectJson(e.target.value)} />
        <div className="row">
          <button type="button" disabled={busy} onClick={() => void runDirect()}>
            直发运行（SSE）
          </button>
        </div>
        {directLog && (
          <pre className="sse-log" role="log">
            {directLog}
          </pre>
        )}
      </section>
    </div>
  );
}
