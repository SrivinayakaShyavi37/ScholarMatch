const tabButtons = document.querySelectorAll(".tab-btn");
const tabPanels = document.querySelectorAll(".tab-panel");
const onlyEligibleCheckbox = document.getElementById("only-eligible");
const refreshBtn = document.getElementById("refresh-btn");
const filePills = document.querySelectorAll(".file-pill");
const copyCodeBtn = document.getElementById("copy-code-btn");

let latestMatches = [];
let activeSourceFile = "app.py";

tabButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    tabButtons.forEach((b) => b.classList.remove("active"));
    tabPanels.forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById(btn.dataset.tab).classList.add("active");
    if (btn.dataset.tab === "database-panel") {
      loadAllScholarships();
    } else if (btn.dataset.tab === "source-panel") {
      loadSourceFile(activeSourceFile);
    }
  });
});

function getProfile() {
  return {
    state: document.getElementById("state").value,
    category: document.getElementById("category").value,
    gender: document.getElementById("gender").value,
    level: document.getElementById("level").value,
    income: Number(document.getElementById("income").value || 0),
  };
}

function formatINR(num) {
  return "₹" + Number(num || 0).toLocaleString("en-IN");
}

function renderMatches() {
  const listEl = document.getElementById("matches-list");
  const filtered = onlyEligibleCheckbox.checked
    ? latestMatches.filter((m) => m.eligible)
    : latestMatches;

  if (!filtered.length) {
    listEl.innerHTML = `<div class="panel-box"><p class="muted">No scholarships match your current filter. Uncheck "Show only eligible" or add a circular in the extractor tab.</p></div>`;
    return;
  }

  listEl.innerHTML = filtered
    .map((item) => {
      const statusPill = item.eligible
        ? `<span class="pill pill-ok">Eligible • ${item.match_score}%</span>`
        : `<span class="pill pill-no">${item.status} • ${item.match_score}%</span>`;

      const daysText =
        item.days_left >= 0
          ? `<span class="pill pill-warn">${item.days_left} days left</span>`
          : `<span class="pill pill-no">Deadline passed</span>`;

      const reasonsHtml = (item.reasons || [])
        .map((r) => `<li>${r}</li>`)
        .join("");

      return `
        <article class="scheme-card">
          <div class="scheme-top">
            <h3 class="scheme-title">${item.name}</h3>
            <span class="scheme-amount">${formatINR(item.amount)}</span>
          </div>
          <p class="muted">${item.provider} • Due ${item.deadline}</p>
          <div>${statusPill}${daysText}</div>
          <ul class="reasons-list">${reasonsHtml}</ul>
          <a class="btn btn-link" href="${item.apply_link}" target="_blank" rel="noopener noreferrer">Official Portal ↗</a>
        </article>
      `;
    })
    .join("");
}

async function fetchMatches() {
  const res = await fetch("/api/matches", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(getProfile()),
  });
  const data = await res.json();
  latestMatches = data.matches || [];

  document.getElementById("kpi-eligible").textContent =
    `${data.summary.eligible_count} / ${data.summary.total_count}`;
  document.getElementById("kpi-aid").textContent = formatINR(data.summary.total_aid);
  document.getElementById("kpi-urgent").textContent = data.summary.closing_soon;

  renderMatches();
}

async function loadAllScholarships() {
  const res = await fetch("/api/scholarships");
  const data = await res.json();
  const tbody = document.getElementById("db-table-body");
  const rows = data.scholarships || [];

  tbody.innerHTML = rows
    .map(
      (r) => `
      <tr>
        <td><strong>${r.name}</strong></td>
        <td>${r.provider}</td>
        <td>${formatINR(r.amount)}</td>
        <td>${r.deadline}</td>
        <td>${formatINR(r.max_income)}</td>
        <td>${r.state}</td>
        <td>${r.course_level}</td>
      </tr>
    `
    )
    .join("");
}

async function loadSourceFile(fileName) {
  activeSourceFile = fileName;
  const res = await fetch(`/api/source-code?file=${encodeURIComponent(fileName)}`);
  const data = await res.json();
  document.getElementById("source-file-label").textContent = data.file;
  document.getElementById("source-line-count").textContent = `${data.line_count} lines`;
  document.getElementById("source-code-block").textContent = data.code;
}

filePills.forEach((pill) => {
  pill.addEventListener("click", () => {
    filePills.forEach((p) => p.classList.remove("active"));
    pill.classList.add("active");
    loadSourceFile(pill.dataset.file);
  });
});

copyCodeBtn.addEventListener("click", async () => {
  const codeText = document.getElementById("source-code-block").textContent;
  try {
    await navigator.clipboard.writeText(codeText);
    const prev = copyCodeBtn.textContent;
    copyCodeBtn.textContent = "Copied!";
    setTimeout(() => {
      copyCodeBtn.textContent = prev;
    }, 1500);
  } catch (_) {}
});

document.getElementById("load-sample-btn").addEventListener("click", () => {
  document.getElementById("notice-text").value = window.SAMPLE_NOTICE || "";
});

document.getElementById("extract-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const statusEl = document.getElementById("extract-status");
  statusEl.textContent = "Extracting rules...";

  const formData = new FormData(e.target);
  const res = await fetch("/api/extract", {
    method: "POST",
    body: formData,
  });
  const data = await res.json();

  if (!res.ok) {
    statusEl.textContent = data.error || "Extraction failed.";
    return;
  }

  const ext = data.extracted;
  document.getElementById("ext-name").value = ext.name;
  document.getElementById("ext-provider").value = ext.provider;
  document.getElementById("ext-amount").value = ext.amount;
  document.getElementById("ext-income").value = ext.max_income;
  document.getElementById("ext-deadline").value = ext.deadline;
  document.getElementById("ext-categories").value = ext.categories;
  document.getElementById("ext-state").value = ext.state;
  document.getElementById("ext-gender").value = ext.gender;
  document.getElementById("ext-level").value = ext.course_level;
  document.getElementById("ext-link").value = ext.apply_link;

  document.getElementById("save-extracted-form").classList.remove("hidden");
  statusEl.textContent = "Extracted rules ready. Review and click 'Add to Database'.";
});

document.getElementById("save-extracted-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    name: document.getElementById("ext-name").value,
    provider: document.getElementById("ext-provider").value,
    amount: Number(document.getElementById("ext-amount").value),
    max_income: Number(document.getElementById("ext-income").value),
    deadline: document.getElementById("ext-deadline").value,
    categories: document.getElementById("ext-categories").value,
    state: document.getElementById("ext-state").value,
    gender: document.getElementById("ext-gender").value,
    course_level: document.getElementById("ext-level").value,
    apply_link: document.getElementById("ext-link").value,
  };

  const res = await fetch("/api/scholarships", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (res.ok) {
    document.getElementById("extract-status").textContent = "Saved to scholarships.csv! Matches updated.";
    await fetchMatches();
  }
});

refreshBtn.addEventListener("click", fetchMatches);
onlyEligibleCheckbox.addEventListener("change", renderMatches);
["state", "category", "gender", "level", "income"].forEach((id) => {
  document.getElementById(id).addEventListener("change", fetchMatches);
});

fetchMatches();
