# SIF Statistics — handover / session notes

Living notes so any new session can pick up fast. Pairs with `README.md` (user-facing docs).

## What this is
**Brand: SIFintel** (target domain **sifintel.com**, .com available as of naming). A public terminal
for India's **Specialized Investment Funds (SIFs)**: live NAV-based risk/return metrics **plus** the
fund-house monthly **portfolio disclosures** (holdings, allocation, long/short, strategy, fund
managers). Differentiator = "intel": decode each fund's *strategy* from holdings/derivatives, not just
show numbers. Product/monetization strategy lives in **`BUSINESS_PLAN.md`**.

**Live on sifintel.com (Cloudflare Pages — recommended).** Domain bought at BigRock (2026-08).
`index.html` is at the repo root, so hosting needs **no build step**. Steps:
1. Cloudflare (free) → Add Site `sifintel.com` → copy the 2 Cloudflare nameservers.
2. BigRock → domain → Nameservers → replace with Cloudflare's (propagation mins–hours).
3. Cloudflare → Workers & Pages → Create → Pages → Connect to Git → repo `SIF_Statistics`,
   branch `main`. Build: **preset None, build command empty, output dir `/`**. Deploy.
4. Pages project → Custom domains → add `www.sifintel.com` + `sifintel.com`; redirect apex → www
   (www is canonical). SSL is automatic.
Then: trim this workflow to **data-refresh-only** (Cloudflare auto-deploys on each data commit —
free tier 500 builds/mo, we're well under), and **disable the old GitHub Pages site** so there's one
canonical home. Canonical/OG already point to www.sifintel.com. (Interim option: GitHub Pages custom
domain via a `CNAME` file + 4 A records 185.199.108–111.153 — skip if going Cloudflare.)

**Coverage: 90 / 111 scheme codes have disclosed holdings.** Remaining gaps are genuine: qsif
Sector Rotation, DynaSIF Ex-Top (old `.xls`, only 2 of 3 sheets parse), Altiva Ex-Top, and the
newest funds not yet disclosed (Summit/Invesco, Infinity/Kotak, Prism/Jio — first bi-monthly not due).

- **Live:** https://www.sifintel.com (Cloudflare Pages). GitHub Pages must stay **disabled** — it
  published a second copy at the GitHub account's own `github.io` address.
- **Ownership:** all public references to the owner are *CEO, Lume Software Private Limited*
  (`ceo@lumesoftai.com`). Do not add personal names, personal accounts or local paths to any
  file — this repo's root is what Cloudflare serves, and `functions/_middleware.js` (404s `.md`,
  `.py`, `db/`, `content/`, `.github/` …) is the only thing keeping working files private.
- `sif-dashboard/` is its **own git root** inside a local working folder; any unrelated sibling
  folders there are not part of this repo.

## Architecture
| File | Role |
|---|---|
| `fetch_amfi_sif.py` | NAV fetcher (Python **stdlib only**). AMFI JSON APIs → `nav_data.json`. Also `--serve` for local dev. |
| `fetch_sif_portfolios.py` | Portfolio fetcher (needs `requirements.txt`: openpyxl, pdfplumber). Registry-driven. → `portfolios/`. |
| `index.html` | Single-file dashboard / homepage (served at `/`). Metrics block is unit-tested (`==METRICS==` markers → run under node). |
| `portfolios/registry.json` | Per-AMC disclosure sources + brand/parent/managers/strategy/presentation. **Hand-maintained.** |
| `portfolios/index.json` | Generated: scheme-code → periods; AMC metadata block (with `nav_sif`). |
| `portfolios/raw/<amc>/<period>/…` | Original Excel/zip saved verbatim (committed). |
| `portfolios/data/<period>/<amc>__<fund>.json` | Normalised holdings (committed). |
| `.github/workflows/refresh-and-deploy.yml` | Daily NAV + monthly portfolio refresh → commits data back → deploys Pages. |
| `.github/workflows/nav-quick.yml` | **Hourly** (:17) latest-NAV check; full history pull + commit only when a NAV changed. Added 2026-12 because GitHub was starting the fixed-time crons 9-11h late, so the site showed yesterday's returns all evening. Shares the `data-refresh` concurrency group with the main workflow. |
| `functions/api/nav-latest.js` | **Edge** proxy of AMFI `sif-latest-nav` (15-min cache). `index.html` pins these onto `nav_data.json` after load — the page stays current even when GitHub's scheduler stalls (went 15h+ without a run, Dec 2026). A point is pinned only if no weekday is missing before it, else the fund keeps its committed date + ◷ marker. |
| `db/schema.sql` | **D1 schema** for accounts + newsletters. Apply once with wrangler; bind as `DB`. |
| `functions/_lib/*.js` | Shared edge modules (session/HMAC, SQL, Resend, digest builder). No handler export ⇒ no route. |
| `functions/api/auth/*`, `account.js`, `unsubscribe.js` | Magic-link sign-in, preferences, opt-out. |
| `functions/api/cron/send.js` | The newsletter sender. Idempotent, resumable, daily-capped. |
| `build_accounts.py` | Generates `/subscribe`, `/account`, `/auth`, `/unsubscribe` (root-level, committed). |
| `newsletter_note.py` | Writes `newsletter_note.json` — the editor's note leading the next SIF Weekly. |
| `.github/workflows/newsletter.yml` | Clock only: POSTs `/api/cron/send`. All logic lives at the edge. |

