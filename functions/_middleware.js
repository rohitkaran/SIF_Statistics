// Keeps the repository's internal files off the public site.
//
// Cloudflare Pages publishes this repo's root as-is (no build step), so without this every
// working file was downloadable: handover/README/business-plan notes, Python fetchers, the D1
// schema, GitHub workflows, outreach drafts. Those are for the team, not visitors, and some
// named the people and accounts behind the project. This answers 404 for them.
//
// _routes.json sends the known public pages and data files straight to static hosting, so this
// only runs for everything else — keeping it off the hot path and the Functions request quota.
// Anything new that isn't listed there still works; it just passes through here first.

const PRIVATE_DIRS = ["/.github/", "/.git/", "/db/", "/content/", "/monitor/", "/publish/",
                      "/functions/", "/__pycache__/", "/.scratch/", "/.build/"];
const PRIVATE_FILES = new Set(["/.gitignore", "/portfolios/registry.json", "/_headers", "/_routes.json"]);
const PRIVATE_EXT = /\.(md|py|pyc|sql|txt|yml|yaml|toml|lock|ini|cfg|sh|ps1|bat|log|flag)$/i;
const PUBLIC_EXCEPTIONS = new Set(["/robots.txt"]);

function isPrivate(path) {
  let p;
  try { p = decodeURIComponent(path); } catch { p = path; }
  p = p.replace(/\/{2,}/g, "/");
  if (PUBLIC_EXCEPTIONS.has(p)) return false;
  if (PRIVATE_FILES.has(p)) return true;
  if (PRIVATE_DIRS.some((d) => p.startsWith(d) || p + "/" === d)) return true;
  return PRIVATE_EXT.test(p);
}

export async function onRequest(context) {
  const { pathname } = new URL(context.request.url);
  if (!pathname.startsWith("/api/") && isPrivate(pathname)) {
    return new Response("Not found", {
      status: 404,
      headers: { "Content-Type": "text/plain; charset=utf-8", "X-Robots-Tag": "noindex", "Cache-Control": "no-store" },
    });
  }
  return context.next();
}
