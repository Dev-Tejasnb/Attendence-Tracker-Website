import "./style.css";
import {
  createAttendanceLog,
  createGraceEntry,
  createSubject,
  deleteAttendanceLog,
  deleteGraceEntry,
  deleteSubject,
  getMe,
  getOverallStats,
  listAttendanceLogs,
  listGraceEntries,
  listSubjects,
  loginUser,
  registerUser,
  updateAttendanceLog,
  updateGraceEntry,
} from "./api.js";

const app = document.querySelector("#app");
const TOKEN_KEY = "attendance_tracker_token";
const now = new Date();

const state = {
  token: localStorage.getItem(TOKEN_KEY) || "",
  user: null,
  subjects: [],
  logs: [],
  graceEntries: [],
  stats: null,
  error: "",
  showRegisterModal: false,
  pendingDeleteGrace: null,
  pendingDeleteSubject: null,
  pendingDeleteLog: null,
  selectedSubjectId: null,
  calendarYear: now.getFullYear(),
  calendarMonth: now.getMonth(), // 0-indexed
  selectedDate: null, // YYYY-MM-DD
};

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function setError(message) {
  state.error = message;
  render();
}

async function loadDashboard() {
  if (!state.token) return;
  try {
    const [user, subjects, logs, graceEntries, stats] = await Promise.all([
      getMe(state.token),
      listSubjects(state.token),
      listAttendanceLogs(state.token),
      listGraceEntries(state.token),
      getOverallStats(state.token),
    ]);
    state.user = user;
    state.subjects = subjects;
    state.logs = logs;
    state.graceEntries = graceEntries;
    state.stats = stats;
    state.error = "";

    if (state.selectedSubjectId && !subjects.some((s) => s.id === state.selectedSubjectId)) {
      state.selectedSubjectId = null;
      state.selectedDate = null;
    }
  } catch (err) {
    if (err.status === 401) {
      logout();
      return;
    }
    state.error = err.message;
  }
  render();
}

function logout() {
  localStorage.removeItem(TOKEN_KEY);
  state.token = "";
  state.user = null;
  state.subjects = [];
  state.logs = [];
  state.graceEntries = [];
  state.stats = null;
  state.selectedSubjectId = null;
  state.selectedDate = null;
  state.pendingDeleteGrace = null;
  state.pendingDeleteSubject = null;
  state.pendingDeleteLog = null;
  render();
}

function subjectNameById(id) {
  const found = state.subjects.find((s) => s.id === id);
  return found ? found.name : id;
}

function pad2(n) {
  return String(n).padStart(2, "0");
}

function renderAuthView() {
  return `
    <section class="card auth-card">
      <div>
        <h1>Neon Attendance</h1>
        <p class="subtitle">Sign in to manage your subjects and attendance</p>
      </div>
      ${state.error ? `<div class="error-banner">${escapeHtml(state.error)}</div>` : ""}
      <form id="login-form" class="form-stack">
        <h2>Sign In</h2>
        <input name="email" type="email" placeholder="Email address" required />
        <input name="password" type="password" placeholder="Password" required />
        <button class="btn" type="submit">Log In</button>
      </form>
      <div class="row-between">
        <span class="muted">Need an account?</span>
        <button id="open-register-btn" class="btn btn-sm btn-magenta" type="button">
          Register New User
        </button>
      </div>
    </section>
    ${
      state.showRegisterModal
        ? `<div class="modal-backdrop" id="register-modal">
            <div class="modal" role="dialog" aria-modal="true" aria-labelledby="reg-title">
              <div class="row-between">
                <h2 id="reg-title">Register New User (Admin Gate)</h2>
                <button id="close-register-btn" class="btn btn-sm btn-secondary" type="button">Close</button>
              </div>
              ${state.error ? `<div class="error-banner">${escapeHtml(state.error)}</div>` : ""}
              <form id="register-form" class="form-stack">
                <input name="admin_register_password" type="password" placeholder="Admin Registration Password" required />
                <input name="email" type="email" placeholder="New user email" required />
                <input name="password" type="password" minlength="8" placeholder="Password (min 8 chars)" required />
                <div class="form-grid">
                  <input name="target_percentage" type="number" step="0.5" min="1" max="100" value="75" placeholder="Target %" />
                  <input name="timezone" type="text" value="UTC" placeholder="Timezone (e.g. Asia/Kolkata)" />
                </div>
                <button class="btn btn-magenta" type="submit">Create User Account</button>
              </form>
            </div>
          </div>`
        : ""
    }
  `;
}

