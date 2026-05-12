import { useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

export default function LoginPage() {
  const auth = useAuth();
  const nav = useNavigate();
  const loc = useLocation() as { state?: { from?: string } };
  const [u, setU] = useState("");
  const [p, setP] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (!auth.loading && !auth.loginEnabled) {
    return <Navigate to="/paper" replace />;
  }

  const token = sessionStorage.getItem("access_token");
  if (!auth.loading && auth.loginEnabled && (token || auth.hasApiKeyHeader)) {
    return <Navigate to={loc.state?.from || "/paper"} replace />;
  }

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setErr(null);
    try {
      await auth.login(u, p);
      nav(loc.state?.from || "/paper", { replace: true });
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login-wrap">
      <form className="login-card card" onSubmit={(e) => void onSubmit(e)}>
        <h1>登录</h1>
        <p className="muted small">使用后端配置的 APP_LOGIN_USER / APP_LOGIN_PASSWORD；或在前端 .env 设置 VITE_API_KEY 以使用 API Key 代替 JWT。</p>
        {err && <div className="err">{err}</div>}
        <label>
          用户名
          <input value={u} onChange={(e) => setU(e.target.value)} autoComplete="username" required />
        </label>
        <label>
          密码
          <input
            type="password"
            value={p}
            onChange={(e) => setP(e.target.value)}
            autoComplete="current-password"
            required
          />
        </label>
        <button type="submit" disabled={busy}>
          {busy ? "登录中…" : "登录"}
        </button>
      </form>
    </div>
  );
}
