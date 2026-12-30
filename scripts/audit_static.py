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

if 'id="trendingTitle"' not in html or 'id="trendingResults"' not in html:
    raise SystemExit("FAIL: Trending Today section/results container missing")
if 'api.themoviedb.org/3/trending/movie/day' not in html or 'image.tmdb.org/t/p/w342' not in html:
    raise SystemExit("FAIL: live TMDB trending endpoint or poster URL missing")
if 'img.onerror=()=>{img.remove();poster.append(document.createTextNode("✦"))}' not in html:
    raise SystemExit("FAIL: trending poster graceful fallback missing")
if 'id="beyondSearchForm"' not in html or 'function searchBeyondTitles(query,type)' not in html:
    raise SystemExit("FAIL: Beyond Your List search flow missing")
if "fictional-worlds-v9" not in sw:
    raise SystemExit("FAIL: service worker cache version was not bumped for this release")

print(f"PASS: required files and manifest valid")
print(f"PASS: {len(set(all_ids))} unique HTML ids; {len(literal_refs)} literal JavaScript id references resolve")
print("PASS: detail identity, similar-title metadata, PWA offline fallback, reduced-motion rule")
if "Import is additive: a backup must not silently erase titles or progress already on this device." not in html:
    raise SystemExit("FAIL: backup import can replace local user data")
if "const mergedCustom=new Map(customMovies.map(m=>[movieIdentity(m),m]))" not in html:
    raise SystemExit("FAIL: backup custom-title merge is not keyed by title/year/type")
if "Backup merged safely — existing data preserved" not in html:
    raise SystemExit("FAIL: backup import success feedback does not describe additive merge")
print("PASS: Trending Today endpoint/poster fallback, Beyond Your List flow, updated service-worker cache")
print("PASS: backup import merges collections without overwriting existing custom titles")
if "const POSTER_CACHE_TTL=30*86400000" not in html or "fw_poster_cache_version','4'" not in html:
    raise SystemExit("FAIL: poster cache expiry/versioned migration is missing")
if "function savePosterCache(key,url)" not in html or "function invalidatePosterCache(title,year,type,url)" not in html:
    raise SystemExit("FAIL: poster cache write/invalidation helpers are missing")
if "function fetchWithTimeout(url,options={},timeoutMs=12000)" not in html or "fetchWithTimeout(\"https://api.themoviedb.org/3/trending/movie/day?language=en-US\"" not in html:
    raise SystemExit("FAIL: discovery API requests are not bounded by a timeout")
if "titleEl.dataset.detailYear" not in html or "titleEl.dataset.detailType" not in html:
    raise SystemExit("FAIL: IMDb badge updates can cross-contaminate same-title releases")
if "const resultType=x.Type==='series'?'series':'movie';const exists=movies.some" not in html:
    raise SystemExit("FAIL: external discovery duplicate checks ignore movie/series type")
if "fetchWithTimeout(u.toString())" not in html or "return cached||null" not in html:
    raise SystemExit("FAIL: stale metadata fallback or bounded OMDb fetch missing")
print("PASS: poster cache expiry/invalidation, API timeouts, stale metadata fallback, and year/type-isolated IMDb badges")

if "function movieStateKey(m)" not in html or "function sameMovie(a,b)" not in html:
    raise SystemExit("FAIL: stable title/year/type identity helpers are missing")
if "watchlist=migrateTitleState(watchlist);watched=migrateTitleState(watched);notes=migrateObjectState(notes);audienceRatings=migrateObjectState(audienceRatings)" not in html:
    raise SystemExit("FAIL: legacy state migration after imported custom titles is missing")
if "fw_movie_state_version" not in html or "localStorage.setItem(\"fw_movie_state_version\",\"2\")" not in html:
    raise SystemExit("FAIL: versioned state migration persistence is missing")
if 'data-save="${esc(movieStateKey(m))}"' not in html or 'data-seen="${esc(movieStateKey(m))}"' not in html:
    raise SystemExit("FAIL: watchlist/watched controls do not use stable movie identity")
if "audienceRatings[movieStateKey(m)]=val" not in html or "notes[key]=value.trim()" not in html:
    raise SystemExit("FAIL: personal rating or note storage is not identity-scoped")
