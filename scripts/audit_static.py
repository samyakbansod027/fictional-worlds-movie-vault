from html.parser import HTMLParser
from pathlib import Path
import json
import re
import sys

ROOT = Path(".")
html_path = ROOT / "index.html"
manifest_path = ROOT / "manifest.webmanifest"
sw_path = ROOT / "sw.js"

for path in (html_path, manifest_path, sw_path, ROOT / "icon.svg"):
    if not path.is_file():
        raise SystemExit(f"FAIL: required app file missing: {path}")

html = html_path.read_text(encoding="utf-8")
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
sw = sw_path.read_text(encoding="utf-8")

class IdCollector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = []
    def handle_starttag(self, tag, attrs):
        value = dict(attrs).get("id")
        if value:
            self.ids.append(value)

parser = IdCollector()
parser.feed(html)
# HTMLParser treats script bodies as raw text, so include ids in generated dialog templates too.
all_ids = re.findall(r"\bid=[\"']([^\"']+)[\"']", html)
duplicates = sorted({value for value in all_ids if all_ids.count(value) > 1})
if duplicates:
    raise SystemExit("FAIL: duplicate HTML ids: " + ", ".join(duplicates))

literal_refs = set(re.findall(r'\$\(["\']([^"\']+)["\']\)', html))
missing_refs = sorted(literal_refs - set(all_ids))
if missing_refs:
    raise SystemExit("FAIL: JavaScript references missing element ids: " + ", ".join(missing_refs))

for key in ("name", "short_name", "start_url", "scope", "display", "icons"):
    if key not in manifest:
        raise SystemExit(f"FAIL: manifest missing {key}")
if manifest["display"] not in ("standalone", "fullscreen", "minimal-ui"):
    raise SystemExit("FAIL: unsupported PWA display mode")
if "addAll(CORE)" not in sw or "caches.match('./index.html')" not in sw:
    raise SystemExit("FAIL: service worker core/offline fallback check failed")

if 'function openDetails(title,year=null,type=null)' not in html:
    raise SystemExit("FAIL: exact detail-identity guard is missing")
if 'data-sim-year=' not in html or 'data-sim-type=' not in html:
    raise SystemExit("FAIL: similar-title cards do not carry year/type identity")
if 'prefers-reduced-motion:reduce' not in html:
    raise SystemExit("FAIL: reduced-motion accessibility rule is missing")

print(f"PASS: required files and manifest valid")
print(f"PASS: {len(set(all_ids))} unique HTML ids; {len(literal_refs)} literal JavaScript id references resolve")
print("PASS: detail identity, similar-title metadata, PWA offline fallback, reduced-motion rule")
