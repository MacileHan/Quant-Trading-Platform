import { useCallback, useEffect, useState } from "react";
import { apiGet, apiPost } from "../api";
import type { Account, Order, Quote, Trade } from "../types";

export default function PaperTradePanel() {
  const [account, setAccount] = useState<Account | null>(null);
  const [quotes, setQuotes] = useState<Quote[]>([]);
  const [orders, setOrders] = useState<Order[]>([]);
  const [trades, setTrades] = useState<Trade[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [symQuote, setSymQuote] = useState("600000.SH");
  const [priceQuote, setPriceQuote] = useState("10.5");

  const [symOrder, setSymOrder] = useState("600000.SH");
  const [side, setSide] = useState<"buy" | "sell">("buy");
  const [orderType, setOrderType] = useState<"market" | "limit">("market");
  const [qty, setQty] = useState("100");
  const [limitPx, setLimitPx] = useState("10.5");

  const refresh = useCallback(async () => {
    setError(null);
    const [a, q, o, t] = await Promise.all([
      apiGet<Account>("/api/account"),
      apiGet<Quote[]>("/api/market/quotes"),
      apiGet<Order[]>("/api/orders"),
      apiGet<Trade[]>("/api/orders/trades"),
    ]);
    setAccount(a);
    setQuotes(q);
    setOrders(o);
    setTrades(t);
  }, []);

  useEffect(() => {
    refresh().catch((e: Error) => setError(e.message));
  }, [refresh]);

  async function onSetQuote() {
    setBusy(true);
    setError(null);
    try {
      await apiPost<Quote>("/api/market/quote", {
        symbol: symQuote,
        price: Number(priceQuote),
      });
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function onSubmitOrder() {
    setBusy(true);
    setError(null);
    try {
      const body: Record<string, unknown> = {
        symbol: symOrder,
        side,
        order_type: orderType,
        quantity: Number(qty),
      };
      if (orderType === "limit") body.limit_price = Number(limitPx);
      await apiPost<Order>("/api/orders", body);
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function onCancel(id: number) {
    setBusy(true);
    setError(null);
    try {
      await apiPost(`/api/orders/${id}/cancel`);
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="paper-grid">
      {error && <div className="err card">{error}</div>}
      <section className="card">
        <h2>账户</h2>
        {account ? (
          <>
            <div className="row">
              <span>
                现金 <strong>{account.cash.toFixed(2)}</strong>
              </span>
              <span className="ok">{account.mode}</span>
            </div>
            <table>
              <thead>
                <tr>
                  <th>标的</th>
                  <th>数量</th>
                  <th>均价</th>
                </tr>
              </thead>
              <tbody>
                {account.positions.length === 0 ? (
                  <tr>
                    <td colSpan={3}>
                      <em>无持仓</em>
                    </td>
                  </tr>
                ) : (
                  account.positions.map((p) => (
                    <tr key={p.symbol}>
                      <td>{p.symbol}</td>
                      <td>{p.quantity}</td>
                      <td>{p.avg_cost.toFixed(4)}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </>
        ) : (
          <em>加载中…</em>
        )}
      </section>

      <section className="card">
        <h2>参考行情（内存）</h2>
        <div className="row">
          <label>标的</label>
          <input value={symQuote} onChange={(e) => setSymQuote(e.target.value)} />
          <label>价格</label>
          <input value={priceQuote} onChange={(e) => setPriceQuote(e.target.value)} />
          <button type="button" disabled={busy} onClick={() => void onSetQuote()}>
            更新
          </button>
        </div>
        <table>
          <thead>
            <tr>
              <th>标的</th>
              <th>最新价</th>
            </tr>
          </thead>
          <tbody>
            {quotes.map((q) => (
              <tr key={q.symbol}>
                <td>{q.symbol}</td>
                <td>{q.last}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="card">
        <h2>下单（纸交易）</h2>
        <div className="row">
          <label>标的</label>
          <input value={symOrder} onChange={(e) => setSymOrder(e.target.value)} />
          <label>方向</label>
          <select value={side} onChange={(e) => setSide(e.target.value as "buy" | "sell")}>
            <option value="buy">买入</option>
            <option value="sell">卖出</option>
          </select>
          <label>类型</label>
          <select value={orderType} onChange={(e) => setOrderType(e.target.value as "market" | "limit")}>
            <option value="market">市价</option>
            <option value="limit">限价</option>
          </select>
        </div>
        <div className="row">
          <label>数量</label>
          <input value={qty} onChange={(e) => setQty(e.target.value)} />
          {orderType === "limit" && (
            <>
              <label>限价</label>
              <input value={limitPx} onChange={(e) => setLimitPx(e.target.value)} />
            </>
          )}
          <button type="button" disabled={busy} onClick={() => void onSubmitOrder()}>
            提交
          </button>
        </div>
      </section>

      <section className="card">
        <h2>最近委托</h2>
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>标的</th>
              <th>方向</th>
              <th>类型</th>
              <th>量</th>
              <th>状态</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {orders.slice(0, 12).map((o) => (
              <tr key={o.id}>
                <td>{o.id}</td>
                <td>{o.symbol}</td>
                <td>{o.side}</td>
                <td>{o.order_type}</td>
                <td>{o.quantity}</td>
                <td>{o.status}</td>
                <td>
                  {o.status === "pending" || o.status === "partial" ? (
                    <button type="button" className="secondary" disabled={busy} onClick={() => void onCancel(o.id)}>
                      撤单
                    </button>
                  ) : (
                    "—"
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="card wide">
        <h2>成交记录</h2>
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>订单</th>
              <th>标的</th>
              <th>方向</th>
              <th>量</th>
              <th>价</th>
              <th>费</th>
            </tr>
          </thead>
          <tbody>
            {trades.slice(0, 20).map((t) => (
              <tr key={t.id}>
                <td>{t.id}</td>
                <td>{t.order_id}</td>
                <td>{t.symbol}</td>
                <td>{t.side}</td>
                <td>{t.quantity}</td>
                <td>{t.price}</td>
                <td>{t.fee.toFixed(4)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
