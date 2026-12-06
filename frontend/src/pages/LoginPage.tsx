/**
 * Login and registration on one page, switched with a toggle.
 */
import { useState } from "react";
import type { FormEvent } from "react";
import { errorMessage } from "../api";
import { useAuth } from "../auth";

export default function LoginPage() {
  const { login, register } = useAuth();

  // useState: a value React remembers between renders. Changing it with the
  // setter function makes React re-render the component with the new value.
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); // stop the browser's default full-page form submit
    setError(null);
    setBusy(true);
    try {
      if (mode === "login") await login(email, password);
      else await register(email, password);
      // No navigate() needed: the token changes, and App.tsx redirects to "/"
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false); // runs on success AND on error
    }
  }

  return (
    <div className="card narrow">
      <h1>{mode === "login" ? "Log in" : "Create account"}</h1>
      <p className="muted">Paste job postings, see your skill match, track every application.</p>

      <form onSubmit={handleSubmit} className="form">
        <label>
          Email
          {/* "Controlled input": React state is the single source of truth for its value */}
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </label>
        <label>
          Password {mode === "register" && <span className="muted">(at least 8 characters)</span>}
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            minLength={mode === "register" ? 8 : undefined}
            required
          />
        </label>
        {error && <p className="error">{error}</p>}
        <button type="submit" disabled={busy}>
          {busy ? "Please wait…" : mode === "login" ? "Log in" : "Create account"}
        </button>
      </form>

      <button
        className="link-button"
        onClick={() => {
          setMode(mode === "login" ? "register" : "login");
          setError(null);
        }}
      >
        {mode === "login" ? "No account yet? Create one" : "Already have an account? Log in"}
      </button>
    </div>
  );
}
