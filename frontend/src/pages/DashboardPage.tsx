/**
 * The dashboard: counts per status, the list of applications (change status,
 * delete, filter) and a form to add one by hand.
 */
import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";
import * as api from "../api";
import { STATUSES } from "../types";
import type { Application, ApplicationStats, ApplicationStatus } from "../types";

const EMPTY_FORM = {
  company: "",
  role_title: "",
  status: "applied" as ApplicationStatus,
  applied_date: "",
  job_url: "",
};

export default function DashboardPage() {
  const [applications, setApplications] = useState<Application[]>([]);
  const [stats, setStats] = useState<ApplicationStats | null>(null);
  const [filter, setFilter] = useState<ApplicationStatus | "">(""); // "" = all
  const [form, setForm] = useState(EMPTY_FORM);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  // Load list + stats. useCallback with [filter]: a new load function is made
  // only when the filter changes, and the effect below then re-runs.
  const load = useCallback(async () => {
    try {
      setError(null);
      // Promise.all: send both requests at the same time, wait for both
      const [apps, newStats] = await Promise.all([
        api.getApplications(filter || undefined),
        api.getStats(),
      ]);
      setApplications(apps);
      setStats(newStats);
    } catch (err) {
      setError(api.errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [filter]);

  useEffect(() => {
    void load(); // "void": we deliberately don't wait for the promise here
  }, [load]);

  async function handleAdd(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    try {
      await api.createApplication({
        company: form.company,
        role_title: form.role_title,
        status: form.status,
        // Empty inputs must be sent as null: the backend can't parse "" as a date
        applied_date: form.applied_date || null,
        job_url: form.job_url || null,
      });
      setForm(EMPTY_FORM);
      await load();
    } catch (err) {
      setError(api.errorMessage(err));
    }
  }

  async function changeStatus(id: number, status: ApplicationStatus) {
    try {
      await api.updateApplication(id, { status }); // PATCH: only the changed field
      await load();
    } catch (err) {
      setError(api.errorMessage(err));
    }
  }

  async function remove(app: Application) {
    if (!window.confirm(`Delete the application at ${app.company}?`)) return;
    try {
      await api.deleteApplication(app.id);
      await load();
    } catch (err) {
      setError(api.errorMessage(err));
    }
  }

  // Helper to update one field of the form object (creates a NEW object)
  const updateForm = (field: keyof typeof EMPTY_FORM, value: string) =>
    setForm({ ...form, [field]: value } as typeof EMPTY_FORM);

  if (loading) return <p className="muted">Loading…</p>;

  return (
    <div className="stack">
      {/* ---- stats cards; clicking one filters the list ---- */}
      {stats && (
        <div className="stats">
          <button className={`stat ${filter === "" ? "selected" : ""}`} onClick={() => setFilter("")}>
            <strong>{stats.total}</strong>
            <span>All</span>
          </button>
          {STATUSES.map((s) => (
            <button
              key={s}
              className={`stat status-${s} ${filter === s ? "selected" : ""}`}
              onClick={() => setFilter(s)}
            >
              <strong>{stats.by_status[s]}</strong>
              <span>{s}</span>
            </button>
          ))}
        </div>
      )}

      {error && <p className="error">{error}</p>}

      {/* ---- applications table ---- */}
      <div className="card">
        <h2>Applications {filter && <span className="muted">({filter})</span>}</h2>
        {applications.length === 0 ? (
          <p className="muted">No applications yet. Add one below or analyze a posting.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Company</th>
                <th>Role</th>
                <th>Status</th>
                <th>Applied</th>
                <th>Notes</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {applications.map((app) => (
                <tr key={app.id}>
                  <td>
                    {app.job_url ? (
                      <a href={app.job_url} target="_blank" rel="noreferrer">{app.company}</a>
                    ) : (
                      app.company
                    )}
                  </td>
                  <td>{app.role_title}</td>
                  <td>
                    <select
                      className={`status-${app.status}`}
                      value={app.status}
                      onChange={(e) => changeStatus(app.id, e.target.value as ApplicationStatus)}
                    >
                      {STATUSES.map((s) => (
                        <option key={s} value={s}>{s}</option>
                      ))}
                    </select>
                  </td>
                  <td>{app.applied_date ?? "–"}</td>
                  <td className="notes">{app.notes ?? ""}</td>
                  <td>
                    <button className="link-button danger" onClick={() => remove(app)}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* ---- add form ---- */}
      <div className="card">
        <h2>Add application</h2>
        <form onSubmit={handleAdd} className="form grid-form">
          <label>
            Company
            <input value={form.company} onChange={(e) => updateForm("company", e.target.value)} required maxLength={200} />
          </label>
          <label>
            Role
            <input value={form.role_title} onChange={(e) => updateForm("role_title", e.target.value)} required maxLength={200} />
          </label>
          <label>
            Status
            <select value={form.status} onChange={(e) => updateForm("status", e.target.value)}>
              {STATUSES.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </label>
          <label>
            Applied on
            <input type="date" value={form.applied_date} onChange={(e) => updateForm("applied_date", e.target.value)} />
          </label>
          <label className="span-2">
            Job URL (optional)
            <input type="url" value={form.job_url} onChange={(e) => updateForm("job_url", e.target.value)} maxLength={500} />
          </label>
          <button type="submit">Add</button>
        </form>
      </div>
    </div>
  );
}