function renderSubjectCalendarView() {
  const subject = state.subjects.find((s) => s.id === state.selectedSubjectId);
  if (!subject) return "";

  const year = state.calendarYear;
  const month = state.calendarMonth;
  const monthLabel = new Date(year, month, 1).toLocaleString("en-US", {
    month: "long",
    year: "numeric",
  });
  const firstDayOfWeek = (new Date(year, month, 1).getDay() + 6) % 7;
  const daysInMonth = new Date(year, month + 1, 0).getDate();

  const subjLogsByDate = {};
  for (const log of state.logs) {
    if (log.subject_id === subject.id) {
      subjLogsByDate[log.date] = log;
    }
  }
  const subjGraceByDate = {};
  for (const g of state.graceEntries) {
    if (g.subject_id === subject.id) {
      (subjGraceByDate[g.date] ||= []).push(g);
    }
  }

  let cells = "";
  for (let i = 0; i < firstDayOfWeek; i++) {
    cells += `<div class="calendar-cell empty"></div>`;
  }
  for (let d = 1; d <= daysInMonth; d++) {
    const isoDate = `${year}-${pad2(month + 1)}-${pad2(d)}`;
    const log = subjLogsByDate[isoDate];
    const graces = subjGraceByDate[isoDate] || [];
    const statusCls = log ? `status-${log.status}` : "";
    const selectedCls = state.selectedDate === isoDate ? "selected" : "";
    const hasApprovedGrace = graces.some((g) => g.status === "approved");
    const hasPendingGrace = graces.some((g) => g.status === "pending");

    cells += `
      <div class="calendar-cell ${statusCls} ${selectedCls}" data-cal-date="${isoDate}">
        <div class="row-between">
          <span class="day-num">${d}</span>
          ${log ? `<span class="badge badge-${escapeHtml(log.status)}">${escapeHtml(log.status[0])}</span>` : ""}
        </div>
        <div class="day-dots">
          ${hasApprovedGrace ? `<span class="dot dot-grace-approved" title="Approved Grace"></span>` : ""}
          ${hasPendingGrace ? `<span class="dot dot-grace-pending" title="Pending Grace"></span>` : ""}
          ${log?.note ? `<span class="dot dot-note" title="${escapeHtml(log.note)}"></span>` : ""}
        </div>
      </div>
    `;
  }

  const selDate = state.selectedDate;
  const selLog = selDate ? subjLogsByDate[selDate] : null;
  const selGraces = selDate ? subjGraceByDate[selDate] || [] : [];

  return `
    <section class="card">
      <div class="row-between">
        <div>
          <h2>${escapeHtml(subject.name)} ${subject.code ? `(${escapeHtml(subject.code)})` : ""} — Attendance Calendar</h2>
          <p class="subtitle">Click any date to inspect, log, update, or delete attendance. Cyan dot = approved grace, Magenta dot = pending grace.</p>
        </div>
        <button id="close-calendar-btn" class="btn btn-sm btn-secondary" type="button">Back to Subjects</button>
      </div>

      <div class="row-between">
        <button id="prev-month-btn" class="btn btn-sm btn-secondary" type="button">&larr; Prev</button>
        <strong>${escapeHtml(monthLabel)}</strong>
        <button id="next-month-btn" class="btn btn-sm btn-secondary" type="button">Next &rarr;</button>
      </div>

      <div class="calendar-grid">
        <div class="calendar-weekday">Mon</div>
        <div class="calendar-weekday">Tue</div>
        <div class="calendar-weekday">Wed</div>
        <div class="calendar-weekday">Thu</div>
        <div class="calendar-weekday">Fri</div>
        <div class="calendar-weekday">Sat</div>
        <div class="calendar-weekday">Sun</div>
        ${cells}
      </div>

      ${
        selDate
          ? `<div class="day-log-panel">
              <div class="row-between">
                <strong>Date: ${escapeHtml(selDate)}</strong>
                ${selLog ? `<span class="badge badge-${escapeHtml(selLog.status)}">${escapeHtml(selLog.status)}</span>` : `<span class="muted">No log yet</span>`}
              </div>
              ${
                selGraces.length
                  ? `<div class="muted">Grace: ${selGraces
                      .map((g) => `${escapeHtml(g.reason)} (${escapeHtml(g.status)})`)
                      .join(", ")}</div>`
                  : ""
              }
              <form id="calendar-day-form" class="day-log-toolbar">
                <select name="status">
                  <option value="present" ${selLog?.status === "present" ? "selected" : ""}>Present</option>
                  <option value="absent" ${selLog?.status === "absent" ? "selected" : ""}>Absent</option>
                  <option value="excused" ${selLog?.status === "excused" ? "selected" : ""}>Excused</option>
                  <option value="cancelled" ${selLog?.status === "cancelled" ? "selected" : ""}>Cancelled</option>
                </select>
                <input name="note" type="text" value="${escapeHtml(selLog?.note || "")}" placeholder="Optional note" />
                <div class="day-log-actions">
                  <button class="btn" type="submit">${selLog ? "Update Day Log" : "Save Day Log"}</button>
                  ${
                    selLog
                      ? `<button
                          class="btn btn-danger"
                          type="button"
                          data-delete-log="${escapeHtml(selLog.id)}"
                          data-log-label="${escapeHtml(subject.name)} (${escapeHtml(selLog.date)} · ${escapeHtml(selLog.status)})"
                        >Delete Log</button>`
                      : ""
                  }
                </div>
              </form>
            </div>`
          : ""
      }
    </section>
  `;
}

