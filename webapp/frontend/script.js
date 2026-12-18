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
// Each required static figure (reports/figures/*.png) was drawn by pandas/matplotlib
// from a data table the pipeline also saved under person5/outputs/tables/. These
// builders redraw the *same numbers* as a hover-interactive Plotly chart — a bonus
// view, not a replacement for the graded static PNG (linked below each chart).
const PLOTLY_BASE_LAYOUT = {
  paper_bgcolor: "#fff",
  plot_bgcolor: "#fff",
  font: { color: "#2a2217", family: "Inter, sans-serif" },
  margin: { t: 50, r: 20, b: 60, l: 60 },
};

function figNumFromFile(file) {
  return parseInt(file.slice(0, 2), 10);
}

const CHART_BUILDERS = {
  1(tables) {
    const rows = tables["fig1_laureates_per_decade_category_long.csv"];
    const decades = [...new Set(rows.map((r) => r.award_decade_label))];
    const categories = [...new Set(rows.map((r) => r.category))].sort();
    const data = categories.map((cat) => {
      const byDecade = Object.fromEntries(rows.filter((r) => r.category === cat).map((r) => [r.award_decade_label, r]));
      return {
        type: "bar",
        name: cat,
        x: decades,
        y: decades.map((d) => (byDecade[d] ? byDecade[d].prize_rows : 0)),
        customdata: decades.map((d) => (byDecade[d] ? byDecade[d].unique_laureates : 0)),
        hovertemplate: `${cat}<br>%{x}: %{y} prize rows (%{customdata} unique laureates)<extra></extra>`,
      };
    });
    return {
      data,
      layout: { ...PLOTLY_BASE_LAYOUT, barmode: "stack", title: "Laureates per decade by category",
        xaxis: { title: "Decade" }, yaxis: { title: "Prize rows" }, legend: { orientation: "h", y: -0.2 } },
    };
  },
  2(tables) {
    const rows = tables["fig2_age_at_award_rows.csv"];
    return {
      data: [{
        type: "box",
        x: rows.map((r) => r.category),
        y: rows.map((r) => r.age_at_award),
        text: rows.map((r) => r.laureate_name),
        boxpoints: "outliers",
        marker: { color: "#C9972F" },
        hovertemplate: "%{text}<br>age at award: %{y}<extra></extra>",
      }],
      layout: { ...PLOTLY_BASE_LAYOUT, title: "Age at award by category", yaxis: { title: "Age at award" } },
    };
  },
  3(tables) {
    const rows = [...tables["fig3_top15_countries_per_10m.csv"]].sort((a, b) => b.rank - a.rank);
    return {
      data: [{
        type: "bar",
        orientation: "h",
        x: rows.map((r) => r.laureates_per_10m),
        y: rows.map((r) => r.country),
        customdata: rows.map((r) => [r.unique_laureates, r.prize_rows, Math.round(r.population_2025).toLocaleString()]),
        marker: { color: "#C9972F" },
        hovertemplate: "%{y}<br>%{x} laureates per 10M people<br>%{customdata[0]} unique laureates, %{customdata[1]} prize rows<br>2025 population: %{customdata[2]}<extra></extra>",
      }],
      layout: { ...PLOTLY_BASE_LAYOUT, title: "Top 15 countries by laureates per 10 million people",
        xaxis: { title: "Laureates per 10M people" }, margin: { ...PLOTLY_BASE_LAYOUT.margin, l: 150 } },
    };
  },
  4(tables) {
    const rows = [...tables["fig4_missing_share_before_after.csv"]].sort((a, b) => b.missing_pct_after - a.missing_pct_after);
    return {
      data: [
        { type: "bar", name: "Before cleaning", x: rows.map((r) => r.column), y: rows.map((r) => r.missing_pct_before),
          marker: { color: "#6B4A1E" }, hovertemplate: "%{x}<br>before: %{y:.1f}% missing<extra></extra>" },
        { type: "bar", name: "After cleaning", x: rows.map((r) => r.column), y: rows.map((r) => r.missing_pct_after),
          marker: { color: "#C9972F" }, hovertemplate: "%{x}<br>after: %{y:.1f}% missing<extra></extra>" },
      ],
      layout: { ...PLOTLY_BASE_LAYOUT, barmode: "group", title: "Missing values before/after cleaning",
        yaxis: { title: "% of rows missing" }, xaxis: { tickangle: -40 }, legend: { orientation: "h", y: -0.3 } },
    };
  },
  5(tables) {
    const rows = tables["fig5_population_2025_before_after.csv"];
    const groups = [...new Set(rows.map((r) => r.table))];
    return {
      data: groups.map((g) => {
        const sub = rows.filter((r) => r.table === g);
        return {
          type: "box", name: g,
          y: sub.map((r) => r.population_2025),
          text: sub.map((r) => `${r["Country Name"]} (${r.entity_type})`),
          hovertemplate: "%{text}<br>2025 population: %{y:,.0f}<extra></extra>",
        };
      }),
      layout: { ...PLOTLY_BASE_LAYOUT, title: "Population (2025) before/after cleaning",
        yaxis: { title: "Population", type: "log" }, showlegend: false },
    };
  },
  6(tables) {
    const rows = tables["fig6_main_merge_counts.csv"];
    const left = rows.filter((r) => !r.status.startsWith("unmatched_") && r.side !== "matched_world_bank_keys");
    const leftLabels = { matched: "Matched\n(Nobel + population)", only_nobel: "Only Nobel\n(no population)", only_world_bank: "Only World Bank\n(no Nobel prize)" };
    const right = rows.filter((r) => r.status.startsWith("unmatched_"));
    return {
      data: [
        { type: "bar", xaxis: "x", yaxis: "y", x: left.map((r) => leftLabels[r.side] || r.side), y: left.map((r) => r.rows),
          marker: { color: "#C9972F" }, hovertemplate: "%{x}<br>%{y} rows<extra></extra>" },
        { type: "bar", orientation: "h", xaxis: "x2", yaxis: "y2",
          x: right.map((r) => r.rows), y: right.map((r) => r.status),
          marker: { color: "#8B3A3A" }, hovertemplate: "%{y}<br>%{x} Nobel prize rows<extra></extra>" },
      ],
      layout: {
        ...PLOTLY_BASE_LAYOUT,
        title: "Main merge outcome, and why some Nobel rows found no population",
        grid: { rows: 1, columns: 2, pattern: "independent" },
        yaxis: { type: "log", title: "Rows (log scale)" },
        xaxis2: { title: "Nobel prize rows" },
        margin: { ...PLOTLY_BASE_LAYOUT.margin, l: 60 },
      },
    };
  },
};