### Portfolio pipeline design
- **Discovery methods** (registry `discovery.method`): `http_listing` (regex a page for the file URL),
  `template` (build candidate month-end URLs from a strftime-ish template, keep the 200s), `manual`
  (pinned `{period,as_of,url}` list — for WAF/SPA/API-only sites).
- **Adapter** `sebi_xlsx`: parses the SEBI-standard monthly-portfolio layout every AMC uses; also
  unpacks a **zip-of-xlsx** bundle (ICICI). Tolerant of header variants (`% to Net Assets` /
  `% to AUM`, `Market Value (Rs. Lakhs)`, double-spaces). Reads the statement date from the sheet.
- **Scheme mapping** by **strategy token** (`hybrid` / `equitylong` / `extop` / `alloc` / `sector`) —
  robust to the wildly inconsistent fund-name lines. One disclosed fund fans out to its Direct/Regular
  × Growth/IDCW scheme codes.
- **Metadata**: AMC-level `managers/strategy/presentation`, with per-strategy `funds` overrides for
  multi-fund AMCs (dynasif, isif, arudha, titanium). Attached to each fund JSON at parse time.

## AMC coverage (as of 2026-08-01, 17 funds → 70/111 scheme codes)
Disclosed & wired (fetch works over plain HTTP unless noted):
apex, titanium(2), dynasif(2), arudha(2), **isif(4, zip)**, diviniti, magnum, arthaya, sapphire,
platinum(template), redhex(template), wsif(2).

Not disclosed yet (funds too new — registered with empty `discovery.files`, re-check dates in the
registry `_note`): **quant/qsif** (~Sep 2026), **summit/invesco**, **infinity/kotak**, **prism/jio**
(~10 Aug 2026). When they publish: add the URL/pattern, run `python fetch_sif_portfolios.py --amc <k>`,
and fill managers/strategy/presentation.

**WAF caveat:** several sites (Arudha F5, iSIF/Edelweiss Akamai, Franklin SPA, Kotak Radware) block
plain `curl`. They currently work from this dev machine but **may fail from the GitHub Actions runner**.
If a monthly CI run can't fetch them, the pinned `manual` URL + `--file` drop still work, or move those
to a browser-based fetch (see deferred). The workflow's portfolio step is best-effort (won't block deploy).

## Frontend features added this session
- New trailing-return columns: **2M, 3M, 6M, YTD, FYTD** (Indian FY, 1-Apr). In `periodReturns`.
- **Hover tooltips** (plain-English) on every metric header via the `HELP` map (`ⓘ` marker + `title`).
- **Dark-theme readability**: brighter ink, theme-aware color-band tints (`TINT_DARK`), re-render on toggle.
- **Row display**: brand + **parent AMC** (`amcMetaFor` via `index.amcs[*].nav_sif`) + `▣` badge when a
  portfolio exists.
