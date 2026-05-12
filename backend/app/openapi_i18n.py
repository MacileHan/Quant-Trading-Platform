"""OpenAPI 文档中英文：生成两套 schema，由 Swagger UI 顶部下拉切换。"""

from __future__ import annotations

import copy
from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

# 路由里使用的英文 tag 名 -> 各语言展示名
_TAG_KEYS = (
    "health",
    "system",
    "auth",
    "data",
    "backtest",
    "account",
    "orders",
    "market",
    "strategies",
    "integrations",
)

TAG_DISPLAY_NAME: dict[str, dict[str, str]] = {
    "en": {k: k for k in _TAG_KEYS},
    "zh": {
        "health": "健康检查",
        "system": "系统",
        "auth": "鉴权",
        "data": "数据",
        "backtest": "回测",
        "account": "账户",
        "orders": "订单",
        "market": "行情",
        "strategies": "策略",
        "integrations": "外部集成",
    },
}

TAG_DESCRIPTION: dict[str, dict[str, str]] = {
    "en": {
        "health": "Liveness probe",
        "system": "Runtime environment and live-broker readiness",
        "auth": "JWT login for browser sessions (optional alongside API key)",
        "data": "Historical OHLCV ingest (yfinance), A-share daily via AKShare, and mock CN bars",
        "backtest": "Simple strategy backtests on stored bars",
        "account": "Default paper-trading account and positions",
        "orders": "Place, list, cancel orders; list trades",
        "market": "In-memory reference quotes and price-triggered matching",
        "strategies": "AI and script strategies (script execution not enabled in v1)",
        "integrations": "HTTP proxy to optional sidecars (e.g. ai-hedge-fund)",
    },
    "zh": {
        "health": "服务存活探测",
        "system": "运行环境与实盘适配器说明",
        "auth": "JWT 浏览器登录（可与 API Key 并存）",
        "data": "历史 K 线入库（yfinance）、A 股 AKShare 日线与 mock 占位数据",
        "backtest": "基于已存 K 线的简单回测",
        "account": "默认模拟盘账户与持仓",
        "orders": "下单、查询委托、撤单与成交",
        "market": "内存参考价与价格驱动撮合",
        "strategies": "AI 与脚本策略（首期不执行用户脚本）",
        "integrations": "可选侧车 HTTP 代理（如 ai-hedge-fund）",
    },
}

OPENAPI_INFO: dict[str, dict[str, str]] = {
    "en": {
        "title": "Quant Trading Platform",
        "description": "Paper trading API. Use the **top bar** to switch OpenAPI language (English / 中文).",
    },
    "zh": {
        "title": "量化交易平台",
        "description": "模拟盘（纸交易）API。请在 **顶部下拉框** 切换文档语言（English / 中文）。",
    },
}

