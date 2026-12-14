# Monthly report check

Market data (bond spreads, oil, Treasury yields, VIX) refreshes itself through
`.github/workflows/monthly-update.yml`. Reports cannot: someone has to read each new
document, find the figure, and cite the page. This file is the procedure for that
monthly reading, whether a scheduled Claude task or the author does it.

**The rule that matters most: a report-based update never goes live on its own.**
It arrives as a pull request. The author reads it and merges it, or doesn't.

## What to check

The list of places to look is in [`watchlist.json`](watchlist.json). For each one:

1. Open the page and look for anything published since the date in `last_known`.
2. Note what was checked and what was found, including "nothing new" and
   "could not open the page" (say why). Never guess what a page says.

## What counts as an update

Only figures that answer one of the project's questions:

- **Tracker (RQ2):** Galápagos Life Fund money received, committed (approved) and
  disbursed (paid out), with the reporting date.
- **Deal terms:** anything that confirms, corrects or resolves a term in
  `galapagos-swap-dataset/scripts/build_dataset.py`, especially the open gaps listed
  in `galapagos-swap-dataset/README.md` (bond offering circular, purchase prices per
  bond series, the annual payment schedule, IMF treatment of the debt stock).
- **Context:** IMF programme reviews or Article IV reports on Ecuador, and new
  debt-for-nature swaps elsewhere, as candidate sources (not figures) for the
  comparison pages.

## How to add a figure

1. Edit `galapagos-swap-dataset/scripts/build_dataset.py`, the single source of truth:
   - add the document to `SOURCES` with the next `S##` id, its URL and publication date;
   - add the figure as a new `F##` (Life Fund flow) or `T##` (deal term) record with the
     page or section, a short exact quote, the "as of" date the document gives, and a
     status from the dataset's vocabulary (`confirmed`, `reported`, `conflicting`,
     `needs_verification`, `inferred`). Never overwrite an old record: if a new source
     disagrees, add the new record and mark both `conflicting`.
2. Rebuild the dataset, then the site data:
   ```bash
   python3 research/galapagos-swap-dataset/scripts/build_dataset.py
   python3 scripts/build_site_data.py research/galapagos-swap-dataset research/galapagos-spreads
   ```
3. If the figure is a new tracker date, add a snapshot in section 3b of
   `scripts/build_site_data.py`, naming the exact `F##` records it uses.
4. Add one entry to `data/changelog.json`: today's date, type `data`, what was added and
   from which document.
5. Open a pull request for the author to review. Its description lists every new figure
   with its quote, page and link, plus the full checked / not-checked list.

## What must never happen

- No invented, estimated or rounded-from-memory numbers. If a figure is unclear,
  leave it out and say so in the pull request.
- No change to the event-study data or results (`galapagos-spreads/`, `data/results/`).
  They are frozen to the pre-registered plan. A reason to revisit them goes in the pull
  request description as a question for the author.
- No merge into `main` by anyone but the author.
