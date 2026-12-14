# Research data and scripts

The site's numbers are built from these two folders. They are kept in the repository
so every figure can be traced back to a script and a cited document.

| Folder | What it holds |
|---|---|
| `galapagos-swap-dataset/` | Sourced deal terms (T##), Galápagos Life Fund flows (F##) and sources (S##). `scripts/build_dataset.py` is the single source of truth. |
| `galapagos-spreads/` | The frozen 2026-12-14 download of daily EMBIG spreads and FRED controls, the event-study script, and its results. Frozen to the pre-registered plan: do not re-run or edit. |
| `REPORT_CHECK.md` | The monthly procedure for checking new reports, and its rules. |
| `watchlist.json` | The places checked each month and the newest item already in the dataset. |

Rebuild the site data after editing the dataset:

```bash
python3 research/galapagos-swap-dataset/scripts/build_dataset.py
python3 scripts/build_site_data.py research/galapagos-swap-dataset research/galapagos-spreads
```
