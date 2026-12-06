/**
 * Edit your skills profile: add skills as "chips", remove them, then save.
 */
import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import * as api from "../api";

export default function SkillsPage() {
  const [skills, setSkills] = useState<string[]>([]);
  const [newSkill, setNewSkill] = useState("");
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  // useEffect with [] = run once, when the page first appears: load the skills
  useEffect(() => {
    api
      .getSkills()
      .then(setSkills)
      .catch((err) => setError(api.errorMessage(err)))
      .finally(() => setLoading(false));
  }, []);

  function addSkill(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const name = newSkill.trim();
    const alreadyThere = skills.some((s) => s.toLowerCase() === name.toLowerCase());
    if (name && !alreadyThere) {
      // Never change state arrays in place (skills.push): create a NEW array.
      // React compares references to detect changes.
      setSkills([...skills, name]);
      setStatus("Unsaved changes");
    }
    setNewSkill("");
  }

  function removeSkill(name: string) {
    setSkills(skills.filter((s) => s !== name));
    setStatus("Unsaved changes");
  }

  async function save() {
    setError(null);
    try {
      // The backend removes duplicates and returns the cleaned list
      setSkills(await api.saveSkills(skills));
      setStatus("Saved ✓");
    } catch (err) {
      setError(api.errorMessage(err));
    }
  }

  if (loading) return <p className="muted">Loading…</p>;

  return (
    <div className="card">
      <h1>My skills</h1>
      <p className="muted">
        Job postings are compared against this list. Spelling variants are matched automatically
        (e.g. “Postgres” = “PostgreSQL”).
      </p>

      <form onSubmit={addSkill} className="inline-form">
        <input
          value={newSkill}
          onChange={(e) => setNewSkill(e.target.value)}
          placeholder="Add a skill, e.g. Python"
          maxLength={100}
        />
        <button type="submit">Add</button>
      </form>

      <div className="chips">
        {skills.length === 0 && <span className="muted">No skills yet.</span>}
        {/* key: helps React track which item is which when the list changes */}
        {skills.map((skill) => (
          <span key={skill} className="chip">
            {skill}
            <button aria-label={`Remove ${skill}`} onClick={() => removeSkill(skill)}>×</button>
          </span>
        ))}
      </div>

      {error && <p className="error">{error}</p>}
      <div className="row">
        <button onClick={save}>Save skills</button>
        {status && <span className="muted">{status}</span>}
      </div>
    </div>
  );
}
