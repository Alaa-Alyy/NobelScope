const CATEGORY_ICONS = {
  "Physics": "⚛️", "Chemistry": "🧪", "Physiology or Medicine": "🩺",
  "Literature": "📖", "Peace": "🕊️", "Economic Sciences": "📈",
};

// Decade "vibe" themes: purely cosmetic (css only), keyed by decade start year.
const DECADE_THEMES = {
  1900: ["Belle Époque", "🕰️", "#2B1D0E", "#C9A66B"],
  1910: ["The Great War Era", "🎖️", "#2A2A2A", "#9E9E9E"],
  1920: ["Roaring Twenties", "🎷", "#1A1A2E", "#D4AF37"],
  1930: ["Depression Era", "🌫️", "#2B2B2B", "#8C8C8C"],
  1940: ["Wartime & Reconstruction", "⚙️", "#2F3E2F", "#A4C639"],
  1950: ["Atomic Age", "⚛️", "#1B3A4B", "#4FD1C5"],
  1960: ["Swinging Sixties", "☮️", "#3A0CA3", "#F72585"],
  1970: ["Disco Era", "🕺", "#4A148C", "#FF8F00"],
  1980: ["Neon Eighties", "💾", "#1A0B2E", "#00F5D4"],
  1990: ["Digital Dawn", "💻", "#0F2027", "#2C5364"],
  2000: ["Millennium", "🌐", "#232526", "#64B5F6"],
  2010: ["Social Age", "📱", "#1C2541", "#5BC0BE"],
  2020: ["Modern Era", "🚀", "#0A1A33", "#B8902F"],
};

function decadeTheme(year) {
  const decade = Math.floor(year / 10) * 10;
  return DECADE_THEMES[decade] || DECADE_THEMES[2020];
}

const state = { meta: null };