- **Portfolio panel**: strategy + fund managers + presentation link; allocation now uses `cash_other`.
- **Mobile**: `@media (max-width:640px)` — sticky first column, compact spacing, static footer, bigger
  tap targets. (Couldn't emulate <640px in the test browser; rule verified parsed.)

## Content & video engine (2026-08)
- `make_video_ideas.py` → reads live NAV/holdings/benchmark data, ranks it (biggest movers, best
  down-capture, top Sharpe, calmest, new disclosures, market context) and writes
  `content/video/ideas/<date>.md` — real, timely short-form video briefs. Run weekly.
- `content/video/VIDEO_PIPELINE.md` — full produce→publish runbook (Higgsfield → edit → captions →
  brand → YouTube/IG/LinkedIn). Reusable style kit + 3 scripts in `content/video/intro-sif-scripts.md`.
- `brand/video/endcard.svg` + `watermark.svg` — video brand assets (export to PNG/MP4 for the editor).
- `publish/` — `youtube_upload.py` (YouTube Data API, needs OAuth `client_secret.json` — git-ignored),
  `metadata.template.json`, and `README.md` (IG Reels Graph API + LinkedIn + scheduler runbook).
- **Next (user sequence):** redesign the site into one page combining **data + articles + videos +
  resources** using Claude Design. Then the cleanup (trim workflow to data-only, disable old GH Pages,
  export OG PNG).

## DONE since first handover
- **Up/Down capture vs NIFTY 50** — `fetch_benchmark.py` (stdlib, Yahoo `^NSEI`) → `benchmark_data.json`;
  `SIFMetrics.captureRatios(windowedSeries, benchByDate)` in the tested metrics block; two columns
  (Up Cap %, Dn Cap %) with tooltips; Dn Cap tinted green when low/negative. Workflow fetches it daily.
- **Compare chart** — checkbox on each row + a *Compare (n)* button opens a modal overlaying the ticked
  funds' NAVs (rebased to 100) vs NIFTY 50, with a metrics table. Vanilla SVG.
- **Altiva (Edelweiss)** added — it was missing from the registry (not old, just omitted). Akamai blocks
  curl, so its file was fetched via the browser (same-origin Blob download) and parsed with `--file`.
  Only Oct-2025 Hybrid is disclosed; manager left blank (only an unreliable aggregator name found —
  needs primary-source confirmation).
- **Mobile redesign** — control panel collapses behind a *☰ Filters* toggle (default collapsed on
  ≤820px via `header.collapsed`); table defaults to a **curated column set** (`MOBILE_HIDE` + `.mhide`,
  toggled by `#allcols` → `body.allcols`); first column pinned; pinch-zoom enabled; denser, polished.
- **Chart axes** — shared `axisSVG`/`niceTicks` helpers give NAV / underwater / compare charts labelled
  X (time) and Y (NAV ₹ / Drawdown % / rebased-NAV) axes with gridlines.
- Note: rows whose nav `sif` is already a full AMC name (Kotak/Mirae/Jio/HSBC/Franklin/Invesco) show a
  slightly redundant brand+parent (e.g. "Kotak Mahindra Mutual Fund" / "Kotak Mahindra"). Cosmetic;
  could special-case later. The SIF-branded ones (Apex SIF / Aditya Birla) read perfectly.

## Accounts & newsletters (2026-09) — SEE `NEWSLETTER.md`

Logins + two free newsletters. **`NEWSLETTER.md` is the runbook** (setup, secrets, gotchas);
this is only the orientation.

- **Auth is magic-link only.** No password column exists anywhere. The emailed link points at
  `/auth` (a static page) and redemption happens on a **POST** — mail scanners prefetch every URL
  in an incoming email, and a GET-redeemed link would be burned before the human clicked it.
  Do not "simplify" this back to a GET.
- **Sessions are HMAC-signed cookies**, not a table — zero D1 reads per request, at the cost of
  not being individually revocable inside 30 days.
- **Unsubscribe tokens are stateless HMACs** with an `unsub:` domain separator, so a link in a
  two-year-old email still works and one-click (RFC 8058) succeeds without a session. Rotating
  `SESSION_SECRET` invalidates every unsubscribe link ever sent.
- **The sender is the careful part.** `sends(user_id, edition)` composite PK ⇒ idempotent
  (re-running sends nothing twice) and resumable (each call takes the next unsent slice). Capped
  by `RESEND_DAILY_CAP` (Resend free = 100/day — the binding constraint until you upgrade).
- **Editions build once per run, not per recipient** — only the unsubscribe URL differs. That is
  what keeps Worker CPU flat as the list grows.
- **Content comes from the site's own JSON**, so there is no second content store to keep in
  sync: SIF Weekly from `nav_data.json`/`benchmark_data.json`/`nfo_data.json`/`portfolios/index.json`,
  Morning Brief from the `/api/news` edge aggregator (falling back to `news_data.json`).

**Fund dedupe (`functions/_lib/digest.js`) — the subtle bit.** 121 scheme codes are ~33 funds.
AMFI naming is wildly inconsistent (`- Direct Growth`, `- Growth Option - Direct Plan`,
`-RegularPlan`, `Fund-Direct Growth`, plan omitted entirely, plus Annual/Monthly/Quarterly IDCW
variants), so anything that splits on a separator gets it wrong somewhere. Instead the plan/option
vocabulary is deleted wherever it appears and what remains is the key, then groups are
union-merged by `portfolios/index.json` scheme→fund — which also repairs AMC typos (qsif ships
both "Actice" and "Active Asset Allocator"). Verified: 33 groups, all single-fund-house, max NAV
spread 5.9%.

**Tested offline** (no D1/Resend needed) — recreate these if you touch the logic:
- both editions rendered from the real repo data, with assertions on placeholders/undefined/NaN
- 21 session-crypto tests (tamper, wrong secret, expiry, domain separation)
- 21 SQL tests against SQLite (D1 *is* SQLite): idempotency, resume, weekend filtering,
  failed-send retry, daily cap

**Not built, deliberately:** payments, bounce handling, admin UI, per-user personalisation.
API keys are still the hand-edited `API_KEYS` env var.

## Deferred / next session (with design notes)
1. **CI robustness / auto-discovery**: for WAF AMCs, add a headless-browser fetch (Playwright) step, or a
   per-AMC API call (SBI POST `ajaxcall/CMS/GetSIFSchemePortfolioSheets`, Union OData
   `/api/downloads/documents`, Invesco Sitefinity OData `/api/default/documents`). Also **auto-detect new
   funds**: the fetcher already enumerates schemes from `nav_data.json`, so new SIFs appear automatically
   in the table; extend discovery to log/attempt any registry AMC whose `files` are empty each run.
4. **Presentations → auto-strategy**: strategies are currently curated from each fund's
   presentation/ISID (see registry + `presentation` links). Could auto-summarise the PDF, but curated
   text is more reliable; keep curating as new funds launch.

## How to run / common tasks
```bash
# NAV (stdlib only)
python fetch_amfi_sif.py --from 2025-10-01 --to $(date +%F)
python fetch_amfi_sif.py --serve                # http://127.0.0.1:8765/

# Portfolios
pip install -r requirements.txt
python fetch_sif_portfolios.py                  # all AMCs, latest disclosed period
python fetch_sif_portfolios.py --amc redhex --period 2026-06
python fetch_sif_portfolios.py --file mine.xlsx --amc <k> --period 2026-06   # manual drop
python fetch_sif_portfolios.py --list

# Metrics unit test (extract ==METRICS== block, run under node) — see prior session for the snippet.
```
**Add an AMC:** one entry in `registry.json` (site + discovery + nav_sif + managers/strategy). If the
file layout is new, add an adapter in `fetch_sif_portfolios.py` (`ADAPTERS`/`DISCOVERERS`).

## Gotchas
- Don't name a Python scratch file `inspect.py` (shadows stdlib, breaks openpyxl).
- Manual URLs with spaces are fine — `http_get` percent-encodes.
- WSIF/others without a date in the filename: period comes from the **sheet's** "as on" date; raw may
  land under a `raw/<amc>/unknown/` folder (cosmetic).
- `index.html` IS the homepage (committed, served at `/`). Hosting is now host-agnostic (no build
  step): GitHub Pages or Cloudflare Pages both serve `/` → `index.html`. See "Custom domain" below.

## Strategy attribution product (2026-12)
- Leased, single-tenant software for fund houses: they send trades, EOD positions and AUM; we map each
  trade to a strategy and attribute P&L daily/weekly/monthly (equity factors + Brinson, option Greeks,
  futures basis/roll, curve shift/twist/butterfly, costs) with improvement diagnostics.
- **Spec:** `content/product/strategy-attribution-spec.md` (internal; inputs, taxonomy, mapping cascade,
  formulas, diagnostics, architecture, build order). **Nothing is built yet** beyond the public-NAV
  returns split in `build_attribution.py`.
- **Page:** `/strategy-attribution`, built by `build_strategy_attribution.py` (edit `LEASE` for prices —
  "On request" now; the worked example is illustrative). Pilot requests arrive via `/api/contact`
  with subject "Strategy attribution: pilot request".
- Linked from `/services` (first card — `services.html` is generated by the gitignored
  `.build/build_site.py`; re-add the card there if you regenerate), a callout on `/attribution`,
  and the footer "For business" column.