function renderDashboardView() {
  const overall = state.stats?.overall;
  const subjectOptions = state.subjects
    .map((s) => `<option value="${escapeHtml(s.id)}">${escapeHtml(s.name)}</option>`)
    .join("");
  const absentLogOptions = state.logs
    .filter((l) => l.status === "absent")
    .map(
      (l) =>
        `<option value="${escapeHtml(l.id)}">${escapeHtml(subjectNameById(l.subject_id))} · ${escapeHtml(l.date)}</option>`
    )
    .join("");

  const recentLogItems = state.logs.length
    ? state.logs
        .slice(0, 15)
        .map(
          (l) => `
          <div class="list-item">
            <div>
              <strong>${escapeHtml(subjectNameById(l.subject_id))}</strong>
              <span class="muted"> · ${escapeHtml(l.date)}</span>
              ${l.note ? `<div class="muted">${escapeHtml(l.note)}</div>` : ""}
            </div>
            <div class="actions">
              <span class="badge badge-${escapeHtml(l.status)}">${escapeHtml(l.status)}</span>
              <button
                class="btn btn-sm btn-danger"
                type="button"
                data-delete-log="${escapeHtml(l.id)}"
                data-log-label="${escapeHtml(subjectNameById(l.subject_id))} (${escapeHtml(l.date)} · ${escapeHtml(l.status)})"
              >Delete</button>
            </div>
          </div>
        `
        )
        .join("")
    : `<p class="muted">No attendance logs recorded yet.</p>`;

  const graceItems = state.graceEntries.length
    ? state.graceEntries
        .map((g) => {
          const isPending = g.status === "pending";
          const isApproved = g.status === "approved";
          return `
            <div class="list-item">
              <div>
                <strong>${escapeHtml(g.reason)}</strong>
                <div class="muted">
                  ${escapeHtml(subjectNameById(g.subject_id))} · ${escapeHtml(g.date)}
                  ${g.approved_date ? ` · Approved ${escapeHtml(g.approved_date.slice(0, 10))}` : ""}
                </div>
              </div>
              <div class="actions">
                <span class="badge badge-${escapeHtml(g.status)}">${escapeHtml(g.status)}</span>
                ${
                  isPending
                    ? `<button class="btn btn-sm btn-ok" type="button" data-approve-grace="${escapeHtml(g.id)}">Approve</button>
                       <button class="btn btn-sm btn-secondary" type="button" data-reject-grace="${escapeHtml(g.id)}">Reject</button>`
                    : ""
                }
                <button
                  class="btn btn-sm btn-danger"
                  type="button"
                  data-delete-grace="${escapeHtml(g.id)}"
                  data-grace-status="${escapeHtml(g.status)}"
                  data-grace-reason="${escapeHtml(g.reason)}"
                >${isApproved ? "Delete (Approved)" : "Delete"}</button>
              </div>
            </div>
          `;
        })
        .join("")
    : `<p class="muted">No grace attendance entries yet.</p>`;

  const subjectCards = (state.stats?.subjects || []).length
    ? state.stats.subjects
        .map(
          (s) => `
          <div class="list-item subject-item" data-open-subject="${escapeHtml(s.subject_id)}">
            <div>
              <strong>${escapeHtml(s.subject_name)}</strong>
              <div class="muted">
                Present ${s.present_count}/${s.counted_sessions} · Excused ${s.excused_count} · Cancelled ${s.cancelled_count}
              </div>
              <div class="muted">
                Official: <strong>${s.official_percentage}%</strong> · Projected: <strong>${s.projected_percentage}%</strong>
                (Grace: ${s.approved_grace_count} approved, ${s.pending_grace_count} pending)
              </div>
            </div>
            <div class="actions">
              <span class="muted">
                ${
                  s.is_above_target
                    ? `Can miss: <strong>${s.bunk_buffer}</strong>`
                    : `Need: <strong>${s.classes_needed ?? "∞"}</strong>`
                }
              </span>
              <button
                class="btn btn-sm btn-danger"
                type="button"
                data-delete-subject="${escapeHtml(s.subject_id)}"
                data-subject-name="${escapeHtml(s.subject_name)}"
              >Delete Subject</button>
            </div>
          </div>
        `
        )
        .join("")
    : `<p class="muted">Add a subject to start tracking attendance.</p>`;

  return `
    <section class="card">
      <div class="row-between">
        <div>
          <h1>Neon Attendance</h1>
          <p class="subtitle">Signed in as <strong>${escapeHtml(state.user?.email)}</strong> · Target ${state.user?.target_percentage}% · ${escapeHtml(state.user?.timezone)}</p>
        </div>
        <button id="logout-btn" class="btn btn-secondary btn-sm" type="button">Log Out</button>
      </div>

      ${state.error ? `<div class="error-banner">${escapeHtml(state.error)}</div>` : ""}

      <div class="grid-2">
        <div class="stat-tile">
          <div class="muted">Official Attendance (Approved Grace)</div>
          <div class="stat-value">${overall ? overall.official_percentage : 0}%</div>
          <div class="muted">Excused policy: ${escapeHtml(overall?.excused_policy || "excluded_from_total")}</div>
        </div>
        <div class="stat-tile magenta">
          <div class="muted">Projected Attendance (With Pending)</div>
          <div class="stat-value">${overall ? overall.projected_percentage : 0}%</div>
          <div class="muted">Approved: ${overall?.approved_grace_count ?? 0} · Pending: ${overall?.pending_grace_count ?? 0}</div>
        </div>
      </div>
    </section>

    ${state.selectedSubjectId ? renderSubjectCalendarView() : ""}

    <section class="card">
      <div class="row-between">
        <h2>Subjects & Quick Log</h2>
        <span class="muted">Click any subject to open its attendance calendar</span>
      </div>
      <form id="subject-form" class="form-grid">
        <input name="name" placeholder="Subject name (e.g. OS)" required />
        <input name="code" placeholder="Code (optional)" />
        <button class="btn" type="submit">Add Subject</button>
      </form>
      ${
        state.subjects.length
          ? `<form id="attendance-form" class="form-grid">
              <select name="subject_id" required>${subjectOptions}</select>
              <input name="date" type="date" value="${new Date().toISOString().slice(0, 10)}" required />
              <select name="status">
                <option value="present">Present</option>
                <option value="absent">Absent</option>
                <option value="excused">Excused</option>
                <option value="cancelled">Cancelled</option>
              </select>
              <button class="btn" type="submit">Log Session</button>
            </form>`
          : ""
      }
      <div class="list">${subjectCards}</div>
    </section>

    <section class="card">
      <h2>Recent Attendance Logs</h2>
      <div class="list">${recentLogItems}</div>
    </section>

    <section class="card">
      <h2>Grace Attendance (Duty Leave / HOD Approval)</h2>
      ${
        state.subjects.length
          ? `<form id="grace-form" class="form-grid">
              <select name="subject_id" required>${subjectOptions}</select>
              <input name="date" type="date" value="${new Date().toISOString().slice(0, 10)}" required />
              <input name="reason" placeholder="Event / Match reason" required />
              <select name="attendance_log_id">
                <option value="">Optional: link absent log</option>
                ${absentLogOptions}
              </select>
              <button class="btn btn-magenta" type="submit">Submit Grace</button>
            </form>`
          : `<p class="muted">Create a subject first to submit grace attendance.</p>`
      }
      <div class="list">${graceItems}</div>
    </section>

    ${
      state.pendingDeleteGrace
        ? `<div class="modal-backdrop" id="confirm-grace-modal">
            <div class="modal" role="dialog" aria-modal="true" aria-labelledby="grace-modal-title">
              <h2 id="grace-modal-title">Delete Approved Grace Entry?</h2>
              <p class="subtitle">
                Deleting approved grace entry <strong>${escapeHtml(state.pendingDeleteGrace.reason)}</strong>
                will immediately recalculate your official attendance percentage.
              </p>
              <div class="actions" style="justify-content:flex-end;">
                <button id="cancel-delete-grace-btn" class="btn btn-secondary" type="button">Cancel</button>
                <button id="confirm-delete-grace-btn" class="btn btn-danger" type="button">Confirm Delete</button>
              </div>
            </div>
          </div>`
        : ""
    }

    ${
      state.pendingDeleteSubject
        ? `<div class="modal-backdrop" id="confirm-subject-modal">
            <div class="modal" role="dialog" aria-modal="true" aria-labelledby="subj-modal-title">
              <h2 id="subj-modal-title">Delete Subject?</h2>
              <p class="subtitle">
                Deleting <strong>${escapeHtml(state.pendingDeleteSubject.name)}</strong> will permanently
                remove the subject along with all its attendance logs and grace entries.
              </p>
              <div class="actions" style="justify-content:flex-end;">
                <button id="cancel-delete-subject-btn" class="btn btn-secondary" type="button">Cancel</button>
                <button id="confirm-delete-subject-btn" class="btn btn-danger" type="button">Delete Subject</button>
              </div>
            </div>
          </div>`
        : ""
    }

    ${
      state.pendingDeleteLog
        ? `<div class="modal-backdrop" id="confirm-log-modal">
            <div class="modal" role="dialog" aria-modal="true" aria-labelledby="log-modal-title">
              <h2 id="log-modal-title">Delete Attendance Log?</h2>
              <p class="subtitle">
                Are you sure you want to delete <strong>${escapeHtml(state.pendingDeleteLog.label)}</strong>?
                Your attendance stats and calendar will update immediately.
              </p>
              <div class="actions" style="justify-content:flex-end;">
                <button id="cancel-delete-log-btn" class="btn btn-secondary" type="button">Cancel</button>
                <button id="confirm-delete-log-btn" class="btn btn-danger" type="button">Delete Log</button>
              </div>
            </div>
          </div>`
        : ""
    }
  `;
}