async function fetchJSON(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url} -> HTTP ${res.status}`);
  return res.json();
}

// ---------- Theme ----------
function setupThemeToggle() {
  const btn = document.getElementById("theme-toggle");
  const apply = (theme) => {
    if (theme === "light") {
      document.documentElement.setAttribute("data-theme", "light");
      btn.textContent = "☀️ Light";
    } else {
      document.documentElement.removeAttribute("data-theme");
      btn.textContent = "🌙 Dark";
    }
  };
  const current = localStorage.getItem("nobelscope-theme") || "dark";
  apply(current);

  btn.addEventListener("click", () => {
    const next = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
    localStorage.setItem("nobelscope-theme", next);
    apply(next);
  });
}

// ---------- Tabs ----------
function setupTabs() {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".view").forEach((v) => v.classList.add("hidden"));
      btn.classList.add("active");
      document.getElementById(`view-${btn.dataset.view}`).classList.remove("hidden");
    });
  });
}

// ---------- Metrics ----------
function renderMetrics(meta) {
  const el = document.getElementById("metrics");
  const items = [
    ["📜", meta.total_rows, "Rows (total)"],
    ["🌍", meta.matched_rows, "Matched to population"],
    ["🔁", meta.multi_prize_laureates, "Multiple-prize laureates"],
    ["🗓️", `${meta.years[0]}–${meta.years[meta.years.length - 1]}`, "Year range"],
  ];
  el.innerHTML = items
    .map(([icon, value, label]) => `
      <div class="metric-card">
        <div class="value">${icon} ${value}</div>
        <div class="label">${label}</div>
      </div>`)
    .join("");
}

// ---------- Year Spotlight ----------
async function renderYear(year) {
  const data = await fetchJSON(`/api/year/${year}`);
  const [tagline, emoji, bg, accent] = decadeTheme(year);

  document.documentElement.style.setProperty("--card-accent", accent);
  document.documentElement.style.setProperty("--card-bg-accent", bg);

  const hero = document.getElementById("year-hero");
  hero.innerHTML = `
    <h2>${emoji} Nobel Prizes in ${year}</h2>
    <p>${tagline} vibes</p>
  `;

  const content = document.getElementById("year-content");
  const categories = Object.keys(data.by_category).sort();
  if (categories.length === 0) {
    content.innerHTML = `<p>No laureates recorded for this year (a known gap year, e.g. a category not awarded).</p>`;
    return;
  }

  content.innerHTML = categories
    .map((category) => {
      const laureates = data.by_category[category];
      const cards = laureates
        .map((l) => {
          const icon = l.laureate_type === "organization" ? "🏛️" : "🧑";
          const metaBits = [category];
          if (l.laureate_type !== "organization" && l.age_at_award != null) {
            metaBits.push(`age at award: ${l.age_at_award}`);
          }
          if (l.country) metaBits.push(l.country);
          metaBits.push(`prize share: ${l.prize_share}`);
          const motivation = l.prize_motivation ? `<div class="motivation">“${l.prize_motivation}”</div>` : "";
          return `
            <div class="laureate-card">
              <h4>${icon} ${l.laureate_name}</h4>
              <div class="meta">${metaBits.join(" · ")}</div>
              ${motivation}
              <a href="${l.profile_url}" target="_blank" rel="noopener">🔗 Official profile, photo &amp; biography</a>
            </div>`;
        })
        .join("");
      return `
        <div class="category-block">
          <h3>${CATEGORY_ICONS[category] || ""} ${category}</h3>
          <div class="laureate-grid">${cards}</div>
        </div>`;
    })
    .join("");
}

function setupYearPicker(meta) {
  const select = document.getElementById("year-select");
  select.innerHTML = meta.years.map((y) => `<option value="${y}">${y}</option>`).join("");
  select.value = meta.years[meta.years.length - 1];
  select.addEventListener("change", () => renderYear(Number(select.value)));
  renderYear(Number(select.value));
}

// ---------- Data Explorer ----------
let explorerDebounce = null;

async function loadExplorerData() {
  const q = document.getElementById("search-input").value;
  const category = document.getElementById("category-filter").value;
  const yearMin = document.getElementById("year-min").value;
  const yearMax = document.getElementById("year-max").value;

  const params = new URLSearchParams();
  if (q) params.set("q", q);
  if (category) params.set("category", category);
  if (yearMin) params.set("year_min", yearMin);
  if (yearMax) params.set("year_max", yearMax);

  const data = await fetchJSON(`/api/laureates?${params.toString()}`);
  document.getElementById("result-count").textContent = `${data.count} row(s)`;

  const tbody = document.getElementById("data-table-body");
  tbody.innerHTML = data.rows
    .map((r) => `
      <tr>
        <td>${r.laureate_name ?? ""}</td>
        <td>${r.award_year ?? ""}</td>
        <td>${r.category ?? ""}</td>
        <td>${r.laureate_type ?? ""}</td>
        <td>${r.country_current_standardized ?? ""}</td>
        <td>${r.age_at_award ?? ""}</td>
        <td>${r.prize_share ?? ""}</td>
        <td>${r.population != null ? Math.round(r.population).toLocaleString() : ""}</td>
      </tr>`)
    .join("");
}

function setupExplorer(meta) {
  const categorySelect = document.getElementById("category-filter");
  categorySelect.innerHTML += meta.categories.map((c) => `<option value="${c}">${CATEGORY_ICONS[c] || ""} ${c}</option>`).join("");

  document.getElementById("search-input").addEventListener("input", () => {
    clearTimeout(explorerDebounce);
    explorerDebounce = setTimeout(loadExplorerData, 250);
  });
  categorySelect.addEventListener("change", loadExplorerData);
  document.getElementById("year-min").addEventListener("change", loadExplorerData);
  document.getElementById("year-max").addEventListener("change", loadExplorerData);

  loadExplorerData();
}

// ---------- Figures ----------
function openFigureModal(src, caption) {
  document.getElementById("figure-modal-img").src = src;
  document.getElementById("figure-modal-caption").textContent = caption;
  document.getElementById("figure-modal").classList.remove("hidden");
}

function closeFigureModal() {
  document.getElementById("figure-modal").classList.add("hidden");
  document.getElementById("figure-modal-img").src = "";
}

function setupFigureModal() {
  document.getElementById("figure-modal-close").addEventListener("click", closeFigureModal);
  document.getElementById("figure-modal").addEventListener("click", (e) => {
    if (e.target.id === "figure-modal") closeFigureModal();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeFigureModal();
  });
}

async function setupFigures() {
  const figures = await fetchJSON("/api/figures");
  const grid = document.getElementById("figures-grid");
  grid.innerHTML = figures
    .map((f, i) => `
      <div class="figure-card" data-index="${i}">
        <img src="/figures/${f.file}" alt="${f.caption}" loading="lazy" />
        <div class="caption">${f.caption}</div>
      </div>`)
    .join("");

  grid.querySelectorAll(".figure-card").forEach((card, i) => {
    card.addEventListener("click", () => openFigureModal(`/figures/${figures[i].file}`, figures[i].caption));
  });
}

// ---------- Reports ----------
async function setupReports() {
  const reports = await fetchJSON("/api/reports");
  const el = document.getElementById("reports-content");
  el.innerHTML = reports
    .map((r) => `
      <div class="report-block">
        ${typeof marked !== "undefined" ? marked.parse(r.content) : `<pre>${r.content}</pre>`}
      </div>`)
    .join("");
}

// ---------- Boot ----------
async function boot() {
  setupThemeToggle();
  setupTabs();
  setupFigureModal();
  try {
    const meta = await fetchJSON("/api/meta");
    state.meta = meta;
    renderMetrics(meta);
    setupYearPicker(meta);
    setupExplorer(meta);
    await setupFigures();
    await setupReports();
  } catch (err) {
    document.getElementById("main").innerHTML = `
      <p style="padding:40px;text-align:center;">
        ⚠️ Could not load data (${err.message}).<br/>
        Run <code>python -m src.pipeline</code> first, then reload this page.
      </p>`;
  }
}

boot();
