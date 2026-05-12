import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

type AuthStatus = {
  login_enabled: boolean;
  api_key_required: boolean;
};

type UserMe = {
  username: string | null;
  login_enabled: boolean;
};

type AuthContextValue = {
  loading: boolean;
  loginEnabled: boolean;
  apiKeyRequired: boolean;
  username: string | null;
  hasApiKeyHeader: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function useAuth(): AuthContextValue {
  const v = useContext(AuthContext);
  if (!v) throw new Error("useAuth must be used within AuthProvider");
  return v;
}

function readApiKeyFromEnv(): boolean {
  return Boolean((import.meta.env.VITE_API_KEY || "").trim().length);
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState<AuthStatus | null>(null);
  const [username, setUsername] = useState<string | null>(null);
  const hasApiKeyHeader = useMemo(() => readApiKeyFromEnv(), []);

  const refreshUser = useCallback(async () => {
    const sRes = await fetch("/api/auth/status");
    if (!sRes.ok) {
      setStatus({ login_enabled: false, api_key_required: false });
      setUsername(null);
      return;
    }
    const s = (await sRes.json()) as AuthStatus;
    setStatus(s);
    if (!s.login_enabled) {
      setUsername(null);
      return;
    }
    const token = sessionStorage.getItem("access_token");
    if (!token) {
      setUsername(null);
      return;
    }
    const meRes = await fetch("/api/auth/me", { headers: { Authorization: `Bearer ${token}` } });
    if (!meRes.ok) {
      sessionStorage.removeItem("access_token");
      setUsername(null);
      return;
    }
    const me = (await meRes.json()) as UserMe;
    setUsername(me.username);
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await refreshUser();
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [refreshUser]);

  const login = useCallback(async (u: string, p: string) => {
    const r = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: u, password: p }),
    });
    if (!r.ok) {
      let msg = "登录失败";
      try {
        const j = (await r.json()) as { detail?: string };
        if (j.detail) msg = j.detail;
      } catch {
        /* ignore */
      }
      throw new Error(msg);
    }
    const j = (await r.json()) as { access_token: string };
    sessionStorage.setItem("access_token", j.access_token);
    await refreshUser();
  }, [refreshUser]);

  const logout = useCallback(() => {
    sessionStorage.removeItem("access_token");
    setUsername(null);
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      loading,
      loginEnabled: status?.login_enabled ?? false,
      apiKeyRequired: status?.api_key_required ?? false,
      username,
      hasApiKeyHeader,
      login,
      logout,
      refreshUser,
    }),
    [loading, status, username, hasApiKeyHeader, login, logout, refreshUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
