// Cloudflare Pages Function: GET /api/nav-latest
//
// AMFI's latest SIF NAV for every scheme, fetched AT THE EDGE and cached for 15 minutes, as
//   {ok, fetched, latest: {"SIF-120": ["2026-12-14", 10.888], ...}}
//
// WHY: the committed nav_data.json only moves when a GitHub Actions run commits, and GitHub's
// scheduler is best-effort — in Dec 2026 it went 15+ hours without starting a single scheduled
// run, so the site showed Friday's returns all of Monday evening. The dashboard loads
// nav_data.json (full history) and then pins these points on top, so a NAV AMFI has published
// reaches the page within ~15 minutes with no build, no commit and no dependency on GitHub.
//
// One upstream request per 15 minutes per edge location, ~60 KB — far below anything AMFI
// rate-limits (the 429s came from 150 per-scheme history pulls). If AMFI is down or blocks the
// edge, this returns ok:false and the page simply keeps the committed data.

const SRC = "https://www.amfiindia.com/api/sif-latest-nav";
const TTL = 900; // seconds
const MON = { Jan: 1, Feb: 2, Mar: 3, Apr: 4, May: 5, Jun: 6, Jul: 7, Aug: 8, Sep: 9, Oct: 10, Nov: 11, Dec: 12 };

function iso(s) {
  s = String(s || "").trim();
  if (/^\d{4}-\d{2}-\d{2}/.test(s)) return s.slice(0, 10);
  const m = s.match(/^(\d{1,2})-([A-Za-z]{3})-(\d{4})$/);
  if (!m) return null;
  const mo = MON[m[2][0].toUpperCase() + m[2].slice(1).toLowerCase()];
  return mo ? `${m[3]}-${String(mo).padStart(2, "0")}-${m[1].padStart(2, "0")}` : null;
}

function out(obj, status, maxAge) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": maxAge ? `public, max-age=${maxAge}` : "no-store",
      "Access-Control-Allow-Origin": "*",
    },
  });
}

export async function onRequestGet({ request, waitUntil }) {
  const debug = new URL(request.url).searchParams.has("debug");
  const cache = caches.default;
  const key = new Request(new URL("/api/nav-latest", request.url).toString());
  if (!debug) {
    const hit = await cache.match(key);
    if (hit) return hit;
  }

  let j;
  try {
    const r = await fetch(SRC, {
      headers: {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
        Accept: "application/json, text/plain, */*",
        Referer: "https://www.amfiindia.com/sif/latest-nav",
      },
      signal: AbortSignal.timeout(8000),
    });
    if (!r.ok) return out({ ok: false, error: `AMFI HTTP ${r.status}` }, 502);
    j = await r.json();
  } catch (e) {
    return out({ ok: false, error: String(e && e.message || e) }, 502);
  }

  const latest = {};
  for (const top of j.data || [])
    for (const cat of top.categories || [])
      for (const grp of cat.groups || [])
        for (const sc of grp.schemes || []) {
          const d = iso(sc.Date), nav = Number(sc.NetAssetValue);
          if (sc.Sd_Id && d && isFinite(nav) && nav > 0) latest[sc.Sd_Id] = [d, nav];
        }

  const n = Object.keys(latest).length;
  if (!n) return out({ ok: false, error: "AMFI returned no schemes" }, 502);
  const resp = out({ ok: true, fetched: new Date().toISOString(), count: n, latest }, 200, TTL);
  if (!debug && waitUntil) waitUntil(cache.put(key, resp.clone()));
  return resp;
}
