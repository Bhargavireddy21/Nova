// Runs on job sites. Remembers the job you're looking at and the resume you attach, and records the
// application when the site confirms it was submitted.
(() => {
  if (window.__jobHuntLoaded) return;
  window.__jobHuntLoaded = true;

  // Text sites show after a successful submission.
  const CONFIRMED = [
    /your application (was|has been) (sent|submitted|received)/i,
    /application (was |has been )?(successfully )?(submitted|sent|received)/i,
    /thank(s| you) for (applying|your application|submitting)/i,
    /we('ve| have) received your application/i,
    /you('ve| have) successfully applied/i,
    /successfully (applied|submitted)/i,
  ];
  // Buttons that submit an application.
  const SUBMIT = /\b(submit|send)\b.{0,20}\b(application|applying)\b|^\s*submit\s*$|submit application|review and submit/i;
  const RESUME_TYPES = /\.(pdf|docx)$/i;
  const MAX_BYTES = 5 * 1024 * 1024;

  const send = (msg) => {
    try {
      return chrome.runtime.sendMessage(msg).catch(() => null);
    } catch (_) {
      return Promise.resolve(null); // extension was reloaded; this old page can't talk to it
    }
  };
  const pageText = () => ((document.body && document.body.innerText) || "").slice(0, 30000);
  const confirmedNow = () => CONFIRMED.some((re) => re.test(pageText()));

  let lastUrl = "";
  let lastJobKey = "";
  let alreadyShown = false; // confirmation text that was on the page before anything was submitted
  let done = false;
  let lastAsk = 0;

  function rememberJob() {
    if (typeof globalThis.JobHuntExtract !== "function") return;
    const job = globalThis.JobHuntExtract();
    if (!job || !job.isJob) return;
    const key = `${job.url}|${job.title}|${job.company}`;
    if (key === lastJobKey) return;
    lastJobKey = key;
    send({ type: "job", job });
  }

  async function onNewPage() {
    done = false;
    alreadyShown = confirmedNow();
    setTimeout(rememberJob, 1200); // let single-page apps render the job first
    if (alreadyShown) {
      // A "thanks for applying" page right after a submit (e.g. Lever, Greenhouse) counts;
      // the same text on a job you applied to long ago doesn't.
      const recent = await send({ type: "recent-submit" });
      if (recent && recent.recent) record();
    }
  }

  async function record() {
    if (done) return;
    done = true;
    const job = typeof globalThis.JobHuntExtract === "function" ? globalThis.JobHuntExtract() : null;
    const res = await send({ type: "applied", job: job && job.isJob ? job : null });
    if (res && res.ok) toast(res.result);
    else if (res && res.error) toast(null, res.error);
  }

  function tick() {
    if (location.href !== lastUrl) {
      lastUrl = location.href;
      onNewPage();
      return;
    }
    if (!done && !alreadyShown && Date.now() - lastAsk > 3000 && confirmedNow()) {
      lastAsk = Date.now();
      send({ type: "recent-submit" }).then((r) => {
        if (r && r.recent) record();
      });
    }
    if (!lastJobKey) rememberJob();
  }

  // Note submits: clicks on submit buttons and form submissions.
  document.addEventListener("click", (e) => {
    const el = e.target && e.target.closest && e.target.closest('button, input[type="submit"], a[role="button"], [role="button"]');
    if (!el) return;
    const label = (el.innerText || el.value || el.getAttribute("aria-label") || "").trim();
    if (SUBMIT.test(label)) send({ type: "submit" });
  }, true);
  document.addEventListener("submit", () => send({ type: "submit" }), true);

  // Keep a copy of the resume you attach, so the application records exactly what you sent.
  function captureFile(file) {
    if (!file || !RESUME_TYPES.test(file.name) || file.size > MAX_BYTES) return;
    if (/cover/i.test(file.name)) return; // skip cover letters
    const reader = new FileReader();
    reader.onload = () => {
      const data = String(reader.result || "").split(",")[1] || "";
      if (data) send({ type: "resume", filename: file.name, data_b64: data });
    };
    reader.readAsDataURL(file);
  }
  document.addEventListener("change", (e) => {
    const input = e.target;
    if (input && input.type === "file" && input.files && input.files[0]) captureFile(input.files[0]);
  }, true);
  document.addEventListener("drop", (e) => {
    const f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
    if (f) captureFile(f);
  }, true);

  // Small confirmation in the corner of the page.
  function toast(result, error) {
    if (window.innerWidth < 300 || window.innerHeight < 150) return; // tiny hidden frames
    const host = document.createElement("div");
    const root = host.attachShadow({ mode: "closed" });
    const box = document.createElement("div");
    box.setAttribute("role", "status");
    box.style.cssText = "position:fixed;right:20px;bottom:20px;z-index:2147483647;max-width:340px;" +
      "font:14px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#0f172a;background:#fff;" +
      "border:1px solid #e2e8f0;border-left:4px solid " + (error ? "#b91c1c" : "#1d4ed8") + ";border-radius:10px;" +
      "box-shadow:0 10px 30px rgba(15,23,42,.18);padding:12px 14px;cursor:pointer";
    const title = document.createElement("div");
    title.style.cssText = "font-weight:600;margin-bottom:2px";
    const body = document.createElement("div");
    body.style.cssText = "color:#475569;font-size:13px";
    if (error) {
      title.textContent = "Job Hunt couldn't record this application";
      body.textContent = error;
    } else {
      title.textContent = (result.created ? "✓ Application recorded" : "✓ Already in your tracker");
      const parts = [`${result.title}${result.company ? " at " + result.company : ""}`];
      if (result.resume) parts.push(`Resume: ${result.resume.filename}`);
      parts.push(`Today: ${result.today} of ${result.daily_goal}`);
      body.textContent = parts.join(" · ");
      box.addEventListener("click", () => window.open(result.app_url, "_blank", "noopener"));
    }
    box.append(title, body);
    root.append(box);
    document.documentElement.append(host);
    setTimeout(() => host.remove(), 7000);
  }

  setInterval(tick, 1000);
  tick();
})();