# operationId 由 FastAPI 根据路由自动生成，勿随意改名（与此处 key 对齐）
OPERATION_I18N: dict[str, dict[str, dict[str, str]]] = {
    "en": {
        "root__get": {
            "summary": "Root",
            "description": "Entry links.",
        },
        "health_api_health_get": {
            "summary": "Health check",
            "description": "Returns `status` and `environment` (dev/paper/prod) when the service is up.",
        },
        "get_default_account_api_account_get": {
            "summary": "Get default account",
            "description": "Cash balance and non-zero positions for the `default` paper account.",
        },
        "list_orders_api_orders_get": {
            "summary": "List orders",
            "description": "Orders for the default account, newest first.",
        },
        "create_order_api_orders_post": {
            "summary": "Create order",
            "description": "Market/limit orders; partial fills when cash or position is insufficient; limit orders rest until price crosses, then FIFO match on reference updates.",
        },
        "cancel_order_api_orders__order_id__cancel_post": {
            "summary": "Cancel order",
            "description": "Cancels remaining quantity on `pending` or `partial` orders.",
        },
        "list_trades_api_orders_trades_get": {
            "summary": "List trades",
            "description": "Executed trades for the default account.",
        },
        "list_quotes_api_market_quotes_get": {
            "summary": "List reference quotes",
            "description": "All symbols and last reference prices in memory.",
        },
        "get_quote_api_market_quote__symbol__get": {
            "summary": "Get quote",
            "description": "Last reference price for one symbol.",
        },
        "set_quote_api_market_quote_post": {
            "summary": "Set reference quote",
            "description": "Updates in-memory last price and runs FIFO limit matching for that symbol.",
        },
        "live_broker_status_api_system_live_broker_get": {
            "summary": "Live broker status",
            "description": "Whether a real broker adapter is wired (placeholder until exchange API integration).",
        },
        "ingest_ohlcv_api_data_ingest_post": {
            "summary": "Ingest OHLCV",
            "description": "Pull daily bars via default provider (yfinance), upsert into SQLite, sync last close to memory quotes, then match resting limits.",
        },
        "ingest_cn_ohlcv_api_data_ingest_cn_post": {
            "summary": "Ingest A-share daily (AKShare)",
            "description": "Pull CN A-share daily bars via AKShare (Eastmoney-backed), upsert into `bars`; symbols like `600000.SH` or 6-digit code. Requires network.",
        },
        "list_bars_api_bars_get": {
            "summary": "List stored bars",
            "description": "Query persisted OHLCV bars for charting and backtests.",
        },
        "backtest_sma_crossover_api_backtest_sma_post": {
            "summary": "SMA crossover backtest",
            "description": "Simple dual-SMA strategy on stored closes; returns return, drawdown, approximate Sharpe, equity samples.",
        },
        "login_api_auth_login_post": {
            "summary": "Login (JWT)",
            "description": "Returns a Bearer token when `APP_LOGIN_USER` / `APP_LOGIN_PASSWORD` are configured.",
        },
        "read_me_api_auth_me_get": {
            "summary": "Current user",
            "description": "Decode Bearer JWT when login is enabled; 401 if missing/invalid.",
        },
        "auth_status_api_auth_status_get": {
            "summary": "Auth flags",
            "description": "Public: whether JWT login and/or API key are required for write routes.",
        },
        "ingest_mock_cn_api_data_ingest_mock_post": {
            "summary": "Ingest mock CN daily bars",
            "description": "Deterministic placeholder A-share style OHLCV for UI wiring (not real market data).",
        },
        "list_strategies_api_strategies_get": {
            "summary": "List strategies",
            "description": "Saved AI/script strategies (newest first).",
        },
        "create_strategy_api_strategies_post": {
            "summary": "Create strategy",
            "description": "Create an `ai` strategy (JSON body forwarded to sidecar) or `script` strategy (stored only in v1).",
        },
        "get_strategy_api_strategies__strategy_id__get": {
            "summary": "Get strategy",
            "description": "Fetch one strategy by id.",
        },
        "update_strategy_api_strategies__strategy_id__put": {
            "summary": "Update strategy",
            "description": "Partial update of name, symbol, config_json, script_body, status.",
        },
        "delete_strategy_api_strategies__strategy_id__delete": {
            "summary": "Delete strategy",
            "description": "Remove a strategy record.",
        },
        "run_strategy_api_strategies__strategy_id__run_post": {
            "summary": "Run strategy",
            "description": "`ai`: stream proxy to ai-hedge-fund using `config_json` as request body. `script`: HTTP 202, no code execution in v1.",
        },
        "ai_hedge_fund_run_direct_api_integrations_ai_hedge_fund_run_post": {
            "summary": "Proxy ai-hedge-fund run",
            "description": "Forward JSON body to sidecar `POST /hedge-fund/run` (SSE). Requires `AI_HEDGE_FUND_BASE_URL`.",
        },
    },
    "zh": {
        "root__get": {
            "summary": "根路径",
            "description": "返回文档与 API 入口链接。",
        },
        "health_api_health_get": {
            "summary": "健康检查",
            "description": "返回 `status` 与运行环境 `environment`（dev/paper/prod）。",
        },
        "get_default_account_api_account_get": {
            "summary": "查询默认账户",
            "description": "返回 `default` 模拟账户现金与非零持仓。",
        },
        "list_orders_api_orders_get": {
            "summary": "委托列表",
            "description": "默认账户的委托，按创建时间倒序。",
        },
        "create_order_api_orders_post": {
            "summary": "下单",
            "description": "市价/限价；资金或持仓不足时可部分成交；限价未穿越则挂单，参考价变化时按委托 ID 顺序（FIFO）撮合。",
        },
        "cancel_order_api_orders__order_id__cancel_post": {
            "summary": "撤单",
            "description": "撤销 `pending` 或 `partial` 委托的剩余未成交量。",
        },
        "list_trades_api_orders_trades_get": {
            "summary": "成交列表",
            "description": "默认账户的成交记录。",
        },
        "list_quotes_api_market_quotes_get": {
            "summary": "参考行情列表",
            "description": "内存中全部标的及其参考价。",
        },
        "get_quote_api_market_quote__symbol__get": {
            "summary": "查询单个参考价",
            "description": "按标的查询最新参考价。",
        },
        "set_quote_api_market_quote_post": {
            "summary": "设置参考价",
            "description": "更新内存最新价，并对该标的执行限价 FIFO 撮合。",
        },
        "live_broker_status_api_system_live_broker_get": {
            "summary": "实盘适配器状态",
            "description": "是否已接入真实券商/交易所 API（当前为占位）。",
        },
        "ingest_ohlcv_api_data_ingest_post": {
            "summary": "拉取并入库 K 线",
            "description": "经默认数据源（yfinance）拉取日线，写入 SQLite，同步最新收盘价到内存行情并触发挂单撮合。",
        },
        "ingest_cn_ohlcv_api_data_ingest_cn_post": {
            "summary": "A 股日线入库（AKShare）",
            "description": "经 AKShare 拉取 A 股日线写入 bars；标的如 600000.SH、000001.SZ 或 6 位代码；需网络。",
        },
        "list_bars_api_bars_get": {
            "summary": "查询已存 K 线",
            "description": "按标的与时间周期读取库中 OHLCV，供图表与回测使用。",
        },
        "backtest_sma_crossover_api_backtest_sma_post": {
            "summary": "双均线回测",
            "description": "对已入库收盘价做快慢均线交叉简单回测，返回收益、回撤、近似夏普与权益曲线采样。",
        },
        "login_api_auth_login_post": {
            "summary": "登录获取 JWT",
            "description": "当配置了 APP_LOGIN_USER / APP_LOGIN_PASSWORD 时返回 Bearer 令牌。",
        },
        "read_me_api_auth_me_get": {
            "summary": "当前登录用户",
            "description": "解析 Authorization Bearer；未配置登录时返回未启用状态；已启用时无效令牌返回 401。",
        },
        "auth_status_api_auth_status_get": {
            "summary": "鉴权开关",
            "description": "无需鉴权：返回是否启用 JWT 登录、是否要求 API Key（写路由）。",
        },
        "ingest_mock_cn_api_data_ingest_mock_post": {
            "summary": "占位 A 股日线入库",
            "description": "写入可重复的 A 股样式假 K 线（非真实行情），用于前端联调。",
        },
        "list_strategies_api_strategies_get": {
            "summary": "策略列表",
            "description": "已保存的 AI/脚本策略，按 id 倒序。",
        },
        "create_strategy_api_strategies_post": {
            "summary": "新建策略",
            "description": "创建 `ai`（config_json 将转发侧车）或 `script`（首期仅存储）。",
        },
        "get_strategy_api_strategies__strategy_id__get": {
            "summary": "获取策略",
            "description": "按 id 读取单条策略。",
        },
        "update_strategy_api_strategies__strategy_id__put": {
            "summary": "更新策略",
            "description": "更新名称、标的、config_json、脚本正文或状态等字段。",
        },
        "delete_strategy_api_strategies__strategy_id__delete": {
            "summary": "删除策略",
            "description": "删除策略记录。",
        },
        "run_strategy_api_strategies__strategy_id__run_post": {
            "summary": "运行策略",
            "description": "`ai`：将 config_json 作为请求体流式转发至 ai-hedge-fund。`script`：返回 202，当前版本不执行用户代码。",
        },
        "ai_hedge_fund_run_direct_api_integrations_ai_hedge_fund_run_post": {
            "summary": "代理 ai-hedge-fund 运行",
            "description": "将 JSON 请求体转发至侧车 POST /hedge-fund/run（SSE）；需配置 AI_HEDGE_FUND_BASE_URL。",
        },
    },
}

