# 量化交易平台（MVP）

个人量化交易平台骨架：**FastAPI + SQLite 模拟盘（纸交易）** 与 **Vite + React + TypeScript** 控制台。详细设计见 [Document/平台搭建计划书.md](Document/平台搭建计划书.md)。

## 环境要求

- **Python 3.10+**（仓库在仅存在 Python 3.6 的机器上请使用 `py -3.10` 创建虚拟环境）
- **Node.js 20+**（自带 `npm`；用于安装依赖与运行前端。Windows 可用 `winget install -e --id OpenJS.NodeJS.LTS` 安装 LTS。若暂未安装 Node，可先只运行后端，通过 [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) 调试 API）

## 后端

```powershell
Set-Location "d:\Quant Trading Platform\backend"
py -3.10 -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- OpenAPI 文档：<http://127.0.0.1:8000/docs>（Swagger UI **顶部下拉** 可切换 **English / 中文** OpenAPI 描述）  
- SQLite 数据库文件默认：`backend/quant_platform.db`（可在 `backend/.env` 中覆盖 `DATABASE_URL`）  
- CORS 默认允许 `http://localhost:5173`；可在 `backend/.env` 设置 `CORS_ORIGINS`（逗号分隔）
- **环境**：`APP_ENVIRONMENT` 取 `dev` | `paper` | `prod`，在 `/api/health` 中返回。
- **API Key（可选）**：在 `backend/.env` 设置 `API_KEY` 后，写入类接口需请求头 `X-API-Key`（或与 **JWT 二选一**，见 `app.deps.write_auth`）：`POST /api/data/ingest`、`POST /api/data/ingest-cn`、`POST /api/data/ingest-mock`、`POST /api/backtest/sma`、`POST /api/orders`、`POST /api/orders/{id}/cancel`、`POST /api/market/quote`，以及策略与集成相关 `POST/PUT/DELETE /api/strategies/*`、`POST /api/strategies/{id}/run`、`POST /api/integrations/ai-hedge-fund/run`。
- **浏览器登录（可选）**：`APP_LOGIN_USER`、`APP_LOGIN_PASSWORD` 非空时启用 `POST /api/auth/login` 与 `GET /api/auth/me`；`JWT_SECRET`（可选，未设则开发环境使用内置占位，生产务必配置）、`JWT_EXPIRE_MINUTES`。前端可将令牌存 `sessionStorage`，请求头 `Authorization: Bearer <token>`。公开 `GET /api/auth/status` 返回是否启用登录 / 是否要求 API Key。
- **ai-hedge-fund 侧车（可选）**：`AI_HEDGE_FUND_BASE_URL` 指向已启动的 [ai-hedge-fund](https://github.com/virattt/ai-hedge-fund) 服务根地址；本仓库 `POST /api/integrations/ai-hedge-fund/run` 与 AI 类型策略的 `POST /api/strategies/{id}/run` 将 JSON 体 **流式转发** 至对方 `POST /hedge-fund/run`（SSE）。未配置时 AI 运行返回 `503`。
- **策略**：`GET/POST/PUT/DELETE /api/strategies`；`type=script` 的 `run` 仅返回 **202** 说明（首期不执行用户代码）；`type=ai` 使用策略的 `config_json` 作为转发请求体。
- **K 线与数据**：`POST /api/data/ingest` 使用默认 **yfinance**；`POST /api/data/ingest-cn` 使用 **AKShare** 拉取 **A 股真实日线**（需网络，数据源以东财等接口为准）；`POST /api/data/ingest-mock` 写入占位假数据（可设 `seed`）；`GET /api/bars` 查询已存 K 线。
- **bars 库容清理（可选）**：`BAR_DB_RETENTION_DAYS` 大于 `0` 时，按行 **`created_at`（首次插入时间）** 删除早于保留期的 `bars` 记录；进程内由 **APScheduler** 按 `BAR_PRUNE_CRON_HOUR` / `BAR_PRUNE_CRON_MINUTE`（服务器本地时间）每日执行。也可手动：`Set-Location backend; .\.venv\Scripts\python -m app.jobs.prune_bars`。`AKSHARE_REQUEST_DELAY_SECONDS` 控制 AKShare 请求间隔。
- **回测**：`POST /api/backtest/sma` 对已入库收盘价做双均线交叉示例，返回收益、最大回撤、近似夏普与权益曲线采样。
- **实盘占位**：`GET /api/system/live-broker` 说明 `LiveBroker` 接入状态（未接券商 API 前勿用于实盘）。

## 模拟盘说明

- 参考价由内存行情服务维护；默认标的 `DEMO` 初始价 `100`；拉取 K 线入库后会用**最新收盘价**更新内存价。
- **市价单**：按当前参考价撮合；资金或持仓不足时可**部分成交**（`partial`）。
- **限价单**：价格未穿越时挂单；穿越或更新参考价时按委托 **ID 升序（FIFO）** 撮合；支持部分成交与撤单（`pending` / `partial` 的剩余量）。
- 手续费按成交名义本金的万分之五简化计算。

## 目录结构

| 路径 | 说明 |
|------|------|
| `backend/app` | FastAPI、`PaperBroker` / `LiveBroker`、行情与数据路由 |
| `backend/app/data_providers` | 历史行情抽象、yfinance 与 **AKShare（A 股）** 实现 |
| `backend/app/backtest` | 示例回测逻辑 |
| `frontend/src` | React 控制台（路由、登录、模拟盘 / 交易盘 / 大盘） |
| `Document/` | 平台搭建计划书、[版本迭代更新](Document/版本迭代更新.md) |

## 快速试用（需网络：yfinance / AKShare）

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/data/ingest-cn" -H "Content-Type: application/json" -d "{\"symbol\":\"600000.SH\",\"timeframe\":\"1d\"}"
curl.exe -X POST "http://127.0.0.1:8000/api/data/ingest" -H "Content-Type: application/json" -d "{\"symbol\":\"AAPL\",\"timeframe\":\"1d\"}"
curl.exe -X POST "http://127.0.0.1:8000/api/backtest/sma" -H "Content-Type: application/json" -d "{\"symbol\":\"600000.SH\",\"timeframe\":\"1d\",\"fast\":5,\"slow\":20}"
```

（若启用 `API_KEY`，上述 `curl` 需增加 `-H "X-API-Key: <你的密钥>"`。）

## 前端

在 **PowerShell** 下若系统禁止运行脚本，`npm` 可能指向 `npm.ps1` 并报错。请优先使用 **`npm.cmd`**，或直接运行仓库里的 **`dev.cmd`**（不经过 `.ps1`）。

- **路由**：`/paper`（模拟盘：数据 / 交易 / 回测 / 策略）、`/live`（交易盘说明）、`/board`（大盘占位表）。根路径重定向到模拟盘。
- **鉴权**：若后端启用登录，未带 JWT 且未配置前端环境变量 `VITE_API_KEY` 时会进入登录页；`VITE_API_KEY` 与浏览器 JWT 二选一满足写接口（与后端 `API_KEY` 一致）。令牌默认存 **`sessionStorage`**。
- **图表**：K 线使用 `lightweight-charts`；AI 运行与侧车直发使用 `fetch` 读取 **SSE 流**（非 `EventSource` POST）。

```powershell
Set-Location "d:\Quant Trading Platform\frontend"
npm.cmd install
npm.cmd run dev
```

或（资源管理器中也可双击）：

```text
frontend\dev.cmd
```

开发服务器将 **/api** 代理到 `http://127.0.0.1:8000`，与 Vite 默认端口 5173 配合使用。

### 若提示「无法将 npm 项识别为 cmdlet」

安装 Node 后若 **未重启 Cursor / 未新开终端**，当前会话的 PATH 可能仍是旧的。任选其一：

1. **关闭当前终端标签页，再开一个新终端**，再执行 `npm.cmd run dev`。  
2. **在当前 PowerShell 刷新 PATH**：

```powershell
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
```

3. **`frontend\dev.cmd`**：内部使用 `npm.cmd`，不依赖 PowerShell 脚本策略。

### 若提示「禁止运行脚本 / Execution_Policies」

PowerShell 默认可能拦截 **`npm.ps1`** 以及任意 **`.ps1`**（含 `dev.ps1`）。请改用 **`npm.cmd`** 或双击 / 运行 **`frontend\dev.cmd`**，二者不依赖脚本策略。

```powershell
npm.cmd run dev
```

若仍希望在本机运行 `.ps1`，可（一次性）放宽当前用户策略：

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```