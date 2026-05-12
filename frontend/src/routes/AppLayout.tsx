import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

export default function AppLayout() {
  const auth = useAuth();

  return (
    <div className="shell">
      <header className="topnav">
        <div className="brand">量化平台</div>
        <nav className="navlinks">
          <NavLink to="/paper" className={({ isActive }) => (isActive ? "active" : "")}>
            模拟盘
          </NavLink>
          <NavLink to="/live" className={({ isActive }) => (isActive ? "active" : "")}>
            交易盘
          </NavLink>
          <NavLink to="/board" className={({ isActive }) => (isActive ? "active" : "")}>
            大盘
          </NavLink>
        </nav>
        <div className="nav-user">
          {auth.loginEnabled ? (
            auth.username ? (
              <>
                <span className="muted">{auth.username}</span>
                <button type="button" className="secondary" onClick={() => auth.logout()}>
                  退出
                </button>
              </>
            ) : auth.hasApiKeyHeader ? (
              <span className="muted">X-API-Key（环境变量）</span>
            ) : null
          ) : (
            <span className="muted">未启用登录</span>
          )}
        </div>
      </header>
      <main className="main-outlet">
        <Outlet />
      </main>
    </div>
  );
}
