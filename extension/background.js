// Service worker: keeps per-tab memory (job seen, resume attached, last submit click) and talks to the app.

const SUBMIT_WINDOW_MS = 5 * 60 * 1000; // a confirmation must follow a submit within 5 minutes
const JOB_MEMORY_MS = 3 * 60 * 60 * 1000; // remember the job you looked at for 3 hours
const DEFAULT_APP_URL = "http://127.0.0.1:8000";

// ---------- settings ----------

async function defaultAppUrl() {
  try {
    const r = await fetch(chrome.runtime.getURL("server.json"));
    if (r.ok) return (await r.json()).app_url || DEFAULT_APP_URL;
  } catch (_) { /* no server.json when loaded from source */ }
  return DEFAULT_APP_URL;
}

async function getSettings() {
  const s = await chrome.storage.local.get(["appUrl", "token", "autoRecord"]);
  return {
    appUrl: (s.appUrl || (await defaultAppUrl())).replace(/\/+$/, ""),
    token: s.token || "",
    autoRecord: s.autoRecord !== false,
  };
}

// ---------- per-tab memory (cleared when the tab closes or the browser restarts) ----------

const tabKey = (tabId) => `tab:${tabId}`;
async function getTab(tabId) {
  const k = tabKey(tabId);
  return (await chrome.storage.session.get(k))[k] || {};
}
async function setTab(tabId, patch) {
  const k = tabKey(tabId);
  const cur = (await chrome.storage.session.get(k))[k] || {};
  await chrome.storage.session.set({ [k]: { ...cur, ...patch } });
}
chrome.tabs.onRemoved.addListener((tabId) => chrome.storage.session.remove(tabKey(tabId)));

// ---------- API ----------

function localDate() {
  return new Date().toLocaleDateString("en-CA"); // YYYY-MM-DD in the user's time zone
}

async function api(path, options = {}) {
  const { appUrl, token } = await getSettings();
  if (!token) throw new Error("Not connected. Click the Job Hunt icon and paste your connection code.");
  let r;
  try {
    r = await fetch(appUrl + path, {
      ...options,
      headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json", ...(options.headers || {}) },
    });
  } catch (_) {
    throw new Error(`Can't reach Job Hunt at ${appUrl}. Is it running?`);
  }
  let data = null;
  try { data = await r.json(); } catch (_) { /* empty body */ }
  if (!r.ok) {
    const detail = data && (typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail));
    throw new Error(detail || `Job Hunt returned an error (HTTP ${r.status}).`);
  }
  return data;
}

async function updateBadge(today) {
  if (typeof today !== "number") {
    try { today = (await api(`/api/me?local_date=${localDate()}`)).today; } catch (_) { return; }
  }
  await chrome.action.setBadgeBackgroundColor({ color: "#1d4ed8" });
  await chrome.action.setBadgeText({ text: today ? String(today) : "" });
}

async function recordApplication({ job, status = "Applied", resumeMode = "captured", resumeId = null, tabId }) {
  const tab = tabId != null ? await getTab(tabId) : {};
  const body = {
    url: job.url,
    title: job.title || "",
    company: job.company || "",
    location: job.location || "",
    salary: job.salary || "",
    description: job.description || "",
    source: job.source || "",
    status,
    local_date: localDate(),
  };
  const fresh = tab.resume && Date.now() - tab.resume.at < JOB_MEMORY_MS;
  if (resumeMode === "captured" && fresh) {
    body.resume = { filename: tab.resume.filename, data_b64: tab.resume.data_b64 };
  } else if (resumeMode === "stored" && resumeId) {
    body.resume_id = resumeId;
  }
  const result = await api("/api/applications", { method: "POST", body: JSON.stringify(body) });
  if (tabId != null) await setTab(tabId, { submitAt: 0, resume: null, lastRecorded: job.url });
  if (status === "Applied") updateBadge(result.today);
  return result;
}

// Prefer a job read from a real posting over a guess from an application form page.
function betterJob(current, incoming) {
  if (!incoming || !incoming.isJob) return current;
  if (!current || !current.job) return { job: incoming, at: Date.now() };
  const stale = Date.now() - current.at > JOB_MEMORY_MS;
  if (stale || incoming.confidence !== "generic" || current.job.confidence === "generic") {
    return { job: incoming, at: Date.now() };
  }
  return current;
}

// ---------- messages from content scripts and the popup ----------

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  const tabId = msg.tabId != null ? msg.tabId : sender.tab && sender.tab.id;
  (async () => {
    switch (msg.type) {
      case "job": {
        const tab = await getTab(tabId);
        const next = betterJob(tab.seen, msg.job);
        if (next !== tab.seen) await setTab(tabId, { seen: next });
        return { ok: true };
      }
      case "resume": {
        await setTab(tabId, { resume: { filename: msg.filename, data_b64: msg.data_b64, at: Date.now() } });
        return { ok: true };
      }
      case "submit": {
        await setTab(tabId, { submitAt: Date.now() });
        return { ok: true };
      }
      case "recent-submit": {
        const tab = await getTab(tabId);
        return { recent: !!tab.submitAt && Date.now() - tab.submitAt < SUBMIT_WINDOW_MS };
      }
      case "applied": {
        const { autoRecord, token } = await getSettings();
        if (!autoRecord || !token) return { ok: false };
        const tab = await getTab(tabId);
        if (!tab.submitAt || Date.now() - tab.submitAt > SUBMIT_WINDOW_MS) return { ok: false };
        // The job page you came from is usually better than the application form or thank-you page.
        let job = msg.job;
        const seen = tab.seen && Date.now() - tab.seen.at < JOB_MEMORY_MS ? tab.seen.job : null;
        if (seen && (!job || job.confidence === "generic" || job.url === seen.url)) job = seen;
        if (!job) return { ok: false, error: "Couldn't tell which job this was. Click the Job Hunt icon to record it." };
        try {
          return { ok: true, result: await recordApplication({ job, tabId }) };
        } catch (e) {
          return { ok: false, error: e.message };
        }
      }
      // ----- popup -----
      case "popup-state": {
        const tab = await getTab(tabId);
        const seen = tab.seen && Date.now() - tab.seen.at < JOB_MEMORY_MS ? tab.seen.job : null;
        const resume = tab.resume && Date.now() - tab.resume.at < JOB_MEMORY_MS ? tab.resume.filename : null;
        return { seen, capturedResume: resume };
      }
      case "record": {
        try {
          return { ok: true, result: await recordApplication(msg) };
        } catch (e) {
          return { ok: false, error: e.message };
        }
      }
      case "api": {
        try {
          return { ok: true, data: await api(msg.path) };
        } catch (e) {
          return { ok: false, error: e.message };
        }
      }
      case "refresh-badge": {
        await updateBadge();
        return { ok: true };
      }
      default:
        return { ok: false };
    }
  })().then(sendResponse, (e) => sendResponse({ ok: false, error: String(e && e.message || e) }));
  return true; // respond asynchronously
});

chrome.runtime.onStartup.addListener(() => updateBadge());
chrome.runtime.onInstalled.addListener(() => updateBadge());
