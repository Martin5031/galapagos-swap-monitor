/* =========================================================
   Galápagos Swap Monitor — shared site script
   ---------------------------------------------------------
   What this file does, in order:
   1. Builds the header, navigation and footer on every page,
      so they are edited in ONE place (the NAV list below).
   2. Provides small helpers: loadJSON, formatting, tables.
   3. Provides makeFigure(), which draws a Chart.js chart with
      its title, source line, as-of date and a table view.
      If a dataset is empty it shows an "awaiting data" notice
      instead of inventing numbers.
   4. Runs the page-specific code, chosen by the data-page
      attribute on <body>.
   All numbers come from /data/*.json, which scripts/build_site_data.py
   builds from the project's research datasets.
   ========================================================= */

const SITE = {
  name: "Galápagos Swap Monitor",
  author: "Martin Proano",
  repoUrl: "https://github.com/Martin5031/galapagos-swap-monitor",
};

const NAV = [
  { href: "index.html", label: "Overview", page: "overview" },
  { href: "tracker.html", label: "Tracker", page: "tracker" },
  { href: "analysis.html", label: "Analysis", page: "analysis" },
  { href: "swaps.html", label: "Swap Comparison", page: "swaps" },
  { href: "map.html", label: "Map", page: "map" },
  { href: "methodology.html", label: "Methodology", page: "methodology" },
  { href: "data.html", label: "Data", page: "data" },
  { href: "changelog.html", label: "Changelog", page: "changelog" },
  { href: "public-finance.html", label: "Why PFM", page: "pfm" },
  { href: "about.html", label: "About", page: "about" },
];

/* ---------------- 1. Header, banner, footer ---------------- */

function buildChrome() {
  const page = document.body.dataset.page;
  const activePage = page === "deal" ? "swaps" : page; // deal profiles belong to Swap Comparison

  const header = document.createElement("header");
  header.className = "site-header";
  header.innerHTML = `
    <div class="wrap">
      <a class="brand" href="index.html">Galápagos <span>Swap Monitor</span></a>
      <button class="nav-toggle" aria-expanded="false" aria-controls="site-nav">Menu</button>
      <nav class="site-nav" id="site-nav" aria-label="Main">
        <ul>
          ${NAV.map((n) => `<li><a href="${n.href}"${n.page === activePage ? ' aria-current="page"' : ""}>${n.label}</a></li>`).join("")}
        </ul>
      </nav>
    </div>`;

  const banner = document.createElement("div");
  banner.className = "wip-banner";
  banner.setAttribute("role", "note");
  banner.innerHTML = `Early release: Galápagos deal terms, conservation funding and the spread event study are live. The other four deals are still being sourced. <a href="changelog.html">What changed</a>`;

  const skip = document.createElement("a");
  skip.className = "skip";
  skip.href = "#main";
  skip.textContent = "Skip to content";

  document.body.prepend(skip, banner, header);

  const toggle = header.querySelector(".nav-toggle");
  const nav = header.querySelector(".site-nav");
  toggle.addEventListener("click", () => {
    const open = nav.classList.toggle("open");
    toggle.setAttribute("aria-expanded", String(open));
  });

  const footer = document.createElement("footer");
  footer.className = "site-footer";
  footer.innerHTML = `
    <div class="wrap">
      <p>${SITE.name} · An independent research project by ${SITE.author}, O'Neill School of Public and Environmental Affairs, Indiana University. Not affiliated with any government, fund or financial institution. Not investment advice.</p>
      <nav aria-label="Footer">
        <a href="methodology.html">Methodology</a>
        <a href="data.html">Data and downloads</a>
        <a href="changelog.html">Changelog</a>
        <a href="about.html">About</a>
        ${SITE.repoUrl ? `<a href="${SITE.repoUrl}">Source code</a>` : ""}
      </nav>
    </div>`;
  document.body.append(footer);
}

/* ---------------- 2. Helpers ---------------- */

async function loadJSON(path) {
  const res = await fetch(path, { cache: "no-cache" });
  if (!res.ok) throw new Error(`Could not load ${path} (HTTP ${res.status})`);
  return res.json();
}

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

const PENDING = '<span class="pending">Not yet sourced</span>';
const NA = '<span class="pending">Not published</span>';

/** US$ millions with one decimal, e.g. 2400000 -> "$2.4m". */
function usdM(n) {
  if (n === null || n === undefined) return null;
  return "$" + (n / 1e6).toLocaleString("en-US", { maximumFractionDigits: 1, minimumFractionDigits: 1 }) + "m";
}
function bp(n) {
  return (n > 0 ? "+" : n < 0 ? "−" : "") + Math.abs(n).toLocaleString("en-US", { maximumFractionDigits: 1 }) + " bp";
}

/** Show a fact object {value, unit, source, as_of, status} as text. */
function factValue(f) {
  if (!f || f.value === null || f.value === undefined) return PENDING;
  const v = typeof f.value === "number" && f.unit !== "year" ? f.value.toLocaleString("en-US") : esc(f.value);
  const unit = f.unit && !["text", "year"].includes(f.unit) ? ` <span class="meta">${esc(f.unit)}</span>` : "";
  return v + unit;
}

