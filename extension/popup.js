const $ = (id) => document.getElementById(id);
const bg = (msg) => chrome.runtime.sendMessage(msg);
let currentJob = null;
let tabId = null;

function show(id, on = true) { $(id).hidden = !on; }

function setToday(today, goal) {
  $("todayCount").textContent = today;
  $("goal").textContent = goal;
  $("progress").style.width = `${Math.min(100, Math.round((100 * today) / Math.max(goal, 1)))}%`;
}

async function settings() {
  return chrome.storage.local.get(["appUrl", "token", "autoRecord"]);
}

// ---------- connect ----------

function decodeCode(code) {
  const raw = atob(code.trim().replace(/-/g, "+").replace(/_/g, "/"));
  const [url, token] = raw.split("|");
  if (!/^https?:\/\//.test(url) || !/^jh_/.test(token || "")) throw new Error("bad code");
  return { url: url.replace(/\/+$/, ""), token };
}

$("connectBtn").addEventListener("click", async () => {
  show("connectError", false);
  let parsed;
  try {
    parsed = decodeCode($("code").value);
  } catch (_) {
    $("connectError").textContent = "That doesn't look like a connection code. Copy it again from your Profile page.";
    return show("connectError");
  }
  // Ask for access to the app's address if it isn't one the extension already knows.
  const origin = new URL(parsed.url).origin + "/*";
  if (origin.startsWith("https://") && !/onrender\.com/.test(origin)) {
    try { await chrome.permissions.request({ origins: [origin] }); } catch (_) { /* CORS still allows the API */ }
  }
  await chrome.storage.local.set({ appUrl: parsed.url, token: parsed.token, autoRecord: true });
  const me = await bg({ type: "api", path: `/api/me?local_date=${new Date().toLocaleDateString("en-CA")}` });
  if (!me || !me.ok) {
    await chrome.storage.local.remove("token");
    $("connectError").textContent = (me && me.error) || "Couldn't connect.";
    return show("connectError");
  }
  bg({ type: "refresh-badge" });
  init();
});

$("disconnect").addEventListener("click", async () => {
  await chrome.storage.local.remove("token");
  await chrome.action.setBadgeText({ text: "" });
  init();
});

$("auto").addEventListener("change", (e) => chrome.storage.local.set({ autoRecord: e.target.checked }));

// ---------- current page ----------

async function readPage(tab) {
  try {
    await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ["extract.js"] });
    const [{ result }] = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: () => (typeof globalThis.JobHuntExtract === "function" ? globalThis.JobHuntExtract() : null),
    });
    return result;
  } catch (_) {
    return null; // chrome:// pages, the Web Store, PDFs...
  }
}

async function loadResumes(capturedName) {
  const sel = $("resume");
  sel.innerHTML = "";
  const add = (value, text, selected) => {
    const o = document.createElement("option");
    o.value = value;
    o.textContent = text;
    o.selected = !!selected;
    sel.append(o);
  };
  if (capturedName) add("captured", `Attached on this page: ${capturedName}`, true);
  const res = await bg({ type: "api", path: "/api/resumes" });
  const list = res && res.ok ? res.data : [];
  for (const r of list) add(`stored:${r.id}`, r.filename + (r.is_default ? " (default)" : ""), !capturedName && r.is_default);
  add("none", "None", !capturedName && !list.some((r) => r.is_default));
}

async function init() {
  const s = await settings();
  if (!s.token) {
    show("main", false);
    show("dashboard", false);
    return show("connect");
  }
  show("connect", false);
  show("main");
  $("auto").checked = s.autoRecord !== false;

  const me = await bg({ type: "api", path: `/api/me?local_date=${new Date().toLocaleDateString("en-CA")}` });
  if (!me || !me.ok) {
    $("noJob").textContent = (me && me.error) || "Can't reach Job Hunt.";
    show("noJob");
    show("jobForm", false);
    return;
  }
  setToday(me.data.today, me.data.daily_goal);
  $("dashboard").href = me.data.dashboard_url;
  show("dashboard");

  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  tabId = tab ? tab.id : null;
  const page = tab ? await readPage(tab) : null;
  const state = tabId != null ? await bg({ type: "popup-state", tabId }) : {};
  // On an application form the job page you came from has the real details.
  let job = page && page.isJob ? page : null;
  if (state && state.seen && (!job || job.confidence === "generic")) job = state.seen;
  if (!job && page && page.title) job = page; // any page can still be recorded by hand
  currentJob = job;

  if (!job) {
    show("noJob");
    show("jobForm", false);
    return;
  }
  show("noJob", false);
  show("jobForm");
  $("title").value = job.title || "";
  $("company").value = job.company || "";
  $("location").value = job.location || "";
  const bits = [job.source, job.salary].filter(Boolean);
  $("details").textContent = bits.join(" · ");
  await loadResumes(state && state.capturedResume);

  const st = await bg({ type: "api", path: `/api/status?url=${encodeURIComponent(job.url)}` });
  if (st && st.ok && st.data.tracked) {
    $("tracked").textContent = `Already in your tracker · ${st.data.status}`;
    show("tracked");
  }
}

async function record(status) {
  if (!currentJob) return;
  const job = { ...currentJob, title: $("title").value.trim(), company: $("company").value.trim(), location: $("location").value.trim() };
  if (!job.title) return $("title").focus();
  const choice = $("resume").value;
  const msg = { type: "record", tabId, job, status, resumeMode: "none" };
  if (choice === "captured") msg.resumeMode = "captured";
  else if (choice.startsWith("stored:")) { msg.resumeMode = "stored"; msg.resumeId = Number(choice.slice(7)); }
  $("applyBtn").disabled = $("saveBtn").disabled = true;
  const res = await bg(msg);
  $("applyBtn").disabled = $("saveBtn").disabled = false;
  const out = $("result");
  out.className = "result" + (res && res.ok ? "" : " bad");
  out.textContent = "";
  if (res && res.ok) {
    const r = res.result;
    out.append(`${status === "Applied" ? "✓ Recorded" : "✓ Saved"}: ${r.title}${r.resume ? " · " + r.resume.filename : ""} `);
    const a = document.createElement("a");
    a.href = r.app_url;
    a.target = "_blank";
    a.textContent = "View";
    out.append(a);
    setToday(r.today, r.daily_goal);
    $("tracked").textContent = `In your tracker · ${r.status}`;
    show("tracked");
  } else {
    out.textContent = (res && res.error) || "Couldn't record this job.";
  }
  show("result");
}

$("jobForm").addEventListener("submit", (e) => { e.preventDefault(); record("Applied"); });
$("saveBtn").addEventListener("click", () => record("Saved"));

init();
