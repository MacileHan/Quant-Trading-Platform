import { Navigate, Route, Routes } from "react-router-dom";
import BoardPage from "../pages/BoardPage";
import LivePage from "../pages/LivePage";
import PaperPage from "../pages/PaperPage";
import AppLayout from "./AppLayout";
import LoginPage from "./LoginPage";
import RequireAuth from "./RequireAuth";

export default function AppRouter() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<RequireAuth />}>
        <Route element={<AppLayout />}>
          <Route index element={<Navigate to="/paper" replace />} />
          <Route path="paper" element={<PaperPage />} />
          <Route path="live" element={<LivePage />} />
          <Route path="board" element={<BoardPage />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/paper" replace />} />
    </Routes>
  );
}