const STATUS = {
  confirmed: ["ok", "Confirmed"],
  reported: ["muted", "Reported"],
  conflicting: ["warn", "Sources differ"],
  needs_verification: ["warn", "Needs verification"],
  inferred: ["muted", "Inferred"],
  derived: ["muted", "Derived"],
};
function statusBadge(status) {
  const [cls, label] = STATUS[status] || ["warn", "Unverified"];
  return `<span class="badge ${cls}">${label}</span>`;
}
function verifiedBadge(f) {
  if (!f || f.value === null || f.value === undefined) return '<span class="badge muted">Pending</span>';
  return statusBadge(f.status || (f.verified ? "confirmed" : "unverified"));
}
function sourceCell(f) {
  if (!f || !f.source) return PENDING;
  return f.source_url ? `<a href="${esc(f.source_url)}" rel="noopener">${esc(f.source)}</a>` : esc(f.source);
}

/** Build an HTML table from column definitions and rows. */
function tableHTML(columns, rows, emptyText = "No rows yet.") {
  const head = columns.map((c) => `<th scope="col">${esc(c.label)}</th>`).join("");
  const body = rows.length
    ? rows.map((r) => `<tr>${columns.map((c) => `<td${c.num ? ' class="num"' : ""}>${c.html ? c.html(r) : esc(r[c.key])}</td>`).join("")}</tr>`).join("")
    : `<tr><td colspan="${columns.length}" class="pending">${esc(emptyText)}</td></tr>`;
  return `<div class="table-wrap"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
}

function statsHTML(items) {
  return items.map(([n, l]) => `<div class="stat"><div class="num">${n}</div><div class="label">${l}</div></div>`).join("");
}

function showError(el, err) {
  el.innerHTML = `<div class="callout warn"><p><strong>Could not load data.</strong> ${esc(err.message)}. If you opened this file directly from disk, run a local server instead (see README).</p></div>`;
  console.error(err);
}

/* ---------------- 3. Figures ---------------- */

const COLORS = {
  s1: "#257de0", // blue
  s2: "#f47230", // orange
  s3: "#00b894", // aqua
  s4: "#f2a600", // yellow
  grid: "#ecebe6",
  text: "#4a5568",
  marker: "#15233b",
  band: "rgba(37, 125, 224, 0.08)",
};

/* Small Chart.js plugin: dashed vertical marker lines and shaded windows.
   In a chart's options: plugins: { markers: { lines: [{x, label}], bands: [{from, to}] } }
   x, from and to are x-axis labels (dates, months or day numbers). */
const markersPlugin = {
  id: "markers",
  beforeDatasetsDraw(chart, _args, opts) {
    const { ctx, chartArea: a, scales } = chart;
    const labels = scales.x.getLabels();
    ctx.save();
    (opts.bands || []).forEach((b) => {
      const i1 = labels.indexOf(b.from), i2 = labels.indexOf(b.to);
      if (i1 < 0 || i2 < 0) return;
      const x1 = scales.x.getPixelForValue(i1), x2 = scales.x.getPixelForValue(i2);
      ctx.fillStyle = COLORS.band;
      ctx.fillRect(x1, a.top, x2 - x1, a.bottom - a.top);
    });
    ctx.restore();
  },
  afterDatasetsDraw(chart, _args, opts) {
    const { ctx, chartArea: a, scales } = chart;
    const labels = scales.x.getLabels();
    ctx.save();
    (opts.lines || []).forEach((m, i) => {
      const idx = labels.indexOf(m.x);
      if (idx < 0) return;
      const x = scales.x.getPixelForValue(idx);
      ctx.strokeStyle = COLORS.marker;
      ctx.setLineDash([4, 4]);
      ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(x, a.top); ctx.lineTo(x, a.bottom); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = COLORS.marker;
      ctx.font = "12px " + getComputedStyle(document.body).fontFamily;
      const right = x > (a.left + a.right) / 2;
      ctx.textAlign = right ? "right" : "left";
      ctx.fillText(m.label, x + (right ? -6 : 6), a.top + 14 + i * 16);
    });
    ctx.restore();
  },
};

/**
 * Draw a numbered figure inside `container`.
 * opts = { number, title, subtitle, source, asOf, chart, isEmpty, emptyText, table: {columns, rows}, height }
 * Every figure must pass `source` and `asOf`.
 */
function makeFigure(container, opts) {
  const id = "fig-" + Math.random().toString(36).slice(2, 8);
  const fig = document.createElement("figure");
  fig.className = "chart";
  fig.innerHTML = `
    <div class="fig-title">Figure ${esc(opts.number)}. ${esc(opts.title)}</div>
    ${opts.subtitle ? `<div class="fig-sub">${opts.subtitle}</div>` : ""}
    <div class="chart-box"${opts.height ? ` style="height:${opts.height}px"` : ""}>
      <canvas id="${id}" role="img" aria-label="${esc(opts.title)}"></canvas>
      ${opts.isEmpty ? `<div class="chart-empty"><div><strong>Awaiting data.</strong><br>${esc(opts.emptyText || "This chart will populate once sourced figures are added.")}</div></div>` : ""}
    </div>
    <figcaption><strong>Source:</strong> ${opts.source} · <strong>As of:</strong> ${esc(opts.asOf || "n/a")}</figcaption>
    ${opts.table ? `<details class="table-view"><summary>View the data as a table</summary>${tableHTML(opts.table.columns, opts.table.rows)}</details>` : ""}
  `;
  container.append(fig);

  if (typeof Chart === "undefined") return fig; // Chart.js failed to load; the table still works.
  Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
  Chart.defaults.color = COLORS.text;
  const cfg = opts.chart;
  cfg.plugins = [...(cfg.plugins || []), markersPlugin];
  cfg.options = Object.assign({ responsive: true, maintainAspectRatio: false, interaction: { mode: "index", intersect: false } }, cfg.options || {});
  new Chart(document.getElementById(id), cfg);
  return fig;
}

function lineDS(label, data, color, extra = {}) {
  return Object.assign({ label, data, borderColor: color, backgroundColor: color, borderWidth: 2, pointRadius: 0, pointHoverRadius: 4, tension: 0 }, extra);
}
const axis = (title, extra = {}) => Object.assign({ title: { display: !!title, text: title }, grid: { color: COLORS.grid } }, extra);

const SPREAD_SOURCE = (m) =>
  `Banco Central de Reserva del Perú, daily EMBIG spreads based on J.P. Morgan, series PD43666XD (Ecuador) and PD43670XD (EM composite) (<a href="${esc(m.source_url)}" rel="noopener">link</a>); chart by the author`;

/* ---------------- 4. Page code ---------------- */

const pages = {
  /* ---------- Overview ---------- */
  async overview() {
    const statsEl = document.getElementById("stats");
    const figEl = document.getElementById("fig-overview");
    try {
      const [spreads, es, tracker, terms, sources] = await Promise.all([
        loadJSON("data/spreads_latest.json").catch(() => loadJSON("data/spreads.json")),
        loadJSON("data/results/event_study.json"),
        loadJSON("data/tracker.json"),
        loadJSON("data/galapagos_deal_terms.json"),
        loadJSON("data/sources.json"),
      ]);
      const h1 = es.results.find((r) => r.id === "H1");
      const h2 = es.results.find((r) => r.id === "H2");
      const snap = tracker.snapshots.find((s) => s.as_of === "2025-05-31");
      statsEl.innerHTML = statsHTML([
        [bp(h1.cac_bp), `Abnormal spread change, days 0 to +2 (p = ${h1.placebo_p.toFixed(2)}): weak evidence`],
        [usdM(snap.disbursed_usd), "Disbursed by the Galápagos Life Fund, as of 31 May 2025"],
        [terms.records.length, "Deal terms sourced, each with page and quote"],
        [sources.records.length, "Documents cited"],
      ]);
      document.getElementById("headline").innerHTML = `
        <p><strong>Early findings.</strong> Borrowing costs: ${esc(h1.verdict)} Through settlement: ${esc(h2.verdict)} <a href="analysis.html">Read the analysis →</a></p>
        <p>Conservation funding: as of 31 May 2025, the Galápagos Life Fund reported ${usdM(snap.disbursed_usd)} disbursed and ${usdM(snap.committed_usd)} approved. <a href="tracker.html">See the tracker →</a></p>`;

      makeFigure(figEl, {
        number: 1,
        title: `Ecuador's sovereign spread versus the emerging-market average, ${spreads.dates[0].slice(0, 4)}–${spreads.dates[spreads.dates.length - 1].slice(0, 4)}`,
        subtitle: `Daily J.P. Morgan EMBIG spread, basis points over U.S. Treasuries. Dashed line: the swap's tender offer launch, 26 April 2023.${spreads.meta.updated ? ` Updated automatically each month; data through ${spreads.meta.last}. J.P. Morgan revised its index method in September 2026.` : ""}`,
        source: SPREAD_SOURCE(spreads.meta),
        asOf: spreads.meta.updated || spreads.meta.as_of,
        chart: {
          type: "line",
          data: { labels: spreads.dates, datasets: [
            lineDS("Ecuador", spreads.series.ECU, COLORS.s1),
            lineDS("Emerging-market composite", spreads.series.EMBIG_EM, COLORS.s2),
          ]},
          options: {
            scales: { x: axis("", { ticks: { maxTicksLimit: window.innerWidth < 600 ? 4 : 8, maxRotation: 0 }, grid: { display: false } }), y: axis("Spread (bp)", { beginAtZero: true }) },
            plugins: { markers: { lines: [{ x: "2023-04-26", label: "Swap tender launched" }] } },
          },
        },
      });
    } catch (e) { showError(statsEl, e); }
  },

  /* ---------- Tracker ---------- */
  async tracker() {
    const el = document.getElementById("tracker-content");
    try {
      const [tr, swaps, flows] = await Promise.all([loadJSON("data/tracker.json"), loadJSON("data/swaps.json"), loadJSON("data/glf_funding.json")]);
      const snaps = tr.snapshots;
      const latest = snaps.filter((s) => s.disbursed_usd !== null).slice(-1)[0];
      const share = latest.expected_usd ? Math.round((latest.disbursed_usd / latest.expected_usd) * 100) : null;
      document.getElementById("tracker-stats").innerHTML = statsHTML([
        [usdM(latest.expected_usd), `Estimated promised to date, ${latest.as_of} (our estimate, not an official schedule)`],
        [usdM(latest.committed_usd), `Approved by the fund, ${latest.as_of}`],
        [usdM(latest.disbursed_usd), `Disbursed, ${latest.as_of}`],
        [share !== null ? share + "%" : "—", "Progress: disbursed ÷ estimated promised"],
      ]);

      const m = (v) => (v === null || v === undefined ? null : Math.round(v / 1e5) / 10);
      makeFigure(el, {
        number: 1,
        title: "Galápagos conservation funding: estimated promised, approved and disbursed",
        subtitle: "Cumulative, US$ millions, on each date the Galápagos Life Fund published figures. The dashed line is our estimate of funding expected under the deal, not an official schedule. A missing bar means no figure was published.",
        source: `Galápagos Life Fund reports and posts (S06, S07, S09); expected line derived from DFC press release terms (T18, T22). See the <a href="data.html#dict-glf_funding">data dictionary</a>.`,
        asOf: tr.meta.as_of,
        chart: {
          type: "bar",
          data: { labels: snaps.map((s) => s.as_of), datasets: [
            { type: "line", label: "Estimated promised (estimate)", data: snaps.map((s) => m(s.expected_usd)), borderColor: COLORS.s4, backgroundColor: COLORS.s4, borderDash: [6, 4], borderWidth: 2, pointRadius: 4 },
            { label: "Approved (committed)", data: snaps.map((s) => m(s.committed_usd)), backgroundColor: COLORS.s1, borderRadius: 4 },
            { label: "Disbursed", data: snaps.map((s) => m(s.disbursed_usd)), backgroundColor: COLORS.s2, borderRadius: 4 },
          ]},
          options: { scales: { x: axis("", { grid: { display: false } }), y: axis("US$ millions", { beginAtZero: true }) } },
        },
        table: {
          columns: [
            { key: "as_of", label: "As of" },
            { label: "Estimated promised", html: (r) => usdM(r.expected_usd) || NA },
            { label: "Approved", html: (r) => (usdM(r.committed_usd) || NA) + `<br><span class="meta">${esc(r.committed_note)}</span>` },
            { label: "Disbursed", html: (r) => (r.disbursed_usd === null ? NA : usdM(r.disbursed_usd)) + `<br><span class="meta">${esc(r.disbursed_note)}</span>` },
            { key: "sources", label: "Source" },
          ],
          rows: snaps,
        },
      });

      const ecu = swaps.swaps.find((s) => s.id === "ecuador-galapagos-2023");
      document.getElementById("tracker-terms").innerHTML = tableHTML(
        [
          { label: "Term", html: (r) => esc(r[0]) },
          { label: "Value", html: (r) => factValue(r[1]) },
          { label: "Status", html: (r) => verifiedBadge(r[1]) },
          { label: "Source", html: (r) => sourceCell(r[1]) },
        ],
        [
          ["Total conservation resources", ecu.conservation_commitment_total],
          ["Term (loan tenor, years)", ecu.commitment_period],
          ["Conservation vehicle", ecu.conservation_vehicle],
        ]
      );

      document.getElementById("glf-records").innerHTML = tableHTML(
        [
          { key: "record_id", label: "ID" },
          { key: "flow_type", label: "Type" },
          { key: "item", label: "Item" },
          { label: "Amount", html: (r) => (r.amount_usd === null || r.amount_usd === "" ? "" : "$" + Number(r.amount_usd).toLocaleString("en-US")), num: true },
          { key: "as_of_date", label: "As of" },
          { label: "Source", html: (r) => `${esc(r.source_id)}, ${esc(r.source_location)}` },
          { label: "Status", html: (r) => statusBadge(r.status) },
        ],
        flows.records
      );
    } catch (e) { showError(el, e); }
  },

  /* ---------- Analysis ---------- */
  async analysis() {
    const el = document.getElementById("analysis-figs");
    try {
      const [es, path, h3, events, mde] = await Promise.all([
        loadJSON("data/results/event_study.json"),
        loadJSON("data/results/event_path.json"),
        loadJSON("data/results/h3_monthly.json"),
        loadJSON("data/events.json"),
        loadJSON("data/results/mde.json"),
      ]);
      const R = Object.fromEntries(es.results.map((r) => [r.id, r]));
      const srcES = `Author's calculations from BCRP daily EMBIG spreads and FRED controls (<a href="${esc(es.meta.sources[0].url)}" rel="noopener">BCRP</a>, <a href="${esc(es.meta.sources[1].url)}" rel="noopener">FRED</a>), downloaded ${esc(es.meta.sources[0].downloaded)}`;

      document.getElementById("verdict").innerHTML = `
        <p><strong>Primary test (H1, days 0 to +2):</strong> ${bp(R.H1.cac_bp)}, placebo p = ${R.H1.placebo_p.toFixed(2)}. ${esc(R.H1.verdict)}</p>
        <p><strong>Secondary test (H2, days 0 to +9):</strong> ${bp(R.H2.cac_bp)}, placebo p = ${R.H2.placebo_p.toFixed(2)}. ${esc(R.H2.verdict)}</p>
        <p><strong>Leak test (days −10 to −1):</strong> ${bp(R.pretrend.cac_bp)}, placebo p = ${R.pretrend.placebo_p.toFixed(2)}. ${esc(R.pretrend.verdict)}</p>`;

      // Figure 1: estimates with 95% placebo intervals (bar = interval, dot = estimate)
      const order = ["pretrend", "H1", "H2"];
      const short = { pretrend: "Leak test (−10 to −1)", H1: "H1 (0 to +2)", H2: "H2 (0 to +9)" };
      makeFigure(el, {
        number: 1,
        title: "Cumulative abnormal change in Ecuador's spread, by window",
        subtitle: "Point estimate (dot) and 95% placebo interval (bar), basis points. Below zero means Ecuador's spread fell more than markets predicted.",
        source: srcES,
        asOf: es.meta.as_of,
        chart: {
          type: "bar",
          data: { labels: order.map((k) => short[k]), datasets: [
            { type: "scatter", label: "Estimate", data: order.map((k) => ({ x: short[k], y: R[k].cac_bp })), backgroundColor: COLORS.marker, pointRadius: 6, pointHoverRadius: 7 },
            { label: "95% placebo interval", data: order.map((k) => R[k].placebo_ci95_bp), backgroundColor: "rgba(37,125,224,0.35)", borderColor: COLORS.s1, borderWidth: 1, borderRadius: 4, barPercentage: 0.35 },
          ]},
          options: {
            interaction: { mode: "nearest", intersect: true },
            scales: { x: axis("", { grid: { display: false } }), y: axis("Basis points") },
            plugins: { tooltip: { callbacks: { label: (c) => (Array.isArray(c.raw) ? `95% interval: ${c.raw[0]} to ${c.raw[1]} bp` : `Estimate: ${c.raw.y} bp`) } } },
          },
        },
        table: {
          columns: [
            { key: "label", label: "Window" },
            { label: "Dates", html: (r) => esc(r.dates.join(" to ")) },
            { label: "Estimate", html: (r) => bp(r.cac_bp), num: true },
            { label: "Placebo p", html: (r) => r.placebo_p.toFixed(3), num: true },
            { label: "Placebo 95% CI", html: (r) => `${r.placebo_ci95_bp[0]} to ${r.placebo_ci95_bp[1]}`, num: true },
            { label: "Parametric p", html: (r) => r.parametric_p.toFixed(3), num: true },
            { label: "Parametric 95% CI", html: (r) => `${r.parametric_ci95_bp[0]} to ${r.parametric_ci95_bp[1]}`, num: true },
          ],
          rows: es.results,
        },
      });

      // Figure 2: Ecuador's spread level around day 0
      const days = path.rows.map((r) => r.day);
      makeFigure(el, {
        number: 2,
        title: "Ecuador's spread around the tender launch",
        subtitle: "Daily EMBIG spread, basis points, trading days −30 to +30. Day 0 is 26 April 2023. Shaded: the H2 window (days 0 to +9).",
        source: `BCRP daily EMBIG spread for Ecuador, series PD43666XD (<a href="${esc(es.meta.sources[0].url)}" rel="noopener">link</a>)`,
        asOf: es.meta.as_of,
        chart: {
          type: "line",
          data: { labels: days, datasets: [lineDS("Ecuador spread", path.rows.map((r) => r.ecu_spread_bp), COLORS.s1, { pointRadius: 2 })] },
          options: {
            plugins: { legend: { display: false }, markers: { lines: [{ x: 0, label: "Day 0: tender launched" }], bands: [{ from: 0, to: 9 }] } },
            scales: { x: axis("Trading days relative to 26 April 2023", { grid: { display: false }, ticks: { maxTicksLimit: 13 } }), y: axis("Spread (bp)") },
          },
        },
        table: { columns: [{ key: "day", label: "Day" }, { key: "date", label: "Date" }, { key: "ecu_spread_bp", label: "Spread (bp)", num: true }], rows: path.rows },
      });

      // Figure 3: cumulative abnormal change from day 0
      makeFigure(el, {
        number: 3,
        title: "Cumulative abnormal change from day 0",
        subtitle: "Actual minus model-predicted change in Ecuador's spread, added up from day 0, basis points. The prediction uses the emerging-market composite, oil prices and the U.S. 10-year yield.",
        source: srcES,
        asOf: es.meta.as_of,
        chart: {
          type: "line",
          data: { labels: days, datasets: [lineDS("Cumulative abnormal change", path.rows.map((r) => r.cac_from_day0_bp), COLORS.s2, { pointRadius: 2 })] },
          options: {
            plugins: { legend: { display: false }, markers: { lines: [{ x: 0, label: "Day 0" }, { x: 9, label: "Day +9: settlement" }] } },
            scales: { x: axis("Trading days relative to 26 April 2023", { grid: { display: false }, ticks: { maxTicksLimit: 13 } }), y: axis("Basis points") },
          },
        },
        table: { columns: [{ key: "day", label: "Day" }, { key: "date", label: "Date" }, { key: "abnormal_bp", label: "Abnormal change (bp)", num: true }, { key: "cac_from_day0_bp", label: "Cumulative from day 0 (bp)", num: true }], rows: path.rows.filter((r) => r.cac_from_day0_bp !== null) },
      });

      // Power and robustness
      const w = mde.by_window;
      document.getElementById("mde").innerHTML = `<p>Before looking at the event window, we computed the smallest effect this design could detect at the 5% level, using only data from before 12 April 2023: about <strong>${w.H1_0_to_2.mde_placebo_5pct_bp} bp</strong> for H1 and <strong>${w.H2_0_to_9.mde_placebo_5pct_bp} bp</strong> for H2. Ecuador's spread is volatile (typical daily surprise: ${mde.residual_sd_bp} bp), so only large effects can be told apart from noise. The H1 estimate is just below its threshold, which is why we call the evidence weak.</p>`;
      const RLAB = {
        R1_day0_28Apr: "Day 0 moved to 28 April (Ministry confirmation)",
        R2a_est60: "Shorter estimation window (60 days)",
        R2b_est250: "Longer estimation window (250 days)",
        R3_EM_only: "Benchmark only (no oil or U.S. rates)",
        R4_add_VIX: "Add VIX (global risk appetite)",
        R5_excl_Mar2023: "Exclude March 2023 (banking turmoil)",
      };
      const cell = (x) => (x ? `${bp(x.cac_bp)} <span class="meta">(p = ${x.placebo_p.toFixed(2)})</span>` : "—");
      const fp = es.robustness.find((r) => r["share_p_below_0.05"] !== undefined);
      document.getElementById("robustness").innerHTML =
        tableHTML(
          [
            { label: "Check", html: (r) => esc(RLAB[r.id] || r.id) },
            { label: "Leak test", html: (r) => cell(r.windows.pretrend) },
            { label: "H1 (0 to +2)", html: (r) => cell(r.windows.H1) },
            { label: "H2 (0 to +9)", html: (r) => cell(r.windows.H2) },
          ],
          es.robustness.filter((r) => r.windows)
        ) +
        (fp ? `<p class="meta">False-positive check: on ${fp.n_dates} random 2022 dates with no swap news, ${Math.round(fp["share_p_below_0.05"] * 100)}% gave p &lt; 0.05, in line with the 5% expected by chance.</p>` : "") +
        (es.not_run || []).map((r) => `<p class="meta">Not run: ${esc(r.id.replace(/^R\d+_/, "").replace(/_/g, " "))}. ${esc(r.reason)}.</p>`).join("");
      document.getElementById("caveats").innerHTML = es.caveats.map((c) => `<li>${esc(c)}</li>`).join("");

      // Figure 4: descriptive peer comparison (H3)
      const hr = h3.rows;
      makeFigure(document.getElementById("h3-fig"), {
        number: 4,
        title: "Ecuador and peers, monthly average spreads, 2021–2024",
        subtitle: "Basis points. Descriptive only: this chart does not estimate the swap's effect. Dashed line: April 2023.",
        source: `BCRP daily EMBIG spreads (Ecuador, Colombia, EM and Latin America composites), monthly averages by the author (<a href="${esc(h3.meta.sources[0].url)}" rel="noopener">link</a>)`,
        asOf: h3.meta.as_of,
        chart: {
          type: "line",
          data: { labels: hr.map((r) => r.month), datasets: [
            lineDS("Ecuador", hr.map((r) => r.ECU), COLORS.s1),
            lineDS("Colombia", hr.map((r) => r.COL), COLORS.s2),
            lineDS("EM composite", hr.map((r) => r.EM), COLORS.s3),
            lineDS("Latin America composite", hr.map((r) => r.LATAM), COLORS.s4),
          ]},
          options: {
            scales: { x: axis("", { grid: { display: false }, ticks: { maxTicksLimit: window.innerWidth < 600 ? 4 : 8, maxRotation: 0 } }), y: axis("Spread (bp)", { beginAtZero: true }) },
            plugins: { markers: { lines: [{ x: "2023-04", label: "Swap" }] } },
          },
        },
        table: { columns: [{ key: "month", label: "Month" }, { key: "ECU", label: "Ecuador", num: true }, { key: "COL", label: "Colombia", num: true }, { key: "EM", label: "EM", num: true }, { key: "LATAM", label: "LatAm", num: true }], rows: hr },
      });

      document.getElementById("events-table").innerHTML = tableHTML(
        [
          { label: "Date", html: (r) => (r.date ? esc(r.date) : PENDING) },
          { label: "Event", key: "description" },
          { label: "Type", key: "type" },
          { label: "Source", html: (r) => (r.source ? esc(r.source) : PENDING) },
        ],
        events.events
      );
    } catch (e) { showError(el, e); }
  },

  /* ---------- Swap Comparison ---------- */
  async swaps() {
    const el = document.getElementById("swaps-table");
    const cards = document.getElementById("swap-cards");
    try {
      const data = await loadJSON("data/swaps.json");
      el.innerHTML = tableHTML(
        [
          { label: "Country", html: (r) => `<a href="deal.html?id=${encodeURIComponent(r.id)}">${esc(r.country)}</a>` },
          { label: "Year", html: (r) => factValue(r.year_announced) + " " + verifiedBadge(r.year_announced) },
          { label: "Debt retired (face)", html: (r) => factValue(r.debt_retired_face_value) },
          { label: "New debt issued", html: (r) => factValue(r.new_debt_issued) },
          { label: "Conservation resources", html: (r) => factValue(r.conservation_commitment_total) },
          { label: "Credit enhancement", html: (r) => factValue(r.credit_enhancement) },
        ],
        data.swaps
      );
      cards.innerHTML = data.swaps.map((s) => `
        <a class="card" href="deal.html?id=${encodeURIComponent(s.id)}">
          ${s.is_primary_case ? '<span class="badge">Main case study</span>' : '<span class="badge warn">Terms not yet sourced</span>'}
          <h3>${esc(s.country)}</h3>
          <p class="meta">${esc(s.deal_name)}</p>
          <p>${esc(s.target_ecosystem.value || "")}</p>
          <span class="more">Deal profile →</span>
        </a>`).join("");
    } catch (e) { showError(el, e); }
  },

  /* ---------- One deal (deal.html?id=...) ---------- */
  async deal() {
    const el = document.getElementById("deal");
    try {
      const id = new URLSearchParams(location.search).get("id") || "ecuador-galapagos-2023";
      const data = await loadJSON("data/swaps.json");
      const s = data.swaps.find((x) => x.id === id);
      if (!s) {
        el.innerHTML = `<h1>Deal not found</h1><p>No swap has the id "${esc(id)}". <a href="swaps.html">Back to the comparison</a>.</p>`;
        return;
      }
      const isEcu = s.id === "ecuador-galapagos-2023";
      document.title = `${s.country}: ${s.deal_name} · ${SITE.name}`;
      const rows = [
        ["Year", s.year_announced],
        ["Financial close", s.closing_date],
        ["Debt retired (face value)", s.debt_retired_face_value],
        [isEcu ? "Average discount on repurchase" : "Price paid to retire debt", s.debt_purchase_price],
        ["New debt issued", s.new_debt_issued],
        ...(s.bond_coupon ? [["Coupon paid to bond investors", s.bond_coupon], ["Interest rate on Ecuador's loan", s.loan_cost], ["All-in cost to Ecuador (incl. fees)", s.loan_cost_all_in]] : []),
        ["Total conservation resources", s.conservation_commitment_total],
        ["Term (years)", s.commitment_period],
        ["Credit enhancement", s.credit_enhancement],
        ["Conservation vehicle", s.conservation_vehicle],
        ["Target ecosystem", s.target_ecosystem],
      ];
      const notes = rows.filter((r) => r[1] && r[1].note && r[1].value !== null).map((r) => `<li><em>${esc(r[0])}:</em> ${esc(r[1].note)}</li>`).join("");
      el.innerHTML = `
        <p class="meta"><a href="swaps.html">← All swaps</a></p>
        <div class="badges">${isEcu ? '<span class="badge">Main case study</span><span class="badge ok">Terms sourced</span>' : '<span class="badge warn">Terms not yet sourced</span>'}</div>
        <h1>${esc(s.country)}: ${esc(s.deal_name)}</h1>
        <p class="lead">${isEcu
          ? "Ecuador bought back about US$1.6 billion of its own bonds at a deep discount, financed by a smaller, insured loan, and committed to fund marine conservation in the Galápagos over the loan's 18.5-year life. Every term below is cited to a document and page."
          : "This profile will record the deal's terms as published in primary sources. Fields stay marked \"Not yet sourced\" until a document is cited."}</p>

        <h2>Key terms</h2>
        ${tableHTML(
          [
            { label: "Term", html: (r) => esc(r[0]) },
            { label: "Value", html: (r) => factValue(r[1]) },
            { label: "Status", html: (r) => verifiedBadge(r[1]) },
            { label: "Source", html: (r) => sourceCell(r[1]) },
            { label: "As of", html: (r) => esc((r[1] && r[1].as_of) || "") },
          ],
          rows
        )}
        ${notes ? `<h3>Notes on the figures</h3><ul class="meta">${notes}</ul>` : ""}
        ${isEcu ? `
        <h2>Outcomes so far</h2>
        <div class="grid two">
          <a class="card" href="analysis.html"><h3>Borrowing costs</h3><p>Weak evidence that Ecuador's spread fell more than predicted when the deal became public. A larger fall through settlement may partly reflect the tender offer itself.</p><span class="more">See the analysis →</span></a>
          <a class="card" href="tracker.html"><h3>Conservation funding</h3><p>As of 31 May 2025, the Galápagos Life Fund reported US$2.4 million disbursed. No newer disbursement figure has been published.</p><span class="more">See the tracker →</span></a>
        </div>
        <h2>All sourced terms</h2>
        <p class="prose">The full dataset behind this profile: <span id="n-terms"></span> terms, each with the exact quote from its source.</p>
        <div id="all-terms"></div>` : ""}
        <h2>${isEcu ? "Sources still to consult" : "Primary sources to consult"}</h2>
        <ul>${s.sources_to_check.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
      `;
      if (isEcu) {
        const [terms, sources] = await Promise.all([loadJSON("data/galapagos_deal_terms.json"), loadJSON("data/sources.json")]);
        const S = Object.fromEntries(sources.records.map((r) => [r.source_id, r]));
        document.getElementById("n-terms").textContent = terms.records.length;
        document.getElementById("all-terms").innerHTML = tableHTML(
          [
            { key: "term_id", label: "ID" },
            { key: "item", label: "Term" },
            { label: "Value", html: (r) => (r.value === null || r.value === "" ? "" : Number(r.value).toLocaleString("en-US")) + ` <span class="meta">${esc(r.unit)}</span>` },
            { label: "Quote", html: (r) => `<span class="meta">“${esc(r.source_quote)}”</span>` },
            { label: "Source", html: (r) => (S[r.source_id] ? `<a href="${esc(S[r.source_id].url)}" rel="noopener">${esc(r.source_id)}</a>` : esc(r.source_id)) + `, ${esc(r.source_location)}` },
            { label: "Status", html: (r) => statusBadge(r.status) },
          ],
          terms.records
        );
      }
    } catch (e) { showError(el, e); }
  },

  /* ---------- Map ---------- */
  async map() {
    const el = document.getElementById("map");
    try {
      const data = await loadJSON("data/swaps.json");
      if (typeof L === "undefined") throw new Error("The map library did not load");
      const map = L.map("map", { scrollWheelZoom: false }).setView([10, -40], 2);
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 8,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      }).addTo(map);
      data.swaps.forEach((s) => {
        L.circleMarker([s.map_point.lat, s.map_point.lon], {
          radius: s.is_primary_case ? 10 : 7, color: "#ffffff", weight: 2,
          fillColor: s.is_primary_case ? COLORS.s2 : COLORS.s1, fillOpacity: 0.95,
        })
          .addTo(map)
          .bindPopup(`<strong>${esc(s.country)}</strong><br>${esc(s.deal_name)}<br><a href="deal.html?id=${encodeURIComponent(s.id)}">Deal profile →</a>`);
      });
    } catch (e) { showError(el, e); }
  },

  /* ---------- Data ---------- */
  async data() {
    const el = document.getElementById("dictionary");
    try {
      const [dic, sources] = await Promise.all([loadJSON("data/dictionary.json"), loadJSON("data/sources.json")]);
      document.getElementById("sources-list").innerHTML = tableHTML(
        [
          { key: "source_id", label: "ID" },
          { label: "Document", html: (r) => `<a href="${esc(r.url)}" rel="noopener">${esc(r.title)}</a><br><span class="meta">${esc(r.publisher)}</span>` },
          { key: "published", label: "Published" },
          { key: "tier", label: "Tier" },
          { key: "accessed", label: "Accessed" },
        ],
        sources.records
      );
      const conv = Object.entries(dic.conventions).map(([k, v]) => `<li><strong>${esc(k)}:</strong> ${esc(v)}</li>`).join("");
      const sets = Object.entries(dic.datasets).map(([name, d]) => `
        <h3 id="dict-${esc(name)}">${esc(name)}</h3>
        <p class="meta">Download: <a href="${esc(d.file)}">JSON</a>${d.csv ? ` · <a href="${esc(d.csv)}">CSV</a>` : ""}</p>
        ${tableHTML(
          [{ label: "Field", html: (r) => `<code>${esc(r.name)}</code>` }, { label: "Type", key: "type" }, { label: "Description", key: "description" }],
          d.fields
        )}`).join("");
      el.innerHTML = `<h3>Conventions</h3><ul>${conv}</ul>${sets}<p class="meta">Dictionary as of ${esc(dic.as_of)}.</p>`;
    } catch (e) { showError(el, e); }
  },

  /* ---------- Changelog ---------- */
  async changelog() {
    const el = document.getElementById("log");
    try {
      const log = await loadJSON("data/changelog.json");
      el.innerHTML = log.entries
        .map((e, i) => ({ ...e, i }))
        .sort((a, b) => b.date.localeCompare(a.date) || b.i - a.i)
        .map((e) => `<li><div class="date">${esc(e.date)} · <span class="badge ${e.type === "method" ? "warn" : e.type === "data" ? "ok" : "muted"}">${esc(e.type)}</span></div><h3>${esc(e.title)}</h3><p>${esc(e.detail)}</p></li>`)
        .join("");
    } catch (e) { showError(el, e); }
  },
};

document.addEventListener("DOMContentLoaded", () => {
  buildChrome();
  const run = pages[document.body.dataset.page];
  if (run) run();
});