function openFigureModal(figNum, staticSrc, caption) {
  const modal = document.getElementById("figure-modal");
  const chartEl = document.getElementById("figure-modal-chart");
  document.getElementById("figure-modal-caption").textContent = caption;
  document.getElementById("figure-modal-static-link").href = staticSrc;
  modal.classList.remove("hidden");
  chartEl.innerHTML = `<p style="padding-top:40%;color:#2a2217;">Loading chart…</p>`;

  fetchJSON(`/api/chart-data/${figNum}`)
    .then((tables) => {
      const builder = CHART_BUILDERS[figNum];
      if (!builder) throw new Error("no chart builder for this figure");
      const { data, layout } = builder(tables);
      chartEl.innerHTML = "";
      Plotly.newPlot(chartEl, data, layout, { responsive: true, displaylogo: false });
    })
    .catch((err) => {
      chartEl.innerHTML = `<p style="padding-top:35%;color:#2a2217;">⚠️ Could not load the interactive chart (${err.message}). Use the static-figure link below instead.</p>`;
    });
}

function closeFigureModal() {
  document.getElementById("figure-modal").classList.add("hidden");
  const chartEl = document.getElementById("figure-modal-chart");
  Plotly.purge(chartEl);
  chartEl.innerHTML = "";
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
    const file = figures[i].file;
    card.addEventListener("click", () => openFigureModal(figNumFromFile(file), `/figures/${file}`, figures[i].caption));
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