_RESPONSE_PHRASES = {
    "en": {},
    "zh": {"Successful Response": "成功响应"},
}

_openapi_cache: dict[str, dict[str, Any]] = {}


def _rewrite_responses_descriptions(schema: dict[str, Any], lang: str) -> None:
    phrases = _RESPONSE_PHRASES.get(lang) or {}
    if not phrases:
        return

    def walk(obj: Any) -> None:
        if isinstance(obj, dict):
            if "description" in obj and obj["description"] in phrases:
                obj["description"] = phrases[obj["description"]]
            for v in obj.values():
                walk(v)
        elif isinstance(obj, list):
            for v in obj:
                walk(v)

    walk(schema.get("paths", {}))


def build_openapi_schema(app: FastAPI, lang: str) -> dict[str, Any]:
    if lang in _openapi_cache:
        return copy.deepcopy(_openapi_cache[lang])

    info = OPENAPI_INFO[lang]
    schema = get_openapi(
        title=info["title"],
        version="0.1.0",
        description=info["description"],
        routes=app.routes,
    )

    display = TAG_DISPLAY_NAME[lang]
    desc = TAG_DESCRIPTION[lang]
    schema["tags"] = [{"name": display[k], "description": desc[k]} for k in _TAG_KEYS]

    op_i18n = OPERATION_I18N[lang]
    paths = schema.get("paths") or {}
    for _path, methods in paths.items():
        if not isinstance(methods, dict):
            continue
        for method, op in methods.items():
            if method not in ("get", "post", "put", "delete", "patch") or not isinstance(op, dict):
                continue
            oid = op.get("operationId")
            if oid and oid in op_i18n:
                t = op_i18n[oid]
                if t.get("summary"):
                    op["summary"] = t["summary"]
                if t.get("description"):
                    op["description"] = t["description"]
            tags = op.get("tags")
            if isinstance(tags, list):
                op["tags"] = [display.get(t, t) for t in tags]

    _rewrite_responses_descriptions(schema, lang)

    _openapi_cache[lang] = copy.deepcopy(schema)
    return copy.deepcopy(schema)


def clear_openapi_cache() -> None:
    _openapi_cache.clear()
