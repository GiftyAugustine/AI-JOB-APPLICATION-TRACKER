/**
 * Entry point: index.html loads this file, which starts React.
 *
 * The wrappers, from outside in:
 * - StrictMode: extra checks in development (runs some code twice on purpose
 *   to reveal bugs; has no effect in the production build)
 * - BrowserRouter: enables page navigation without full page reloads
 * - AuthProvider: makes the login state available everywhere (auth.tsx)
 */
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import { AuthProvider } from "./auth";
import "./index.css";

// The "!" tells TypeScript: trust me, this element exists (it's in index.html)
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <App />
      </AuthProvider>
    </BrowserRouter>
  </StrictMode>,
);
