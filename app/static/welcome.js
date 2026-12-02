// Nova welcome page: scroll reveal and the small interactive examples. All data here is made up.
(() => {
  const $ = (sel, root = document) => root.querySelector(sel);

  // ---------- reveal on scroll ----------
  const items = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
      });
    }, { threshold: 0, rootMargin: "0px 0px -8% 0px" });
    items.forEach((el) => io.observe(el));
  } else {
    items.forEach((el) => el.classList.add("in"));
  }

  // ---------- 2. submit an application ----------
  const apply = $("#demo-apply");
  if (apply) {
    const body = $(".w-job-body", apply);
    const toast = $(".w-toast", apply);
    let timer;
    apply.addEventListener("click", (e) => {
      const action = e.target.closest("[data-action]")?.dataset.action;
      if (action === "submit") {
        body.dataset.state = "done";
        clearTimeout(timer);
        timer = setTimeout(() => toast.classList.add("show"), 450);
      } else if (action === "reset") {
        body.dataset.state = "form";
        toast.classList.remove("show");
      }
    });
  }

  // ---------- 3. resume library ----------
  const resumes = $("#demo-resumes");
  if (resumes) {
    const sent = [
      [["Data Engineer · Acme Air", "today"], ["Data Engineer · Northwind", "Mon"], ["Platform Data Eng. · Contoso", "Mon"],
       ["Data Engineer II · Fabrikam", "last week"], ["Analytics Engineer · Tailspin", "last week"]],
      [["Data Analyst · Woodgrove Bank", "Tue"], ["BI Analyst · Litware", "Tue"], ["Analyst · Proseware", "last week"],
       ["Reporting Analyst · Adatum", "2 weeks ago"]],
      [["Junior Data Engineer · Lucerne", "3 weeks ago"], ["Data Intern · Coho Winery", "a month ago"]],
    ];
    const list = $(".w-sentlist", resumes);
    const show = (i) => {
      resumes.querySelectorAll("[data-resume]").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.resume == i)));
      list.replaceChildren(...sent[i].map(([job, when]) => {
        const li = document.createElement("li");
        const span = document.createElement("span");
        li.textContent = job;
        span.textContent = when;
        li.append(span);
        return li;
      }));
    };
    resumes.addEventListener("click", (e) => {
      const b = e.target.closest("[data-resume]");
      if (b) show(Number(b.dataset.resume));
    });
    show(0);
  }

  // ---------- 4. daily goal ----------
  const day = $("#demo-day");
  if (day) {
    const goal = 5;
    let today = 2, week = 17;
    const render = () => {
      $("[data-today]", day).textContent = today;
      $("[data-week]", day).textContent = week;
      const bar = $(".w-progress", day);
      bar.setAttribute("aria-valuenow", today);
      bar.querySelector("span").style.setProperty("--p", `${Math.min(100, (today / goal) * 100)}%`);
      $("[data-bar]", day).style.setProperty("--h", `${Math.min(100, (today / goal) * 100)}%`);
      const left = goal - today;
      $("[data-msg]", day).textContent = left > 0 ? `${left} more to reach today's goal` : "Goal reached. Nice work! 🎉";
      $("[data-action=apply-one]", day).textContent = today >= 8 ? "↺ Start the day again" : "+ Apply to one more";
    };
    day.addEventListener("click", (e) => {
      if (!e.target.closest("[data-action=apply-one]")) return;
      if (today >= 8) { week -= today - 2; today = 2; } else { today += 1; week += 1; }
      render();
    });
    render();
  }

  // ---------- 5. inbox ----------
  const inbox = $("#demo-inbox");
  if (inbox) {
    const badge = $(".w-badge", inbox);
    const read = $("[data-action=read-mail]", inbox);
    const undo = $("[data-action=undo]", inbox);
    const set = (status) => { badge.dataset.status = status; badge.textContent = status; };
    inbox.addEventListener("click", (e) => {
      const action = e.target.closest("[data-action]")?.dataset.action;
      if (action === "read-mail") { set("Interview"); read.hidden = true; undo.hidden = false; }
      if (action === "undo") { set("Applied"); read.hidden = false; undo.hidden = true; }
    });
  }

  // ---------- 6. to-do reminder ----------
  const todo = $("#demo-todo");
  if (todo) {
    const update = () => {
      const open = [...todo.querySelectorAll("input")].filter((i) => !i.checked).map((i) => i.parentElement.textContent.trim());
      const n = open.length;
      const notif = $(".w-notif", todo);
      notif.classList.toggle("all-done", n === 0);
      $("[data-notif-title]", todo).textContent = n
        ? `${n} thing${n === 1 ? "" : "s"} left on your to-do list`
        : "All done for today ✓ (no reminder needed)";
      $("[data-notif-body]", todo).textContent = n ? open.map((t) => "• " + t).join("\n") : "Nova only reminds you when something is still open.";
    };
    todo.addEventListener("change", update);
    update();
  }
})();