document.addEventListener("submit", async (e) => {
  const form = e.target;
  if (!(form instanceof HTMLFormElement)) return;
  e.preventDefault();
  const fd = new FormData(form);

  if (form.id === "login-form") {
    try {
      const res = await loginUser({ email: fd.get("email"), password: fd.get("password") });
      state.token = res.access_token;
      localStorage.setItem(TOKEN_KEY, state.token);
      await loadDashboard();
    } catch (err) {
      setError(err.message);
    }
    return;
  }

  if (form.id === "register-form") {
    try {
      const res = await registerUser({
        admin_register_password: fd.get("admin_register_password"),
        email: fd.get("email"),
        password: fd.get("password"),
        target_percentage: Number(fd.get("target_percentage") || 75),
        timezone: fd.get("timezone") || "UTC",
      });
      state.token = res.access_token;
      state.showRegisterModal = false;
      localStorage.setItem(TOKEN_KEY, state.token);
      await loadDashboard();
    } catch (err) {
      setError(err.message);
    }
    return;
  }

  if (form.id === "subject-form") {
    try {
      await createSubject(state.token, {
        name: fd.get("name"),
        code: fd.get("code") || null,
      });
      await loadDashboard();
    } catch (err) {
      setError(err.message);
    }
    return;
  }

  if (form.id === "attendance-form") {
    try {
      await createAttendanceLog(state.token, {
        subject_id: fd.get("subject_id"),
        date: fd.get("date"),
        status: fd.get("status"),
      });
      await loadDashboard();
    } catch (err) {
      setError(err.message);
    }
    return;
  }

  if (form.id === "grace-form") {
    const logId = fd.get("attendance_log_id");
    try {
      await createGraceEntry(state.token, {
        subject_id: fd.get("subject_id"),
        date: fd.get("date"),
        reason: fd.get("reason"),
        attendance_log_id: logId ? logId : null,
      });
      await loadDashboard();
    } catch (err) {
      setError(err.message);
    }
    return;
  }

  if (form.id === "calendar-day-form") {
    const existingLog = state.logs.find(
      (l) => l.subject_id === state.selectedSubjectId && l.date === state.selectedDate
    );
    try {
      if (existingLog) {
        await updateAttendanceLog(state.token, existingLog.id, {
          status: fd.get("status"),
          note: fd.get("note") || null,
        });
      } else {
        await createAttendanceLog(state.token, {
          subject_id: state.selectedSubjectId,
          date: state.selectedDate,
          status: fd.get("status"),
          note: fd.get("note") || null,
        });
      }
      await loadDashboard();
    } catch (err) {
      setError(err.message);
    }
  }
});

