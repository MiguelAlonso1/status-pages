"""Build the two status pages from data.json and config.json.

    templates/all.html   -> dist/index.html  (all items, tabs and filters)
    templates/today.html -> dist/today.html  (today only)

Usage:  python build.py            (uses data.json + config.json, falls back to the sample/example files)
        python build.py --sample   (always uses data.sample.json + config.example.json)
"""
import base64, json, pathlib, sys

here = pathlib.Path(__file__).resolve().parent
sample = "--sample" in sys.argv


def pick(real, fallback):
    p = here / real
    return p if p.exists() and not sample else here / fallback


data_file, config_file = pick("data.json", "data.sample.json"), pick("config.json", "config.example.json")
data = json.loads(data_file.read_text(encoding="utf-8"))
cfg = json.loads(config_file.read_text(encoding="utf-8"))

ALLOWED = {"blocked", "waiting", "next", "in-progress", "planned", "done"}
bad = [i.get("title") for i in data["items"] if i.get("status") not in ALLOWED]
if bad:
    sys.exit(f"unknown status on: {bad}")
known = {a["key"] for a in cfg["apps"]}
missing = sorted({i["app"] for i in data["items"]} - known)
if missing:
    sys.exit(f"apps used in data but not listed in config apps: {missing}")


def data_uri(name, mime):
    f = here / name
    return f"data:{mime};base64," + base64.b64encode(f.read_bytes()).decode() if f.exists() else ""


avatar, icon = data_uri("me-avatar.jpg", "image/jpeg"), data_uri("me-icon.png", "image/png")
safe = lambda obj: json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")
esc = lambda s: str(s).replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")

out_dir = here / "dist"
out_dir.mkdir(exist_ok=True)
pages = (("all.html", "index.html", cfg["title"], cfg.get("searchAll", "")),
         ("today.html", "today.html", cfg.get("todayTitle", "Today"), cfg.get("searchToday", "")))
for src, out, title, search in pages:
    html = (here / "templates" / src).read_text(encoding="utf-8")
    for token, value in {
        "@@DATA@@": safe(data),
        "@@CONFIG@@": safe({"apps": cfg["apps"], "workItemUrl": cfg.get("workItemUrl", "#{id}")}),
        "@@TITLE@@": esc(title),
        "@@ORG@@": esc(cfg.get("org", "")),
        "@@SEARCH@@": esc(search),
        "@@ALL_URL@@": esc(cfg.get("allUrl", "index.html")),
        "@@TODAY_URL@@": esc(cfg.get("todayUrl", "today.html")),
        "@@AVATAR_IMG@@": f'<img src="{avatar}" alt="" width="40" height="40">' if avatar else "",
        "@@ICON_LINK@@": f'<link rel="icon" type="image/png" href="{icon}">' if icon else "",
    }.items():
        html = html.replace(token, value)
    if "@@" in html:
        sys.exit(f"{src}: a placeholder was not filled")
    (out_dir / out).write_text(html, encoding="utf-8")
print(f"dist/index.html + dist/today.html: {len(data['items'])} items, as of {data['asOf']} "
      f"({data_file.name}, {config_file.name})")
