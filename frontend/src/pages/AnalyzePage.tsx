/**
 * The AI feature: paste a posting -> see requirements, match score and gaps,
 * then save it as an application with one click.
 */
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import * as api from "../api";
import type { PostingAnalysis } from "../types";

const MIN_LENGTH = 50; // same limits as the backend's PostingInput
const MAX_LENGTH = 20000;

/** A list of skills shown as coloured chips. */
function SkillList({ title, items, kind }: { title: string; items: string[]; kind: "ok" | "missing" }) {
  return (
    <div>
      <h3>{title}</h3>
      <div className="chips">
        {items.length === 0 ? (
          <span className="muted">None</span>
        ) : (
          items.map((s) => <span key={s} className={`chip ${kind}`}>{s}</span>)
        )}
      </div>
    </div>
  );
}

function scoreClass(score: number | null): string {
  if (score === null) return "";
  if (score >= 75) return "good";
  if (score >= 50) return "medium";
  return "low";
}

export default function AnalyzePage() {
  const navigate = useNavigate();
  const [text, setText] = useState("");
  const [result, setResult] = useState<PostingAnalysis | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [skillCount, setSkillCount] = useState<number | null>(null);

  // Load the skills once, only to warn if the profile is empty
  useEffect(() => {
    api.getSkills().then((s) => setSkillCount(s.length)).catch(() => setSkillCount(null));
  }, []);

  async function analyze() {
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      setResult(await api.analyzePosting(text));
    } catch (err) {
      setError(api.errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function saveAsApplication() {
    if (!result) return;
    const { requirements: req, match } = result; // "destructuring": unpack fields into variables
    try {
      await api.createApplication({
        // The backend requires non-empty values; the LLM uses "" when unknown
        company: req.company || "Unknown company",
        role_title: req.job_title || "Untitled role",
        status: "saved",
        notes:
          `Match score: ${match.score ?? "n/a"}%. ` +
          `Missing required: ${match.missing_required.join(", ") || "none"}.`,
      });
      navigate("/"); // go to the dashboard
    } catch (err) {
      setError(api.errorMessage(err));
    }
  }

  const tooShort = text.trim().length < MIN_LENGTH;

  return (
    <div className="stack">
      <div className="card">
        <h1>Analyze a job posting</h1>
        {skillCount === 0 && (
          <p className="warning">
            Your skills list is empty, so every skill will show as missing.{" "}
            <Link to="/skills">Add your skills first</Link>.
          </p>
        )}
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Paste the full job posting here (English or German)…"
          rows={12}
          maxLength={MAX_LENGTH}
        />
        <div className="row">
          <button onClick={analyze} disabled={busy || tooShort}>
            {busy ? "Analyzing…" : "Analyze"}
          </button>
          <span className="muted">
            {text.length.toLocaleString()} / {MAX_LENGTH.toLocaleString()} characters
            {tooShort && text.length > 0 && ` (at least ${MIN_LENGTH})`}
          </span>
        </div>
        {error && <p className="error">{error}</p>}
      </div>

      {result && (
        <div className="card">
          <div className="result-header">
            <div>
              <h2>{result.requirements.job_title || "Untitled role"}</h2>
              <p className="muted">
                {[result.requirements.company, result.requirements.location, result.requirements.working_hours]
                  .filter(Boolean) // drop empty strings
                  .join(" · ")}
              </p>
              {result.requirements.languages.length > 0 && (
                <p className="muted">Languages: {result.requirements.languages.join(", ")}</p>
              )}
            </div>
            <div className={`score ${scoreClass(result.match.score)}`}>
              {result.match.score === null ? "–" : `${result.match.score}%`}
              <small>match</small>
            </div>
          </div>

          <div className="grid-2">
            <SkillList title="Required: you have" items={result.match.matched_required} kind="ok" />
            <SkillList title="Required: missing" items={result.match.missing_required} kind="missing" />
            <SkillList title="Nice to have: you have" items={result.match.matched_nice_to_have} kind="ok" />
            <SkillList title="Nice to have: missing" items={result.match.missing_nice_to_have} kind="missing" />
          </div>

          <button onClick={saveAsApplication}>Save as application</button>
        </div>
      )}
    </div>
  );
}
