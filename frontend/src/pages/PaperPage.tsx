import { useState } from "react";
import PaperBacktestPanel from "../paper/PaperBacktestPanel";
import PaperDataPanel from "../paper/PaperDataPanel";
import PaperStrategyPanel from "../paper/PaperStrategyPanel";
import PaperTradePanel from "../paper/PaperTradePanel";

type Tab = "data" | "trade" | "backtest" | "strategy";

export default function PaperPage() {
  const [tab, setTab] = useState<Tab>("data");

  return (
    <div className="page paper-page">
      <h1>模拟盘</h1>
      <p className="sub">数据占位入库、纸交易、回测与策略中心（AI 侧车 + 脚本存管）。</p>
      <div className="tabs">
        <button type="button" className={tab === "data" ? "tab on" : "tab"} onClick={() => setTab("data")}>
          数据
        </button>
        <button type="button" className={tab === "trade" ? "tab on" : "tab"} onClick={() => setTab("trade")}>
          交易
        </button>
        <button type="button" className={tab === "backtest" ? "tab on" : "tab"} onClick={() => setTab("backtest")}>
          回测
        </button>
        <button type="button" className={tab === "strategy" ? "tab on" : "tab"} onClick={() => setTab("strategy")}>
          策略
        </button>
      </div>
      <div className="tab-panel">
        {tab === "data" && <PaperDataPanel />}
        {tab === "trade" && <PaperTradePanel />}
        {tab === "backtest" && <PaperBacktestPanel />}
        {tab === "strategy" && <PaperStrategyPanel />}
      </div>
    </div>
  );
}
