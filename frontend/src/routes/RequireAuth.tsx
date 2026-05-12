import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

export default function RequireAuth() {
  const auth = useAuth();
  const loc = useLocation();

  if (auth.loading) {
    return (
      <div className="page-center muted">
        <p>加载中…</p>
      </div>
    );
  }

  const token = sessionStorage.getItem("access_token");
  const needGate = auth.loginEnabled && !token && !auth.hasApiKeyHeader;
  if (needGate && loc.pathname !== "/login") {
    return <Navigate to="/login" replace state={{ from: loc.pathname }} />;
  }

  return <Outlet />;
}
