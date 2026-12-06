/**
 * The page layout and the routes (which URL shows which page).
 */
import type { ReactNode } from "react";
import { Navigate, NavLink, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth";
import AnalyzePage from "./pages/AnalyzePage";
import DashboardPage from "./pages/DashboardPage";
import LoginPage from "./pages/LoginPage";
import SkillsPage from "./pages/SkillsPage";

/** Route guard: shows the page only when logged in, otherwise redirects to /login.
 *  (This is for user experience only. The real protection is the backend,
 *  which rejects every request without a valid token.) */
function RequireAuth({ children }: { children: ReactNode }) {
  const { token } = useAuth();
  return token ? children : <Navigate to="/login" replace />;
}

export default function App() {
  const { token, logout } = useAuth();

  return (
    <div className="app">
      {/* The navigation bar is only shown when logged in */}
      {token && (
        <header className="topbar">
          <span className="brand">Job Tracker</span>
          <nav>
            {/* NavLink adds the class "active" to the link of the current page */}
            <NavLink to="/" end>Dashboard</NavLink>
            <NavLink to="/analyze">Analyze posting</NavLink>
            <NavLink to="/skills">My skills</NavLink>
          </nav>
          <button className="link-button" onClick={logout}>Log out</button>
        </header>
      )}

      <main className="content">
        <Routes>
          <Route path="/login" element={token ? <Navigate to="/" replace /> : <LoginPage />} />
          <Route path="/" element={<RequireAuth><DashboardPage /></RequireAuth>} />
          <Route path="/analyze" element={<RequireAuth><AnalyzePage /></RequireAuth>} />
          <Route path="/skills" element={<RequireAuth><SkillsPage /></RequireAuth>} />
          {/* Any unknown URL -> dashboard */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}
