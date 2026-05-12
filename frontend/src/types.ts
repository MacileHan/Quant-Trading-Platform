export type Account = {
  id: number;
  name: string;
  cash: number;
  mode: "paper";
  positions: { symbol: string; quantity: number; avg_cost: number }[];
};

export type Quote = { symbol: string; last: number };

export type Order = {
  id: number;
  account_id: number;
  symbol: string;
  side: string;
  order_type: string;
  quantity: number;
  limit_price: number | null;
  filled_quantity: number;
  status: string;
  created_at: string;
};

export type Trade = {
  id: number;
  order_id: number;
  symbol: string;
  side: string;
  quantity: number;
  price: number;
  fee: number;
  created_at: string;
};

export type BarOut = {
  symbol: string;
  timeframe: string;
  bar_start: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
};

export type BacktestSmaResponse = {
  symbol: string;
  timeframe: string;
  fast: number;
  slow: number;
  bars_used: number;
  trades: number;
  total_return: number;
  max_drawdown: number;
  sharpe_approx: number;
  equity_curve: { date?: string; equity?: number; [k: string]: string | number | undefined }[];
};

export type StrategyOut = {
  id: number;
  name: string;
  type: "ai" | "script";
  symbol: string | null;
  config_json: string;
  script_body: string;
  status: string;
  created_at: string;
  updated_at: string;
};
