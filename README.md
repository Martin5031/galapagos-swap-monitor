# Galápagos Swap Monitor

An independent public finance research site on Ecuador's 2023 Galápagos debt-for-nature swap,
compared with swaps in Belize, Barbados, Gabon and El Salvador.

Plain HTML, CSS and JavaScript. Charts use Chart.js, the map uses Leaflet, and all data lives in `/data`.
No build step.

## Run it on your computer

The pages load data with `fetch()`, which browsers block for files opened straight from disk.
Start a tiny local web server from this folder instead:

```bash
cd galapagos-swap-monitor
python3 -m http.server 8000
```

Then open http://localhost:8000 in your browser.

## Folder map

```
index.html          Overview (hero, stats, Figure 1, research questions, roadmap)
tracker.html        RQ2: commitments vs disbursements
analysis.html       RQ1: spread event study
swaps.html          RQ3: comparison table and deal cards
deal.html           One template for every deal profile: deal.html?id=<swap id>
map.html            Leaflet map of the deals
methodology.html    Pre-registration (draft), design, sourcing rules, limitations
data.html           Downloads and the data dictionary
changelog.html      Dated changes, read from data/changelog.json
about.html          About the author

assets/css/style.css   All styling. Colors live in :root at the top.
assets/js/site.js      Navigation, footer, chart helper, and the code for each page.

data/*.json         What the site reads
data/csv/*.csv      The same data for spreadsheets and stats software
data/dictionary.json Field definitions (rendered on data.html)
```

## Updating the data

The site's numbers are built from the project's research datasets by one script:

```bash
python3 scripts/build_site_data.py research/galapagos-swap-dataset research/galapagos-spreads
```

It copies the sourced Galápagos deal terms, Life Fund records, sources, spreads and
event-study results into `data/`, fills the Ecuador record in `data/swaps.json`, and
rebuilds the CSVs. Edit the research datasets in `research/`, not the files in `data/`, then rerun.

New reports (Galápagos Life Fund, Ministry of Finance, IMF) are checked once a month following
[`research/REPORT_CHECK.md`](research/REPORT_CHECK.md). Any update arrives as a pull request
and goes live only when the author merges it.

## Automatic monthly update

`.github/workflows/monthly-update.yml` runs `scripts/update_market_data.py` at 12:00 UTC on the
1st of each month. It refreshes `data/spreads_latest.json` (the Overview chart only), adds a line
to the changelog, and commits. The event study's inputs (`data/spreads.json`) and results
(`data/results/`) are frozen and never change automatically. Galápagos Life Fund figures are
not automated: each new report needs a person to read it and cite the page.
Run it by hand any time from the repository's **Actions** tab → *Monthly market-data update* → *Run workflow*.

## How to add a sourced figure by hand (other swaps)

Every fact in `data/swaps.json` is a "fact object":

```json
"new_debt_issued": {
  "value": null,
  "unit": "USD millions",
  "source": null,
  "as_of": null,
  "verified": false
}
```

Fill in `value`, `source` (document name and page, or URL) and `as_of` (YYYY-MM-DD).
Set `verified` to `true` only after a second check against the source.
Then add a line to `data/changelog.json` and regenerate the CSV.

## Publish on GitHub Pages (about 10 minutes)

1. Sign in at github.com and click **New repository**. Name it `galapagos-swap-monitor`, set it to **Public** (free GitHub Pages needs a public repository), and click **Create repository**.
2. On the new repository's page, click **uploading an existing file**. Drag in everything *inside* this folder (index.html, the `assets`, `data` and `scripts` folders, and so on), not the folder itself. Click **Commit changes**.
3. Go to **Settings → Pages**. Under "Build and deployment", choose **Deploy from a branch**, branch **main**, folder **/ (root)**, and click **Save**.
4. Wait two to five minutes, then open `https://<your-username>.github.io/galapagos-swap-monitor/`.
5. Put that repository URL in `SITE.repoUrl` at the top of `assets/js/site.js` so the footer links to the code.

The empty `.nojekyll` file tells GitHub Pages to serve the files as they are.