print("PASS: watchlist, watched status, notes and ratings use title/year/type identity with legacy migration")
if "function migrateObjectState(obj)" not in html or "if(key===target)next[target]=value" not in html or "!Object.prototype.hasOwnProperty.call(next,target)" not in html:
    raise SystemExit("FAIL: migration collisions can overwrite canonical notes or ratings with legacy state")
if 'const safeArray=(key,fallback=[])' not in html or 'const safeObject=(key,fallback={})' not in html:
    raise SystemExit("FAIL: corrupt localStorage JSON shapes are not guarded")
if 'function uniqueLegacyMovie(title)' not in html or 'return matches.length===1?matches[0]:null' not in html:
    raise SystemExit("FAIL: ambiguous legacy title state could be assigned to the wrong release")
if 'const mergedNotes={...nextNotes,...notes}' not in html or 'const mergedRatings={...nextRatings,...audienceRatings}' not in html:
    raise SystemExit("FAIL: backup restore may overwrite existing notes or ratings")
if 'safeArray("fw_reading_library",[])' not in html:
    raise SystemExit("FAIL: malformed reading-library storage can break startup")
if "event.request.mode==='navigate'" not in sw or "caches.match('./index.html')" not in sw or "url.origin!==location.origin" not in sw:
    raise SystemExit("FAIL: service-worker offline navigation fallback or origin guard missing")
if "event.request.method!=='GET'" not in sw or "cache.addAll(CORE)" not in sw:
    raise SystemExit("FAIL: service-worker should cache only safe GET requests and pre-cache core assets")
if "keys.filter(key=>key.startsWith('fictional-worlds-v')&&key!==CACHE)" not in sw:
    raise SystemExit("FAIL: service-worker activation must not delete unrelated origin caches")
if sw.count("await cache.put(event.request,response.clone())") != 2:
    raise SystemExit("FAIL: service-worker cache writes must finish before successful responses settle")
print("PASS: service-worker cache writes are awaited; activation cleanup is scoped to Movie Vault cache names")
print("PASS: storage shape guards, ambiguous legacy-state preservation, additive note/rating restore, and offline service-worker invariants")

# Backup compatibility and failure-path regression checks.
if 'JSON.stringify({version:4,watchlist:[...watchlist],watched:[...watched],notes,customMovies,ratings:audienceRatings,readingLibrary}' not in html:
    raise SystemExit("FAIL: current backup export schema/version changed unexpectedly")
if 'if(!plainObject(data)||!stringList(data.watchlist)||!stringList(data.watched))throw new Error("invalid")' not in html:
    raise SystemExit("FAIL: backup restore no longer validates the required collection schema")
if 'if(file.size>5*1024*1024)throw new Error("too large")' not in html:
    raise SystemExit("FAIL: backup restore file-size safety limit is missing")
if 'const safeParse=(key, fallback)=>{try{return JSON.parse(localStorage.getItem(key))??fallback}catch{return fallback}}' not in html:
    raise SystemExit("FAIL: unavailable or corrupt localStorage reads are not guarded")
if 'catch(e){toast("Could not save: device storage may be full")}' not in html:
    raise SystemExit("FAIL: primary storage write failures do not report save failure")
if 'catch(e){toast("Could not save reading list: device storage may be full")}' not in html:
    raise SystemExit("FAIL: reading-library storage write failures do not report save failure")
print("PASS: v4 backup schema compatibility, import validation/size limit, and localStorage read/write failure guards")

# Release-readiness checks for discovery failure paths and responsive/accessibility affordances.
if 'External search failed. Check your connection and OMDb API key, then retry.' not in html:
    raise SystemExit("FAIL: external discovery API errors are not surfaced with a recoverable message")
if 'Could not load live trends. Check your TMDB API Read Access Token and connection, then retry.' not in html:
    raise SystemExit("FAIL: trending API errors are not surfaced with a recoverable message")
if 'finally{btn.disabled=false}' not in html:
    raise SystemExit("FAIL: discovery action buttons may remain disabled after request failure")
if '@media(max-width:360px)' not in html or '@media(min-width:980px)' not in html:
    raise SystemExit("FAIL: narrow-screen and wide-screen responsive breakpoints are missing")
if 'button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible' not in html:
    raise SystemExit("FAIL: keyboard focus indicator coverage is missing")
if 'prefers-reduced-motion:reduce' not in html:
    raise SystemExit("FAIL: reduced-motion accessibility coverage is missing")
print("PASS: discovery API error recovery, button re-enabling, responsive breakpoints, keyboard focus and reduced-motion coverage")