document.addEventListener("click", async (e) => {
  const target = e.target;
  if (!(target instanceof Element)) return;

  if (target.id === "confirm-log-modal" || target.closest("#cancel-delete-log-btn")) {
    e.preventDefault();
    state.pendingDeleteLog = null;
    render();
    return;
  }

  if (target.closest("#confirm-delete-log-btn")) {
    e.preventDefault();
    const pending = state.pendingDeleteLog;
    if (!pending) return;
    try {
      await deleteAttendanceLog(state.token, pending.id);
      state.pendingDeleteLog = null;
      await loadDashboard();
    } catch (err) {
      state.pendingDeleteLog = null;
      setError(err.message);
    }
    return;
  }

  if (target.id === "confirm-subject-modal" || target.closest("#cancel-delete-subject-btn")) {
    e.preventDefault();
    state.pendingDeleteSubject = null;
    render();
    return;
  }

  if (target.closest("#confirm-delete-subject-btn")) {
    e.preventDefault();
    const pending = state.pendingDeleteSubject;
    if (!pending) return;
    try {
      await deleteSubject(state.token, pending.id);
      state.pendingDeleteSubject = null;
      if (state.selectedSubjectId === pending.id) {
        state.selectedSubjectId = null;
        state.selectedDate = null;
      }
      await loadDashboard();
    } catch (err) {
      state.pendingDeleteSubject = null;
      setError(err.message);
    }
    return;
  }

  if (target.id === "confirm-grace-modal" || target.closest("#cancel-delete-grace-btn")) {
    e.preventDefault();
    state.pendingDeleteGrace = null;
    render();
    return;
  }

  if (target.closest("#confirm-delete-grace-btn")) {
    e.preventDefault();
    const pending = state.pendingDeleteGrace;
    if (!pending) return;
    try {
      await deleteGraceEntry(state.token, pending.id, true);
      state.pendingDeleteGrace = null;
      await loadDashboard();
    } catch (err) {
      state.pendingDeleteGrace = null;
      setError(err.message);
    }
    return;
  }

  if (target.closest("#open-register-btn")) {
    state.error = "";
    state.showRegisterModal = true;
    render();
    return;
  }

  if (target.id === "register-modal" || target.closest("#close-register-btn")) {
    state.error = "";
    state.showRegisterModal = false;
    render();
    return;
  }

  if (target.closest("#logout-btn")) {
    logout();
    return;
  }

  const delLogBtn = target.closest("[data-delete-log]");
  if (delLogBtn) {
    e.preventDefault();
    state.pendingDeleteLog = {
      id: delLogBtn.dataset.deleteLog,
      label: delLogBtn.dataset.logLabel,
    };
    render();
    return;
  }

  const delSubjBtn = target.closest("[data-delete-subject]");
  if (delSubjBtn) {
    e.preventDefault();
    e.stopPropagation();
    state.pendingDeleteSubject = {
      id: delSubjBtn.dataset.deleteSubject,
      name: delSubjBtn.dataset.subjectName,
    };
    render();
    return;
  }

  const openSubjCard = target.closest("[data-open-subject]");
  if (openSubjCard) {
    state.selectedSubjectId = openSubjCard.dataset.openSubject;
    state.selectedDate = null;
    render();
    return;
  }

  if (target.closest("#close-calendar-btn")) {
    state.selectedSubjectId = null;
    state.selectedDate = null;
    render();
    return;
  }

  if (target.closest("#prev-month-btn")) {
    if (state.calendarMonth === 0) {
      state.calendarMonth = 11;
      state.calendarYear -= 1;
    } else {
      state.calendarMonth -= 1;
    }
    render();
    return;
  }

  if (target.closest("#next-month-btn")) {
    if (state.calendarMonth === 11) {
      state.calendarMonth = 0;
      state.calendarYear += 1;
    } else {
      state.calendarMonth += 1;
    }
    render();
    return;
  }

  const calCell = target.closest("[data-cal-date]");
  if (calCell) {
    state.selectedDate = calCell.dataset.calDate;
    render();
    return;
  }

  const approveGraceBtn = target.closest("[data-approve-grace]");
  if (approveGraceBtn) {
    try {
      await updateGraceEntry(state.token, approveGraceBtn.dataset.approveGrace, {
        status: "approved",
      });
      await loadDashboard();
    } catch (err) {
      setError(err.message);
    }
    return;
  }

  const rejectGraceBtn = target.closest("[data-reject-grace]");
  if (rejectGraceBtn) {
    try {
      await updateGraceEntry(state.token, rejectGraceBtn.dataset.rejectGrace, {
        status: "rejected",
      });
      await loadDashboard();
    } catch (err) {
      setError(err.message);
    }
    return;
  }

  const delGraceBtn = target.closest("[data-delete-grace]");
  if (delGraceBtn) {
    const id = delGraceBtn.dataset.deleteGrace;
    const status = delGraceBtn.dataset.graceStatus;
    const reason = delGraceBtn.dataset.graceReason;

    if (status === "approved") {
      state.pendingDeleteGrace = { id, reason };
      render();
      return;
    }

    try {
      await deleteGraceEntry(state.token, id, false);
      await loadDashboard();
    } catch (err) {
      setError(err.message);
    }
  }
});

function render() {
  app.innerHTML = `<main class="container">${
    state.token ? renderDashboardView() : renderAuthView()
  }</main>`;
}

async function init() {
  render();
  if (state.token) {
    await loadDashboard();
  }
}

init();
