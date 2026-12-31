/* GestureFlow — shared frontend helpers: auth, API calls, layout, toasts, modals, validation */

const Auth = {
  token: () => localStorage.getItem("gf_token"),
  user: () => { try { return JSON.parse(localStorage.getItem("gf_user")); } catch { return null; } },
  save(token, user) { if (token) localStorage.setItem("gf_token", token); localStorage.setItem("gf_user", JSON.stringify(user)); },
  clear() { localStorage.removeItem("gf_token"); localStorage.removeItem("gf_user"); },
};

function esc(v) {
  return String(v ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function initials(name) { return (name || "?").split(" ").filter(Boolean).slice(0, 2).map(w => w[0].toUpperCase()).join(""); }
function fmtDate(s) { if (!s) return "—"; const d = new Date(s.replace(" ", "T")); return d.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" }); }
function debounce(fn, ms = 300) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }

/* ---------- API ---------- */
async function api(path, { method = "GET", body } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (Auth.token()) headers.Authorization = "Bearer " + Auth.token();
  let res;
  try {
    res = await fetch(path, { method, headers, body: body ? JSON.stringify(body) : undefined });
  } catch {
    throw new Error("Cannot reach the server. Is the backend running?");
  }
  let data = null;
  try { data = await res.json(); } catch { /* empty body */ }
  if (res.status === 401 && Auth.token()) {
    Auth.clear();
    location.href = "login.html?expired=1";
    throw new Error("Session expired");
  }
  if (!res.ok) throw new Error((data && data.detail) || "Something went wrong. Please try again.");
  return data;
}
function qs(params) {
  const p = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => { if (v !== "" && v != null) p.append(k, v); });
  const s = p.toString();
  return s ? "?" + s : "";
}

/* ---------- toasts ---------- */
function toast(msg, type = "success") {
  let box = document.getElementById("toasts");
  if (!box) { box = document.createElement("div"); box.id = "toasts"; document.body.appendChild(box); }
  const el = document.createElement("div");
  el.className = "toast " + type;
  el.innerHTML = `<span>${type === "success" ? "✅" : type === "error" ? "⚠️" : "ℹ️"}</span><span>${esc(msg)}</span>`;
  box.appendChild(el);
  setTimeout(() => el.remove(), type === "error" ? 5000 : 3500);
}

/* ---------- modals ---------- */
function openModal(html) {
  const ov = document.createElement("div");
  ov.className = "overlay";
  ov.innerHTML = `<div class="modal">${html}</div>`;
  ov.addEventListener("mousedown", e => { if (e.target === ov) ov.remove(); });
  document.addEventListener("keydown", function k(e) { if (e.key === "Escape") { ov.remove(); document.removeEventListener("keydown", k); } });
  document.body.appendChild(ov);
  ov.querySelectorAll("[data-close]").forEach(b => b.onclick = () => ov.remove());
  return ov;
}
function confirmBox(title, message, okText = "Delete") {
  return new Promise(resolve => {
    const ov = openModal(`<div class="confirm-ic">🗑</div><h2>${esc(title)}</h2><p class="muted">${esc(message)}</p>
      <div class="foot"><button class="btn ghost" data-no>Cancel</button><button class="btn danger" data-yes>${esc(okText)}</button></div>`);
    ov.querySelector("[data-no]").onclick = () => { ov.remove(); resolve(false); };
    ov.querySelector("[data-yes]").onclick = () => { ov.remove(); resolve(true); };
  });
}
async function withLoading(btn, text, fn) {
  const old = btn.innerHTML;
  btn.disabled = true;
  btn.innerHTML = `<span class="spin"></span> ${esc(text)}`;
  try { return await fn(); } finally { btn.disabled = false; btn.innerHTML = old; }
}

/* ---------- validation ----------
   rules: { fieldName: { required, min, max, minLen, maxLen, email, label } } */
function validateForm(form, rules) {
  let ok = true;
  const values = {};
  for (const [name, r] of Object.entries(rules)) {
    const input = form.elements[name];
    const wrap = input.closest(".field");
    const errEl = wrap.querySelector(".err");
    const raw = input.type === "checkbox" ? input.checked : input.value.trim();
    let msg = "";
    const label = r.label || name;
    if (r.required && (raw === "" || raw == null)) msg = `${label} is required.`;
    else if (raw !== "" && r.minLen && raw.length < r.minLen) msg = `${label} must be at least ${r.minLen} characters.`;
    else if (raw !== "" && r.maxLen && raw.length > r.maxLen) msg = `${label} must be at most ${r.maxLen} characters.`;
    else if (raw !== "" && r.email && !/^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$/.test(raw)) msg = "Please enter a valid email address.";
    else if (raw !== "" && r.number) {
      const n = Number(raw);
      if (!Number.isInteger(n)) msg = `${label} must be a whole number.`;
      else if (r.min != null && n < r.min) msg = `${label} must be at least ${r.min}.`;
      else if (r.max != null && n > r.max) msg = `${label} must be at most ${r.max}.`;
    }
    else if (raw !== "" && r.password && !(raw.length >= 8 && /\d/.test(raw) && /[a-zA-Z]/.test(raw))) msg = "Password must be at least 8 characters and contain letters and numbers.";
    if (!msg && r.custom) msg = r.custom(raw, form) || "";
    wrap.classList.toggle("invalid", !!msg);
    errEl.textContent = msg;
    if (msg) ok = false;
    values[name] = r.number && raw !== "" ? Number(raw) : raw;
  }
  if (!ok) toast("Please fix the highlighted fields.", "error");
  return ok ? values : null;
}
function field(name, label, inputHtml) {
  return `<div class="field"><label for="f-${name}">${label}</label>${inputHtml}<div class="err"></div></div>`;
}
function options(list, selected, placeholder) {
  return (placeholder ? `<option value="">${esc(placeholder)}</option>` : "") +
    list.map(v => `<option value="${esc(v)}" ${String(v) === String(selected) ? "selected" : ""}>${esc(v)}</option>`).join("");
}

/* ---------- layout + page guard ---------- */
const NAV = [
  ["dashboard", "dashboard.html", "▦", "Dashboard"],
  ["presentations", "presentations.html", "🗂", "Presentations"],
  ["gestures", "gestures.html", "✋", "Gesture Mappings"],
  ["sessions", "sessions.html", "🕘", "Sessions & History"],
  ["profile", "profile.html", "👤", "My Profile"],
  ["admin", "admin.html", "🛡", "Manage Users", "admin"],
];

/** Call at the top of every private page. Redirects to login if not logged in. */
async function initPage(key, { title, subtitle = "", actions = "", adminOnly = false } = {}) {
  if (!Auth.token()) { location.replace("login.html"); return new Promise(() => {}); }
  document.body.insertAdjacentHTML("afterbegin", `<div class="page-loading" id="pl"><div><span class="spin"></span>Loading…</div></div>`);
  let me;
  try {
    me = await api("/api/auth/me");
    Auth.save(null, me);
  } catch (e) {
    if (e.message !== "Session expired") {
      document.getElementById("pl").innerHTML = `<div class="empty"><div class="big">⚠️</div>${esc(e.message)}<br><br><button class="btn" onclick="location.reload()">Try again</button></div>`;
    }
    return new Promise(() => {});
  }
  if (adminOnly && me.role !== "admin") {
    sessionStorage.setItem("gf_flash", "Only admins can open that page.");
    location.replace("dashboard.html");
    return new Promise(() => {});
  }
  const nav = NAV.filter(n => !n[4] || n[4] === me.role)
    .map(([k, href, ic, label]) => `<a href="${href}" class="${k === key ? "on" : ""}"><span class="ic">${ic}</span>${label}</a>`).join("");
  const content = document.getElementById("content");
  const shell = document.createElement("div");
  shell.className = "shell";
  shell.innerHTML = `
    <aside class="side">
      <div class="logo"><div class="mark">✋</div>GestureFlow</div>
      <nav class="nav">${nav}<a href="#" id="logout"><span class="ic">⎋</span>Log out</a></nav>
      <div class="me"><div class="av">${initials(me.full_name)}</div>
        <div style="min-width:0"><div style="font-weight:600;font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(me.full_name)}</div>
        <div class="muted" style="font-size:12px">${me.role === "admin" ? "Admin" : "Presenter"}</div></div></div>
    </aside>
    <main class="main">
      <div class="top"><div><h1>${title}</h1><p class="muted">${subtitle}</p></div><div style="display:flex;gap:10px">${actions}</div></div>
      <div id="page"></div>
    </main>`;
  document.body.appendChild(shell);
  shell.querySelector("#page").appendChild(content);
  content.classList.remove("hidden");
  shell.querySelector("#logout").onclick = async e => {
    e.preventDefault();
    if (await confirmBox("Log out?", "You will need to log in again to use GestureFlow.", "Log out")) {
      Auth.clear();
      sessionStorage.setItem("gf_flash", "You have been logged out.");
      location.href = "login.html";
    }
  };
  document.getElementById("pl").remove();
  const flash = sessionStorage.getItem("gf_flash");
  if (flash) { sessionStorage.removeItem("gf_flash"); toast(flash, "info"); }
  return me;
}

function statusTag(s) {
  const map = { Ready: "t-ok", Completed: "t-ok", Draft: "t-warn", Planned: "t-acc", Archived: "t-gray", Cancelled: "t-bad", admin: "t-pri", user: "t-gray" };
  return `<span class="tag ${map[s] || "t-gray"}">${esc(s)}</span>`;
}
function loadingRow(cols) { return `<tr class="loading-row"><td colspan="${cols}"><span class="spin" style="border-color:var(--line);border-top-color:var(--pri)"></span>&nbsp; Loading…</td></tr>`; }
function emptyRow(cols, text) { return `<tr><td colspan="${cols}"><div class="empty"><div class="big">🔍</div>${esc(text)}</div></td></tr>`; }
