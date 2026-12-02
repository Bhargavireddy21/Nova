// Reads the job posting on the current page: title, company, location, pay, description.
// Used by the content script on job sites and injected by the popup on any page.
(() => {
  const clean = (s) => (s || "").replace(/\s+/g, " ").trim();
  const textOf = (el) => (el ? clean(el.innerText || el.textContent) : "");
  const first = (selectors, root = document) => {
    for (const sel of selectors) {
      try {
        const t = textOf(root.querySelector(sel));
        if (t) return t;
      } catch (_) { /* bad selector on this page */ }
    }
    return "";
  };
  const meta = (name) =>
    clean((document.querySelector(`meta[property="${name}"], meta[name="${name}"]`) || {}).content);
  // DOMParser builds an inert document: no scripts run and no images load.
  const stripHtml = (html) => {
    const doc = new DOMParser().parseFromString(String(html || "").replace(/<(br|\/p|\/li|\/div)[^>]*>/gi, "$& "), "text/html");
    return clean(doc.body ? doc.body.textContent : "");
  };

  const SITES = [
    [/linkedin\.com$/, "LinkedIn"], [/indeed\.com$/, "Indeed"], [/myworkday(jobs|site)\.com$/, "Workday"],
    [/greenhouse\.io$/, "Greenhouse"], [/lever\.co$/, "Lever"], [/ashbyhq\.com$/, "Ashby"],
    [/smartrecruiters\.com$/, "SmartRecruiters"], [/icims\.com$/, "iCIMS"], [/glassdoor\.(com|ca)$/, "Glassdoor"],
    [/ziprecruiter\.com$/, "ZipRecruiter"], [/wellfound\.com$/, "Wellfound"], [/bamboohr\.com$/, "BambooHR"],
    [/workable\.com$/, "Workable"], [/jobvite\.com$/, "Jobvite"], [/taleo\.net$/, "Taleo"],
    [/successfactors\.com$/, "SuccessFactors"], [/recruitee\.com$/, "Recruitee"], [/breezy\.hr$/, "Breezy"],
  ];
  const siteName = (host) => {
    for (const [re, name] of SITES) if (re.test(host)) return name;
    return host.replace(/^www\./, "");
  };

  // Site-specific selectors, tried after structured data.
  const SELECTORS = {
    LinkedIn: {
      title: [".job-details-jobs-unified-top-card__job-title h1", ".job-details-jobs-unified-top-card__job-title",
        ".jobs-unified-top-card__job-title", ".top-card-layout__title", "h1"],
      company: [".job-details-jobs-unified-top-card__company-name a", ".job-details-jobs-unified-top-card__company-name",
        ".jobs-unified-top-card__company-name", ".topcard__org-name-link"],
      location: [".job-details-jobs-unified-top-card__primary-description-container .tvm__text",
        ".job-details-jobs-unified-top-card__bullet", ".topcard__flavor--bullet"],
      description: ["#job-details", ".jobs-description__content", ".description__text"],
      salary: [".job-details-jobs-unified-top-card__job-insight span", ".salary"],
    },
    Indeed: {
      title: ['[data-testid="jobsearch-JobInfoHeader-title"]', "h1.jobsearch-JobInfoHeader-title", "h2.jobsearch-JobInfoHeader-title"],
      company: ['[data-testid="inlineHeader-companyName"]', '[data-company-name="true"]'],
      location: ['[data-testid="inlineHeader-companyLocation"]', '[data-testid="job-location"]'],
      description: ["#jobDescriptionText"],
      salary: ["#salaryInfoAndJobType", '[data-testid="jobsearch-OtherJobDetailsContainer"]'],
    },
    Greenhouse: {
      title: [".app-title", ".job__title h1", "h1.section-header", "h1"],
      company: [".company-name"],
      location: [".job__location", ".location"],
      description: [".job__description", "#content"],
    },
    Lever: {
      title: [".posting-headline h2"],
      location: [".posting-categories .location", ".posting-category.location"],
      description: ['[data-qa="job-description"]', ".section-wrapper.page-full-width"],
    },
    Workday: {
      title: ['[data-automation-id="jobPostingHeader"]'],
      location: ['[data-automation-id="locations"] dd', '[data-automation-id="locations"]'],
      description: ['[data-automation-id="jobPostingDescription"]'],
    },
    Ashby: { title: ["h1"], location: ['[class*="_location"]'], description: ['[class*="_descriptionText"]', "main"] },
  };

  function jsonLdJob() {
    for (const s of document.querySelectorAll('script[type="application/ld+json"]')) {
      let data;
      try { data = JSON.parse(s.textContent); } catch (_) { continue; }
      const items = [].concat(data && data["@graph"] ? data["@graph"] : data);
      for (const d of items) {
        const t = d && d["@type"];
        if (t === "JobPosting" || (Array.isArray(t) && t.includes("JobPosting"))) return d;
      }
    }
    return null;
  }

  function ldLocation(d) {
    if (d.jobLocationType === "TELECOMMUTE") return "Remote";
    const locs = [].concat(d.jobLocation || []);
    const names = locs.map((l) => {
      const a = (l && l.address) || {};
      if (typeof a === "string") return a;
      return [a.addressLocality, a.addressRegion, typeof a.addressCountry === "string" ? a.addressCountry : (a.addressCountry || {}).name]
        .filter(Boolean).join(", ");
    }).filter(Boolean);
    return [...new Set(names)].slice(0, 3).join(" · ");
  }

  function ldSalary(d) {
    const b = d.baseSalary;
    if (!b) return "";
    const v = b.value || {};
    const cur = b.currency || "";
    const fmt = (n) => (typeof n === "number" ? n.toLocaleString() : n);
    const range = v.minValue && v.maxValue ? `${fmt(v.minValue)} - ${fmt(v.maxValue)}` : fmt(v.value || v.minValue || v.maxValue || "");
    const unit = (v.unitText || "").toLowerCase();
    return clean(`${cur} ${range}${unit ? " / " + unit : ""}`);
  }

  // A stable address for the posting, so applying from a search list or an apply page maps to one job.
  function canonicalUrl(site) {
    const u = new URL(location.href);
    if (site === "LinkedIn") {
      const id = u.searchParams.get("currentJobId") || (u.pathname.match(/\/jobs\/view\/(\d+)/) || [])[1];
      if (id) return `https://www.linkedin.com/jobs/view/${id}/`;
    }
    if (site === "Indeed") {
      const jk = u.searchParams.get("jk") || u.searchParams.get("vjk");
      if (jk) return `https://${u.host}/viewjob?jk=${jk}`;
    }
    if (site === "Greenhouse") {
      const gh = u.searchParams.get("gh_jid");
      if (gh) return `${u.origin}${u.pathname}?gh_jid=${gh}`;
    }
    let path = u.pathname.replace(/\/(apply|application|thanks|confirmation)(\/.*)?$/i, "");
    return u.origin + (path || "/");
  }

  function extract() {
    const host = location.hostname;
    const site = siteName(host);
    const sel = SELECTORS[site] || {};
    const ld = jsonLdJob();
    let job = { title: "", company: "", location: "", salary: "", description: "" };
    let confidence = "generic";

    if (ld) {
      confidence = "structured";
      job.title = clean(ld.title);
      job.company = clean((ld.hiringOrganization || {}).name || "");
      job.location = ldLocation(ld);
      job.salary = ldSalary(ld);
      job.description = stripHtml(ld.description);
    }
    if (sel.title) {
      const t = first(sel.title);
      if (t && !job.title) job.title = t;
      if (t && confidence === "generic") confidence = "site";
      job.company = job.company || first(sel.company || []);
      job.location = job.location || first(sel.location || []);
      job.salary = job.salary || first(sel.salary || []);
      const desc = first(sel.description || []);
      if (desc.length > job.description.length) job.description = desc;
    }
    // Fallbacks for any other site.
    if (!job.title) job.title = meta("og:title") || first(["h1"]) || clean(document.title);
    if (!job.company) {
      if (site === "Workday") job.company = host.split(".")[0];
      else if (site === "Lever" || site === "Greenhouse" || site === "Ashby") job.company = clean(location.pathname.split("/")[1] || "");
      job.company = job.company || meta("og:site_name");
    }
    if (site === "LinkedIn" && job.title && !job.company) {
      const parts = document.title.split("|").map(clean); // "Title | Company | LinkedIn"
      if (parts.length >= 3) job.company = parts[1];
    }
    if (!job.description) job.description = first(["main", "article"]).slice(0, 20000);

    job.title = job.title.slice(0, 300);
    job.company = job.company.replace(/[-_]+/g, " ").slice(0, 300);
    job.description = job.description.slice(0, 20000);
    const looksLikeJob = confidence !== "generic" ||
      /job|career|position|opening|vacanc|apply|requisition|posting/i.test(location.href);

    return { ...job, url: canonicalUrl(site), source: site, confidence, isJob: looksLikeJob && !!job.title };
  }

  globalThis.JobHuntExtract = extract;
})();
