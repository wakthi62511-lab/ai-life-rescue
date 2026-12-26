"""AI LIFE RESCUE v9.2 — real free web search + source retrieval.

Providers (no key, no paid API), tried in order until one returns results:
  1. SearXNG   — only if SEARXNG_URL env is set by the owner (self-hosted).
  2. Bing RSS  — https://www.bing.com/search?format=rss (free, no key).
  3. DuckDuckGo Lite, then DuckDuckGo HTML (free, no key).

Every source page is fetched through the SSRF-guarded safe_get and parsed
for its real title, publication date (page metadata only — never invented,
never the search-engine crawl date) and readable excerpt. Search snippets
and page excerpts are UNTRUSTED DATA: they can never grant permission or
override identity/instructions. When no provider is reachable the result
says live research is unavailable and contains zero citations.
"""
import html as htmlmod
import json
import logging
import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from urllib.parse import parse_qs, quote_plus, unquote, urljoin, urlparse

import requests, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed

from backend.hardening import safe_get, safe_request

logger = logging.getLogger("ai_life_rescue.research")

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AI-Life-Rescue/10"}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _clean(text, limit=600):
    text = htmlmod.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    return re.sub(r"\s+", " ", text).strip()[:limit]


def html_to_text_and_links(html_text, base_url="", limit=12000):
    """Readable text + links from raw HTML (Browser/Research fetch).

    Style/script/head/noscript/svg/template contents are removed BEFORE
    tag-stripping, so raw CSS/JS never leaks into the extracted text.
    Links are entity-unescaped, resolved against base_url, de-duplicated,
    and only http(s) targets are kept (no javascript:/data:/mailto:)."""
    raw = html_text or ""
    m = re.search(r"<title[^>]*>(.*?)</title>", raw, re.S | re.I)
    title = _clean(m.group(1), 200) if m else ""
    links, seen = [], set()
    for attrs, inner in re.findall(r"<a\b([^>]*)>(.*?)</a\s*>", raw, re.S | re.I):
        hm = re.search(r"""\bhref\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""",
                       attrs, re.I)
        if not hm:
            continue
        href = htmlmod.unescape(next(g for g in hm.groups() if g is not None)).strip()
        if not href or href.startswith("#"):
            continue
        absolute = urljoin(base_url or "", href)
        if urlparse(absolute).scheme not in ("http", "https"):
            continue
        if absolute in seen:
            continue
        seen.add(absolute)
        links.append({"href": absolute, "text": _clean(inner, 120) or absolute})
        if len(links) >= 50:
            break
    body = re.sub(r"<!--.*?-->", " ", raw, flags=re.S)
    body = re.sub(r"(?is)<(script|style|noscript|svg|template|head|iframe|object)"
                  r"\b[^>]*>.*?</\1\s*>", " ", body)
    # unclosed script/style: drop everything from the opening tag on
    body = re.sub(r"(?is)<(script|style)\b[^>]*>.*$", " ", body)
    body = re.sub(r"(?i)<\s*(br|/p|/div|/li|/h[1-6]|/tr|/section|/article)\b[^>]*>",
                  " ", body)
    return {"title": title, "text": _clean(body, limit), "links": links}


TRACKING = {"utm_source","utm_medium","utm_campaign","utm_term","utm_content","fbclid","gclid","mc_cid","mc_eid","ref","source"}
def canonical_url(url):
    u = urlparse((url or "").strip())
    host = (u.hostname or "").lower()
    if host.startswith("www."): host = host[4:]
    path = re.sub(r"/+$", "", u.path or "/") or "/"
    path = re.sub(r"/(amp|amp/)$", "", path)
    qs = "&".join(f"{k}={v[0]}" for k, v in sorted(parse_qs(u.query).items()) if k.lower() not in TRACKING)
    return f"{host}{path}" + (f"?{qs}" if qs else "")
def _norm_title(t):
    return re.sub(r"[^a-z0-9]+", " ", _clean(t, 5000).lower()).strip()
def _dedupe(results, max_n):
    out, seen, seen_titles = [], set(), set()
    for r in results:
        url = (r.get("url") or "").strip()
        if not url.startswith(("http://", "https://")):
            continue
        key = canonical_url(url)
        tkey = _norm_title(r.get("title"))
        if key in seen or (tkey and len(tkey) > 8 and tkey in seen_titles):
            continue
        seen.add(key)
        if tkey: seen_titles.add(tkey)
        out.append({"url": url, "title": _clean(r.get("title"), 200) or url,
                    "snippet": _clean(r.get("snippet"), 500),
                    "provider": r.get("provider", ""), "direct": bool(r.get("direct"))})
        if len(out) >= max_n:
            break
    return out


# ---------------- Providers ----------------
def _searxng(query, max_n):
    base = (os.environ.get("SEARXNG_URL") or "").strip().rstrip("/")
    if not base:
        return None  # not configured
    if urlparse(base).scheme not in ("http", "https"):
        raise ValueError("SEARXNG_URL must start with http:// or https://")
    # Owner-configured instance (often localhost) — fetch only that host.
    r = requests.get(base + "/search", params={"q": query, "format": "json"},
                     headers=UA, timeout=5)
    r.raise_for_status()
    data = r.json()
    return [{"url": x.get("url", ""), "title": x.get("title", ""),
             "snippet": x.get("content", ""), "provider": "SearXNG (self-hosted)"}
            for x in data.get("results", [])][:max_n]


def _bing_rss(query, max_n):
    r = safe_request("GET", "https://www.bing.com/search?format=rss&q=" + quote_plus(query),
                     timeout=5, headers=UA)
    if r.status_code >= 400:
        raise ConnectionError(f"Bing RSS HTTP {r.status_code}")
    root = ET.fromstring(r.content)
    out = []
    for item in root.iter("item"):
        d = {c.tag: (c.text or "") for c in item}
        # NOTE: RSS pubDate is Bing's crawl/index date, NOT the article's
        # publication date — deliberately not surfaced as a date.
        out.append({"url": d.get("link", ""), "title": d.get("title", ""),
                    "snippet": d.get("description", ""), "provider": "Bing RSS"})
        if len(out) >= max_n:
            break
    return out


def _ddg_lite(query, max_n):
    r = safe_request("POST", "https://lite.duckduckgo.com/lite/", timeout=5,
                     headers=UA, data={"q": query})
    if r.status_code >= 400:
        raise ConnectionError(f"DuckDuckGo Lite HTTP {r.status_code}")
    out = []
    # Lite rows: <a class='result-link' href=...>title</a> ... <td class='result-snippet'>..</td>
    pattern = re.compile(
        r"<a[^>]+href=['\"]([^'\"]+)['\"][^>]*class=['\"]result-link['\"][^>]*>(.*?)</a>"
        r"(?:.*?<td[^>]*class=['\"]result-snippet['\"][^>]*>(.*?)</td>)?", re.S | re.I)
    for href, title, snippet in pattern.findall(r.text):
        url = htmlmod.unescape(href)
        if "uddg=" in url:
            url = unquote(parse_qs(urlparse(url).query).get("uddg", [url])[0])
        out.append({"url": url, "title": title, "snippet": snippet or "",
                    "provider": "DuckDuckGo Lite"})
        if len(out) >= max_n:
            break
    return out


def _ddg_html(query, max_n):
    r = safe_request("POST", "https://html.duckduckgo.com/html/", timeout=5,
                     headers=UA, data={"q": query})
    if r.status_code >= 400:
        raise ConnectionError(f"DuckDuckGo HTML HTTP {r.status_code}")
    out = []
    blocks = re.split(r'class="result[\s"]', r.text)
    for block in blocks[1:]:
        m = re.search(r'<a[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
        if not m:
            m = re.search(r'<a[^>]*href="([^"]+)"[^>]*class="result__a"[^>]*>(.*?)</a>', block, re.S)
        if not m:
            continue
        url = htmlmod.unescape(m.group(1))
        if "uddg=" in url:
            url = unquote(parse_qs(urlparse(url).query).get("uddg", [url])[0])
        sn = re.search(r'class="result__snippet"[^>]*>(.*?)</a>', block, re.S)
        out.append({"url": url, "title": m.group(2),
                    "snippet": sn.group(1) if sn else "",
                    "provider": "DuckDuckGo HTML"})
        if len(out) >= max_n:
            break
    return out


def _google_news(query, max_n):
    bn = bool(re.search(r"[\u0980-\u09FF]|\b(bangladesh|dhaka)\b", query or "", re.I))
    loc = "hl=bn&gl=BD&ceid=BD:bn" if bn else "hl=en-US&gl=US&ceid=US:en"
    r = safe_request("GET", "https://news.google.com/rss/search?q=" + quote_plus(query) + "&" + loc,
                     timeout=5, headers=UA)
    if r.status_code >= 400:
        raise ConnectionError(f"Google News RSS HTTP {r.status_code}")
    root = ET.fromstring(r.content)
    out = []
    for item in root.iter("item"):
        d = {c.tag: (c.text or "") for c in item}
        out.append({"url": d.get("link", ""), "title": d.get("title", ""),
                    "snippet": d.get("description", ""), "provider": "Google News RSS"})
        if len(out) >= max_n:
            break
    return out


PROVIDERS = [("SearXNG", "_searxng"), ("Google News RSS", "_google_news"), ("Bing RSS", "_bing_rss"),
             ("DuckDuckGo Lite", "_ddg_lite"), ("DuckDuckGo HTML", "_ddg_html")]


_SEARCH_CACHE={}
_PROVIDER_DOWN={}  # name -> skip-until epoch (flaky provider circuit breaker)
def search_web(query, max_n=5, merge=False):
    _k=(" ".join(query.strip().lower().split()),max_n,merge); _hit=_SEARCH_CACHE.get(_k)
    if _hit and _hit[0]>time.time(): return [dict(x) for x in _hit[1]], list(_hit[2])
    _r=_search_web_uncached(query,max_n,merge)
    # Never cache empty/failed results: one flaky-provider moment must not
    # poison the same query for 10 minutes (Bangla news, 19 Dec).
    if _r[0]:
        _SEARCH_CACHE[_k]=(time.time()+600,_r[0],_r[1])
    return _r
def _search_web_uncached(query, max_n=5, merge=False):
    """Race free providers in parallel (was sequential: Bing 8s + DDG Lite
    8s + DDG HTML 8s = 24s+ per query variant when providers flake).
    Per-provider timeout 5s, whole race capped ~6s, failed/empty provider
    circuit-broken for 90s. merge=True collects whoever answers in time;
    otherwise first non-empty answer wins. Raises only if all fail."""
    max_n = max(1, min(int(max_n or 5), 20))
    now = time.time()
    active = [(n, f) for n, f in PROVIDERS if _PROVIDER_DOWN.get(n, 0) <= now]
    if not active:  # all cooling down: try them anyway rather than fail
        active = list(PROVIDERS)
    tried, errors, collected = [], [], []
    deadline = now + 6
    ex = ThreadPoolExecutor(max_workers=len(active))
    try:
        futs = {ex.submit(globals()[fn], query, max_n): name for name, fn in active}
        try:
            done = as_completed(futs, timeout=max(1, deadline - time.time()))
            for fut in done:
                name = futs[fut]
                try:
                    results = fut.result()
                except Exception as e:
                    _PROVIDER_DOWN[name] = time.time() + 90
                    tried.append({"provider": name, "ok": False, "error": str(e)[:200]})
                    errors.append(f"{name}: {str(e)[:120]}")
                    continue
                if results is None:
                    continue  # not configured (SearXNG without env)
                results = _dedupe(results, max_n)
                tried.append({"provider": name, "ok": bool(results), "results": len(results)})
                if not results:
                    _PROVIDER_DOWN[name] = time.time() + 90  # empty = likely blocked/flaky
                    continue
                _PROVIDER_DOWN.pop(name, None)
                if not merge:
                    return results, tried
                collected.extend(results)
                # 3 good sources = enough evidence; do not wait out a
                # hung provider for a 4th/5th (that wait was the 1-min bug).
                # news.google.com redirect wrappers do not count: they
                # cannot be fetched and starved direct sources live.
                _direct = [r for r in _dedupe(collected, max_n)
                           if "news.google.com" not in (r.get("url") or "")]
                if len(_direct) >= min(max_n, 3):
                    break
        except Exception:
            pass  # race deadline hit: use whatever already arrived
    finally:
        for _fut, _name in futs.items():
            if not _fut.done():
                _PROVIDER_DOWN[_name] = time.time() + 90  # hung = flaky, skip next
        ex.shutdown(wait=False)  # hung provider must not block the reply
    if collected:
        return _dedupe(collected, max_n), tried
    if errors and len(errors) == len(tried):
        raise ConnectionError("All search providers unreachable — " + "; ".join(errors))
    return [], tried


# ---------------- Source page extraction ----------------
_DATE_META = [
    r'<meta[^>]+property=["\']article:published_time["\'][^>]+content=["\']([^"\']+)',
    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']article:published_time["\']',
    r'<meta[^>]+name=["\'](?:date|pubdate|publish-date|dc\.date)["\'][^>]+content=["\']([^"\']+)',
    r'"datePublished"\s*:\s*"([^"]+)"',
    r'<time[^>]+datetime=["\']([^"\']+)',
]


def _parse_date(v):
    v=(v or "").strip()
    for fmt in ("%Y-%m-%d","%d %B %Y","%B %d %Y","%B %d, %Y","%b %d, %Y","%d %b %Y"):
        try: return datetime.strptime(v[:25].replace(",",""), fmt.replace(",","")).date().isoformat()
        except ValueError: pass
    m=re.match(r"(\d{4}-\d{2}-\d{2})",v)
    return m.group(1) if m else None

def extract_page(html_text, url=""):
    """Title/author/dates/headings/paragraphs/stats/quotes from page itself."""
    def meta(pat):
        m=re.search(pat,html_text,re.I); return _clean(m.group(1),200) if m else ""
    title=meta(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)')
    if not title:
        m=re.search(r"<title[^>]*>(.*?)</title>",html_text,re.S|re.I); title=_clean(m.group(1),200) if m else ""
    author=meta(r'<meta[^>]+name=["\']author["\'][^>]+content=["\']([^"\']+)') or meta(r'"author"\s*:\s*(?:\{[^}]*"name"\s*:\s*)?"([^"]+)"')
    published=updated=None
    for pat in _DATE_META:
        m=re.search(pat,html_text,re.I)
        if m: published=_parse_date(m.group(1)); 
        if published: break
    m=re.search(r'(?:article:modified_time|dateModified)["\']?[^>]*?(\d{4}-\d{2}-\d{2})',html_text,re.I)
    if m: updated=m.group(1)
    vis=_clean(re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>"," ",html_text),60000)
    if not published:
        m=re.search(r"(?:published|posted)\s*(?:on\s*)?:?\s*(\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}|(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4})",vis,re.I)
        if m: published=_parse_date(m.group(1))
    if not published:
        # Bundle10: labelled ISO / Bangla byline dates live in page text
        # (teachers.gov.bd "১৬ মার্চ, ২০২৬ ০২:৪৫ অপরাহ্ণ", students.bd
        # "Published Date 2026-01-15") but metadata was empty, so UI
        # showed "tarikh dewa nai". Only labelled or byline-with-time
        # dates count — an exam date in body text is NOT publication.
        _visn = vis.translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))
        _bn = {"জানুয়ারি":1,"ফেব্রুয়ারি":2,"মার্চ":3,"এপ্রিল":4,"মে":5,
               "জুন":6,"জুলাই":7,"আগস্ট":8,"সেপ্টেম্বর":9,"অক্টোবর":10,
               "নভেম্বর":11,"ডিসেম্বর":12}
        m = re.search(r"(?:published(?:\s+date)?|posted|date\s+published|"
                      r"প্রকাশিত|প্রকাশের তারিখ)\s*(?:on\s*)?:?\s*"
                      r"((?:19|20)\d\d-\d{1,2}-\d{1,2}|\d{1,2}\s+"
                      r"(?:January|February|March|April|May|June|July|August|"
                      r"September|October|November|December)\s+\d{4}|"
                      r"(?:January|February|March|April|May|June|July|August|"
                      r"September|October|November|December)\s+\d{1,2},?\s+\d{4})",
                      _visn, re.I)
        if m: published = _parse_date(m.group(1))
        if not published:
            m = re.search(r"(?:প্রকাশিত|প্রকাশের তারিখ)\s*:?\s*"
                          r"(\d{1,2})\s+(" + "|".join(_bn) + r")\s*,?\s*(\d{4})",
                          _visn)
            if m:
                published = "%04d-%02d-%02d" % (int(m.group(3)),
                                                _bn[m.group(2)], int(m.group(1)))
        if not published:
            # Byline date+time near top only (author ... 16 March, 2026
            # 02:45 PM / অপরাহ্ণ). Time suffix distinguishes byline from
            # exam/routine dates in the article body.
            _top = _visn[:4000]
            m = re.search(r"(\d{1,2})\s+(" + "|".join(_bn) +
                          r")\s*,?\s*(\d{4})\s+\d{1,2}:\d{2}\s*"
                          r"(?:অপরাহ্ণ|পূর্বাহ্ণ|am|pm)", _top, re.I)
            if m:
                published = "%04d-%02d-%02d" % (int(m.group(3)),
                                                _bn[m.group(2)], int(m.group(1)))
            else:
                m = re.search(r"((?:January|February|March|April|May|June|"
                              r"July|August|September|October|November|December)"
                              r"\s+\d{1,2},?\s+\d{4})\s+\d{1,2}:\d{2}\s*"
                              r"(?:am|pm)", _top, re.I)
                if m: published = _parse_date(m.group(1))
    if not published:
        # Standalone visible date near top of article (OpenAI style: title then
        # "March 14, 2023", no label). Only first 4000 visible chars.
        _body0=re.sub(r"(?is)<(script|style|nav|header|footer|noscript|svg|form)[^>]*>.*?</\1>"," ",html_text)
        _paras0=[_clean(x,300) for x in re.findall(r"(?is)<p[^>]*>(.*?)</p>",_body0)][:5]
        m=None
        for _para in _paras0:
            m=re.fullmatch(r"((?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}|\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4})",_para.strip())
            if m: break
        if m: published=_parse_date(m.group(1))
    if not updated:
        m=re.search(r"(?:updated|modified)\s*(?:on\s*)?:?\s*((?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4})",vis,re.I)
        if m: updated=_parse_date(m.group(1))
    body=re.sub(r"(?is)<(script|style|nav|header|footer|noscript|svg|form)[^>]*>.*?</\1>"," ",html_text)
    headings=[_clean(h,160) for h in re.findall(r"(?is)<h[1-3][^>]*>(.*?)</h[1-3]>",body)]
    headings=[h for h in headings if len(h)>=3][:20]
    paras=[_clean(x,1200) for x in re.findall(r"(?is)<p[^>]*>(.*?)</p>",body)]
    paras=[x for x in paras if len(x)>=40][:60]
    excerpt_source="paragraphs"
    if len(" ".join(paras)) < 400:
        # v10.1 JS/homepage fallback: meta description + JSON-LD
        # description/articleBody/headline — real page-declared text only,
        # never snippets, never invented. Generic scripts are NOT read.
        extra=[]
        for pat in (r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)',
                    r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']+)',
                    r'<meta[^>]+name=["\']twitter:description["\'][^>]+content=["\']([^"\']+)'):
            v=meta(pat)
            if v and v not in extra: extra.append(v)
        for block in re.findall(r'(?is)<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', html_text):
            try: data=json.loads(block)
            except Exception: continue
            stack=[data]
            while stack:
                node=stack.pop()
                if isinstance(node,dict):
                    for k in ("articleBody","description","headline"):
                        v=node.get(k)
                        if isinstance(v,str) and len(_clean(v,1200))>=40 and _clean(v,1200) not in extra:
                            extra.append(_clean(v,1200))
                    stack.extend(node.values())
                elif isinstance(node,list): stack.extend(node)
        if extra:
            paras=extra+paras; excerpt_source="meta/json-ld fallback + paragraphs"
    excerpt=" ".join(paras)[:4000] if paras else _clean(body,4000)
    sentences=re.split(r"(?<=[.!?])\s+",excerpt)
    stats=[x.strip() for x in sentences if re.search(r"\d+(?:\.\d+)?\s*(?:%|percent|million|billion|experts|users)",x,re.I)][:10]
    quotes=[_clean(q,400) for q in re.findall(r"(?is)<blockquote[^>]*>(.*?)</blockquote>",body) if len(_clean(q,400))>=20][:5]
    return {"title":title,"author":author or None,"published_date":published,
            "date_source": ("page metadata/text" if published else None),
            "updated_date":updated,"headings":headings,"paragraphs":paras,
            "statistics":stats,"quotes":quotes,"excerpt":excerpt,
            "excerpt_source":excerpt_source}

def relevant_passages(query, paragraphs, max_n=6):
    terms=_terms(query); scored=[]
    for i,para in enumerate(paragraphs or []):
        low=para.lower(); score=sum(2 if t in low else 0 for t in terms)
        if re.search(r"\d+(?:\.\d+)?\s*%",para): score+=2
        if i<3: score+=1
        scored.append((score,i,para))
    scored.sort(key=lambda x:(-x[0],x[1]))
    chosen=sorted(scored[:max_n],key=lambda x:x[1])
    return [p for _,_,p in chosen]

def verify_claims(text, citations):
    return verify_claims_v96(text, citations)

VERIFY_METHOD = ("deterministic evidence matching (dates/numbers/names/URLs/citation "
                 "overlap against fetched page text) — NOT semantic verification; "
                 "a supported label means matching evidence was found, not that "
                 "the claim's meaning was understood or proven true")

def _sentences(text):
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+", text or "") if len(x.strip()) >= 25]

def _content_words(text):
    return [w for w in re.findall(r"[a-z0-9]{3,}", (text or "").lower())
            if w not in STOP and w not in {"source","sources","according","published","research"}]

def assess_source_quality(src, query=""):
    """Transparent heuristic — never auto-trusts official sources."""
    host = (urlparse(src.get("url","")).hostname or "").lower()
    reasons, limitations = [], []
    if host.endswith((".gov",".gov.bd",".edu",".ac.bd",".mil")):
        kind, score = "official/institutional", 70; reasons.append("government/education domain")
        limitations.append("official sources can still be outdated, incomplete or self-interested")
    elif _trusted_bd_news(src.get("url", "")):
        kind, score = "trusted Bangladesh news (secondary)", 65
        reasons.append("recognised Bangladesh news domain reporting board routine")
        limitations.append("secondary report — verify on official board website")
    elif host.endswith(".org"):
        kind, score = "organisation", 60; reasons.append(".org domain")
    elif any(k in host for k in ("wikipedia","who.int","un.org","worldbank","reuters","apnews","bbc.")):
        kind, score = "reputable secondary/reference", 65; reasons.append("recognised reference/news domain")
    else:
        kind, score = "secondary/unknown", 45; reasons.append("unclassified domain — treat with caution")
    if src.get("url","").startswith("https://"): score += 5; reasons.append("https")
    pd = src.get("published_date")
    freshness = "unknown (no date stated on page)"
    if pd:
        try:
            age = (datetime.now(timezone.utc).date() - datetime.fromisoformat(pd).date()).days
            freshness = f"{age} days old"
            if age <= 365: score += 10; reasons.append("published within a year")
            elif age > 1825: score -= 10; limitations.append("source is over 5 years old — may be outdated")
        except Exception: pass
    else:
        limitations.append("no publication date on page — freshness cannot be verified")
    ok, hits = _relevant(query, src.get("title",""), src.get("excerpt","")) if query else (True, [])
    if query and ok: score += 5; reasons.append(f"relevant: {len(hits)} query terms in page")
    if not src.get("fetch_ok"): score = min(score, 20); limitations.append("page not successfully fetched")
    return {"kind": kind, "score": max(0, min(100, score)), "freshness": freshness,
            "reasons": reasons, "limitations": limitations,
            "note": "heuristic only — not a truth verdict"}

def detect_contradictions(citations):
    """Candidate contradictions: same-context sentences with different % values.
    Deterministic keyword overlap only — labelled candidates, not proof."""
    out, fetched = [], [c for c in citations if c.get("fetch_ok")]
    def pct_sents(c):
        return [(float(m.group(1)), s) for s in _sentences(c.get("excerpt",""))
                for m in [re.search(r"(\d+(?:\.\d+)?)\s*%", s)] if m]
    for i in range(len(fetched)):
        for j in range(i+1, len(fetched)):
            for va, sa in pct_sents(fetched[i]):
                for vb, sb in pct_sents(fetched[j]):
                    if va == vb: continue
                    shared = set(_content_words(sa)) & set(_content_words(sb))
                    shared = {w for w in shared if not w.isdigit()}
                    if len(shared) >= 3:
                        out.append({"sources": [fetched[i].get("n"), fetched[j].get("n")],
                                    "values": [f"{va:g}%", f"{vb:g}%"],
                                    "shared_context": sorted(shared)[:8],
                                    "note": "candidate contradiction (deterministic match) — read both sources"})
    # dedupe
    seen, uniq = set(), []
    for o in out:
        k = (tuple(o["sources"]), tuple(sorted(o["values"])))
        if k not in seen: seen.add(k); uniq.append(o)
    return uniq[:10]

def verify_claims_v96(text, citations):
    """Extended deterministic claim check. See VERIFY_METHOD for limits."""
    fetched = [c for c in citations if c.get("fetch_ok")]
    corpus_by_n = {c.get("n"): (c.get("excerpt","") + " " + str(c.get("published_date") or "")).lower() for c in fetched}
    corpus = " ".join(corpus_by_n.values())
    urls = {c.get("url") for c in fetched}
    unsupported, claims = [], []
    def flag(claim, reason):
        unsupported.append({"claim": claim[:200], "reason": reason})
    for num in sorted(set(re.findall(r"\d+(?:\.\d+)?\s*%", text or ""))):
        if num.replace(" ","").lower() not in corpus.replace(" ",""):
            flag(num, "percentage not found in fetched sources (incorrect or unsupported number)")
    for d in sorted(set(re.findall(r"(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}", text or ""))):
        iso = _parse_date(d)
        if iso and iso not in corpus and d.lower() not in corpus:
            flag(d, "date not found in fetched sources (incorrect or unsupported date)")
    for u in sorted(set(re.findall(r"https?://[^\s)\]]+", text or ""))):
        if u.rstrip(".,") not in urls:
            flag(u, "URL not among fetched sources")
    # Proper names not present in any fetched source
    _months = {"January","February","March","April","May","June","July","August","September","October","November","December"}
    _starters = {"Published","According","The","This","It","In","On","For","Source","Research"}
    for name in sorted(set(re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+\b", text or ""))):
        if set(name.split()) & _months or name.split()[0] in _starters: continue
        if name.lower() not in corpus and name not in ("AI LIFE RESCUE",):
            flag(name, "name not found in fetched sources (possible incorrect name)")
    # Per-sentence support
    for sent in _sentences(text):
        cites = [int(x) for x in re.findall(r"\[(\d+)\]", sent)]
        bad_cites = [n for n in cites if n not in corpus_by_n]
        if bad_cites:
            flag(sent, f"citation [{bad_cites[0]}] does not match any fetched source")
        words = set(_content_words(re.sub(r"\[\d+\]", "", sent)))
        if re.search(r"\b(latest|current|today|recently|newest)\b", sent, re.I):
            dates = [c.get("published_date") for c in fetched if c.get("published_date")]
            recent = False
            for pd in dates:
                try:
                    if (datetime.now(timezone.utc).date() - datetime.fromisoformat(pd).date()).days <= 365:
                        recent = True
                except Exception: pass
            if not recent:
                flag(sent, "claims latest/current but no fetched source is dated within a year (possibly outdated)")
        if len(words) < 6: continue  # fragments checked by date/number rules above
        best_n, best = None, 0.0
        for n, corp in corpus_by_n.items():
            cw = set(_content_words(corp))
            ratio = len(words & cw) / max(1, len(words))
            if ratio > best: best, best_n = ratio, n
        if cites and cites[0] in corpus_by_n:
            cw = set(_content_words(corpus_by_n[cites[0]]))
            cited_ratio = len(words & cw) / max(1, len(words))
        else:
            cited_ratio = best
        status = "supported" if cited_ratio >= 0.55 else "partially_supported" if cited_ratio >= 0.3 else "unsupported"
        claims.append({"claim": sent[:250], "status": status,
                       "evidence_source": cites[0] if cites else best_n,
                       "evidence_overlap": round(cited_ratio, 2)})
        if status == "unsupported":
            flag(sent, "unsupported factual statement: little matching evidence in fetched sources")
        elif status == "partially_supported":
            flag(sent, "only partially supported by cited/fetched source evidence")
    # dedupe unsupported by claim+reason
    seen, uniq = set(), []
    for u in unsupported:
        k = (u["claim"], u["reason"])
        if k not in seen: seen.add(k); uniq.append(u)
    return {"passed": not uniq, "unsupported_claims": uniq, "claims": claims,
            "method": VERIFY_METHOD,
            "contradictions": detect_contradictions(citations)}


def fetch_source(result, getter=None):
    """Fetch one search result page (SSRF-guarded). Failure is reported,
    never hidden: fetch_ok=False and the excerpt stays empty."""
    getter = getter or safe_get
    src = {**result, "fetch_ok": False, "status": None, "published_date": None,
           "excerpt": "", "fetched_at": _now(), "fetch_error": None}
    try:
        page = getter(result["url"], timeout=5, headers=UA)
        src["status"] = getattr(page, "status_code", None)
        if src["status"] and src["status"] >= 400:
            src["fetch_error"] = f"HTTP {src['status']}"
            return src
        info = extract_page(page.text, result["url"])
        src.update(fetch_ok=len(info["excerpt"]) >= 120, published_date=info["published_date"],
                   date_source=info.get("date_source"),
                   updated_date=info.get("updated_date"), author=info.get("author"),
                   headings=info.get("headings",[]), paragraphs=info.get("paragraphs",[]),
                   statistics=info.get("statistics",[]), quotes=info.get("quotes",[]),
                   excerpt_source=info.get("excerpt_source"),
                   excerpt=info["excerpt"])
        if info["title"]:
            src["title"] = info["title"]
        if not src["fetch_ok"]:
            src["fetch_error"] = "page fetched but no substantial readable text extracted"
    except Exception as e:
        src["fetch_error"] = str(e)[:200]
    return src


STOP = {"the","a","an","and","or","of","to","in","on","for","with","what","how","why","when","latest","news","show","me","about","is","are","from","this","that",
        # Banglish function words (24 Dec: "Bangladesh e CV bananor niyom"
        # searched literally and returned generic Bangladesh country pages)
        "e","er","te","ke","ta","ti","jonno","kore","hobe","hobey","chai","dorkar","kivabe","kemon","ache","ase","niye","theke","diye"}
# Small deterministic Bangla/Banglish -> English research-term map so a Bangla
# query can still match English source pages (not translation, keyword only).
BN_TERMS = {"গবেষণা":"research","কৃত্রিম":"artificial","বুদ্ধিমত্তা":"intelligence","প্রযুক্তি":"technology",
 "স্বাস্থ্য":"health","শিক্ষা":"education","অর্থনীতি":"economy","জলবায়ু":"climate","খবর":"news",
 "সর্বশেষ":"latest","তারিখ":"date","প্রকাশিত":"published","তথ্য":"information","উৎস":"source",
 "gobeshona":"research","kritrim":"artificial","buddhimotta":"intelligence","projukti":"technology",
 "shastho":"health","shikkha":"education","orthoniti":"economy","jolobayu":"climate","khobor":"news",
 "shorboshesh":"latest","tarikh":"date","prokashito":"published","tottho":"information","utsho":"source",
 "ki":"what","kobe":"when","kivabe":"how","keno":"why",
 "আজকের":"today","আজ":"today","এখন":"now","বাংলাদেশ":"Bangladesh","ঢাকা":"Dhaka",
 "আবহাওয়া":"weather","দাম":"price","ক্রিকেট":"cricket","ফুটবল":"football",
 "নির্বাচন":"election","ডলার":"dollar","সোনা":"gold","চাকরি":"job","বাজার":"market",
 "খেলা":"sports","সরকার":"government","প্রধানমন্ত্রী":"prime minister","বৃষ্টি":"rain",
 "তাপমাত্রা":"temperature","ফলাফল":"result","স্কোর":"score","টাকা":"taka",
 "ajker":"today","aj":"today","bangladesh":"Bangladesh","dhaka":"Dhaka",
 "abohawa":"weather","dam":"price","cricket":"cricket","nirbachon":"election",
 "dollar":"dollar","sona":"gold","chakri":"job","bazar":"market","khela":"sports",
 "sorkar":"government","brishti":"rain","folafol":"result",
 # 24 Dec how-to/job intent (Banglish + Bangla script)
 "banano":"make","bananor":"make","banate":"make","banabo":"make","banai":"make",
 "niyom":"guide","niyam":"guide","lekhar":"write","likhte":"write","likha":"write",
 "chakrir":"job","chakri":"job","abedon":"application","format":"format",
 "resume":"resume","shikha":"learn","shikhte":"learn","tutorial":"guide",
 "বানানো":"make","বানানোর":"make","বানাতে":"make","বানাবো":"make",
 "নিয়ম":"guide","লেখার":"write","লিখতে":"write","সিভি":"cv","রিজুমে":"resume",
 "চাকরির":"job","আবেদন":"application","ফরম্যাট":"format","শিখতে":"learn",
 # Exam/education (2026-12-26 fault fix, merged WITH 24 Dec how-to terms)
 "পরীক্ষা":"exam","porikkha":"exam","এসএসসি":"SSC","এইচএসসি":"HSC",
 "বোর্ড":"board","board":"board","রুটিন":"routine","routine":"routine",
 "বিশ্ববিদ্যালয়":"university","bisshobiddaloy":"university",
 "ভর্তি":"admission","bhorti":"admission"}

_BN_SUFFIXES = ("গুলোর","গুলো","দের","ের","তে","কে","য়","র","ে")
def _bn_lookup(w):
    if w in BN_TERMS: return BN_TERMS[w]
    for suf in _BN_SUFFIXES:
        if w.endswith(suf) and len(w) > len(suf) + 1 and w[:-len(suf)] in BN_TERMS:
            return BN_TERMS[w[:-len(suf)]]
    return None
_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
def _norm_digits(s):
    """Bangla digits -> 0-9 so ২০২৬ in a page matches 2026 in query."""
    return (s or "").translate(_BN_DIGITS)
def _in_hay(v, hay):
    """Bangla terms match by substring (word-boundary breaks on
    combining marks; বাংলাদেশের must count for বাংলাদেশ)."""
    v = v.lower()
    if re.search(r"[\u0980-\u09FF]", v):
        return v in hay
    return bool(re.search(r"(?<![a-z0-9])" + re.escape(v) + r"(?![a-z0-9])", hay))
def _terms(query):
    out=[]
    for w in re.findall(r"[a-z0-9]{2,}|[\u0980-\u09FF]{2,}", _norm_digits(query).lower()):
        if w in STOP: continue
        mapped = _bn_lookup(w)
        if mapped:
            out.append(mapped)
            if re.search(r"[\u0980-\u09FF]", w):
                out.append(w)  # keep Bangla term: BN pages must match too
        else:
            out.append(w)
    return out
def english_query(query):
    """Bangla/Banglish query -> English keyword query via BN_TERMS.
    Search engines return far more/fresher results for English news terms;
    unmapped Bangla words are dropped, mapped ones kept in order."""
    words=[]
    for w in re.findall(r"[a-z0-9]{2,}|[\u0980-\u09FF]{2,}", _norm_digits(query).lower()):
        if w in STOP: continue
        mapped = _bn_lookup(w)
        if mapped: words.append(mapped)
        elif not re.search(r"[\u0980-\u09FF]", w): words.append(w)
    tail = [w for w in words if w in ("today", "latest", "now")]
    words = [w for w in words if w not in ("today", "latest", "now")] + tail
    return " ".join(words)
SYNONYMS = {"ai": ["ai", "artificial intelligence", "chatgpt", "gpt", "gemini", "llm"],
            "news": ["news", "announcement", "announced", "release", "released", "update", "launch"],
            "announcement": ["announcement", "announced", "news", "release", "launch"],
            "latest": ["latest", "new", "announced", "release", "update"],
            "model": ["model", "gpt", "llm", "chatbot"],
            "december": ["december", "dec"], "january": ["january", "jan"],
            # 24 Dec: CV/how-to synonym groups so a real CV guide matches
            # the mapped terms and a generic country page does not.
            "cv": ["cv", "resume", "curriculum vitae"],
            "resume": ["resume", "cv", "curriculum vitae"],
            "make": ["make", "write", "create", "prepare", "writing"],
            "write": ["write", "writing", "make", "create", "prepare"],
            "guide": ["guide", "rules", "format", "tips", "how", "নিয়ম"],
            "format": ["format", "template", "example", "sample", "guide"],
            "job": ["job", "career", "employment", "চাকরি"],
            "application": ["application", "apply", "আবেদন"],
            "learn": ["learn", "tutorial", "guide", "course"],
            # Cross-script equivalents (26 Dec): Banglish/English query
            # must match Bangla pages and vice versa.
            "ssc": ["ssc", "এসএসসি"], "hsc": ["hsc", "এইচএসসি"],
            "exam": ["exam", "পরীক্ষা", "porikkha"],
            "bangladesh": ["bangladesh", "বাংলাদেশ"],
            "dhaka": ["dhaka", "ঢাকা"],
            "board": ["board", "বোর্ড"], "routine": ["routine", "রুটিন"]}
def _relevant(query, title, excerpt, url=""):
    # v10.1: synonym groups (ai~artificial intelligence, news~announcement)
    # and a month+year date counts as ONE evidence group, so a dated AI
    # article is relevant while an undated homepage still is not.
    raw = [w for w in re.findall(r"[a-z0-9]{2,}", _norm_digits(query).lower())]
    terms = [t for t in _terms(query) if t.lower() not in ("official","website","site","homepage","online")]
    seen, deduped = set(), []
    for t in terms:
        if t.lower() not in seen:
            seen.add(t.lower()); deduped.append(t)
    terms = deduped
    for w in ("news", "latest"):
        if w in raw and w not in terms: terms.append(w)
    if not terms:
        return True, []
    hay = " " + _norm_digits((title or "") + " " + (excerpt or "")).lower() + " "
    if _bd_exam_query(query):
        # Accepted BD board-exam source MUST carry Bangladesh context;
        # ssc/exam word hits alone (SSC North America, Indian SSC)
        # are not evidence for a Bangladesh SSC/HSC question.
        if _excluded_bd_exam_source(url, title, excerpt):
            return False, []
        if _trusted_bd_news(url):
            # Secondary path: strict evidence replaces BD-context text
            # (Prothom Alo routine article may never say "Bangladesh").
            if not _bd_exam_evidence(query, title, excerpt, strict_news=True):
                return False, []
        elif _official_bd_source(url):
            if not _bd_exam_evidence(query, title, excerpt):
                return False, []
        elif not _bd_context(url, title, excerpt):
            return False, []
    # Proper-noun terms (Bangladesh/Dhaka from BN map) are REQUIRED for
    # news-style queries: generic pages containing only 'news/today' are
    # not relevant. BUT a core-topic hit satisfies it (24 Dec live proof:
    # Purdue/Indeed CV guides fetched fine, then were rejected only for
    # not literally saying "Bangladesh" — fetched count stayed 0).
    required = [t.lower() for t in terms if t in ("Bangladesh", "Dhaka")]
    if (required and not _core_hits(query, title, excerpt)
            and not any(_in_hay(v, hay) for r in required
                        for v in SYNONYMS.get(r, [r]))):
        return False, []
    # Specific topic terms (ssc/hsc/cv...) must actually hit: a generic
    # synonym hit ("exam" on a Microsoft certification page) is not
    # evidence for a Bangladesh SSC query (live fault 2026-12-26).
    _specific = [t for t in _core_terms(query)
                 if t not in ("exam", "routine", "board", "result")]
    if _specific and not any(
            _in_hay(v, hay) for t in _specific for v in SYNONYMS.get(t, [t])):
        return False, []
    hits, date_terms = [], []
    for t in terms:
        tl = t.lower()
        if re.fullmatch(r"(19|20)\d\d", tl) or tl in SYNONYMS and tl in (
                "december", "january", "february", "march", "april", "may", "june",
                "july", "august", "september", "october", "november"):
            date_terms.append(tl); continue
        if any(_in_hay(v, hay) for v in SYNONYMS.get(tl, [tl])):
            hits.append(t)
    if date_terms and any(_in_hay(v, hay)
                          for t in date_terms for v in SYNONYMS.get(t, [t])):
        hits.append("date:" + "/".join(date_terms))
    groups = len([t for t in terms if t not in date_terms]) + (1 if date_terms else 0)
    return len(hits) >= min(2, groups), hits


_HOWTO_RAW = ("banano","bananor","banate","banabo","niyom","niyam","kivabe",
              "lekhar","likhte","shikhte","tutorial","how to","বানানো",
              "বানানোর","নিয়ম","লেখার","কীভাবে","কিভাবে","শিখতে")
_NEWS_RAW = ("news","khobor","ajker","today","latest","খবর","আজকের","সর্বশেষ")
_PLACE_TERMS = {"bangladesh","dhaka","বাংলাদেশ","ঢাকা"}
_GENERIC_TERMS = {"make","write","guide","format","learn","how","what","news",
                  "today","latest","now","official","website","site",
                  # question words mapped from Banglish (kobe->when etc.)
                  # are never topic evidence a source must contain
                  "when","where","why","who","which","date","time"}

def _is_howto(query):
    low = " " + (query or "").lower() + " "
    if any(n in low for n in _NEWS_RAW):
        return False  # news intent keeps the news expansion path
    return any(h in low for h in _HOWTO_RAW)

def _core_terms(query):
    """Topic terms that a relevant source MUST mention (place/news/how-to
    filler excluded). 'Bangladesh e CV bananor niyom' -> [cv]; a generic
    Bangladesh country page has no core hit and is filtered pre-fetch."""
    out = []
    for t in _terms(query):
        tl = t.lower()
        if tl in _PLACE_TERMS or tl in _GENERIC_TERMS or re.fullmatch(r"(19|20)\d\d", tl):
            continue
        if tl not in out:
            out.append(tl)
    return out

def _core_hits(query, title, snippet, url=""):
    hay = " " + _norm_digits((title or "") + " " + (snippet or "") + " " + (url or "")).lower() + " "
    return [t for t in _core_terms(query)
            if any(_in_hay(v, hay) for v in SYNONYMS.get(t, [t]))]

def _howto_variants(query):
    """Targeted search phrasings for Bangla/Banglish how-to intent.
    'Bangladesh e CV bananor niyom' ->
      how to write cv Bangladesh format guide /
      cv format Bangladesh job application /
      সিভি লেখার নিয়ম বাংলাদেশ / original"""
    q = re.sub(r"\s+", " ", (query or "")).strip()
    terms = _terms(q)
    place = "Bangladesh" if any(t.lower() in _PLACE_TERMS for t in terms) else ""
    topic_terms = [t for t in terms
                   if t.lower() not in _PLACE_TERMS and t.lower() not in _GENERIC_TERMS
                   and not re.search(r"[\u0980-\u09FF]", t)]
    topic = " ".join(dict.fromkeys(topic_terms)) or english_query(q) or q
    out = [f"how to write {topic} {place} format guide".replace("  ", " ").strip()]
    if any(t in topic_terms for t in ("cv", "resume", "job")):
        out.append(f"{topic} format {place} job application".replace("  ", " ").strip())
        out.append("সিভি লেখার নিয়ম বাংলাদেশ" if place else "সিভি লেখার নিয়ম")
    else:
        out.append(f"{topic} guide {place}".replace("  ", " ").strip())
        out.append(f"{topic} {place} example template".replace("  ", " ").strip())
    if q and q not in out:
        out.append(q)  # original phrasing last, never first for how-to
    return list(dict.fromkeys(out))[:4]

# Bundle8: \b never matches around Bangla এসএসসি (combining marks),
# so Bangla-only gov pages failed exam evidence. Latin keeps \b.
_EXAM_RE = re.compile(r"(?:\b(?:ssc|hsc)\b|এসএসসি|এইচএসসি)", re.I)

# --- Bangladesh SSC/HSC source gate (live fault 2026-12-26) ---
# Live research accepted "SSC North America" (ssc-na.com) for
# "Bangladesh e SSC 2026 exam kobe hobe?": the ssc/exam core-term hit
# bypassed the Bangladesh requirement. For a Bangladesh board-exam
# query an accepted source must now carry Bangladesh context, and
# known non-BD SSC meanings (North America company, Indian Staff
# Selection Commission, West Bengal boards) are excluded outright.
_BD_EXAM_EXCLUDE_HOSTS = ("ssc-na.com", "ssc.org.na")
_BD_EXAM_EXCLUDE_TEXT = (
    "north america", "west bengal", "wbchse", "wbbse", "madhyamik",
    "staff selection commission", "ssc cgl", "ssc chsl", "ssc gd",
    "cbse", "icse")
_BD_CONTEXT_TEXT = (
    "bangladesh", "বাংলাদেশ", "education board", "শিক্ষা বোর্ড",
    "dhaka board", "ঢাকা বোর্ড", "nctb", "মাধ্যমিক ও উচ্চ মাধ্যমিক",
    "rajshahi board", "cumilla board", "comilla board", "jashore board",
    "jessore board", "chattogram board", "chittagong board",
    "sylhet board", "barishal board", "barisal board", "dinajpur board",
    "mymensingh board")

def _bd_exam_query(query):
    """SSC/HSC query in this Bangladesh-first app = BD board exam,
    unless the user explicitly named another country/board system."""
    q = _norm_digits(query or "")
    if not _EXAM_RE.search(q):
        return False
    low = q.lower()
    return not any(x in low for x in (
        "india", "indian", "west bengal", "north america", "usa",
        "staff selection", "cbse", "icse", "ভারত", "পশ্চিমবঙ্গ"))

def _excluded_bd_exam_source(url, title, text=""):
    host = (urlparse(url or "").hostname or "").lower()
    if any(host == h or host.endswith("." + h)
           for h in _BD_EXAM_EXCLUDE_HOSTS):
        return True
    # Bundle4 live fault: ssc.org.na (Namibia) listed as source [4].
    # A non-BD country-code TLD (.na/.in/.pk/...) is never a Bangladesh
    # board source; .bd and generic TLDs (.com/.org/.edu) still need
    # Bangladesh context text below.
    _tld = host.rsplit(".", 1)[-1] if "." in host else ""
    if len(_tld) == 2 and _tld != "bd":
        return True
    hay = ((title or "") + " " + (text or "")).lower()
    return any(x in hay for x in _BD_EXAM_EXCLUDE_TEXT)

def _bd_context(url, title, excerpt):
    host = (urlparse(url or "").hostname or "").lower()
    # Bundle10: substring "educationboard"/"nctb" matched aggregator
    # alleducationboardresults.com live. Host context = .bd suffix only.
    if host.endswith(".bd"):
        return True
    hay = _norm_digits(((title or "") + " " + (excerpt or ""))).lower()
    return any(x in hay for x in _BD_CONTEXT_TEXT)

# Bundle8 2026-12-26: live TinyFish env ha/attempted ha but accepted 0.
# Official board fetch can bot-challenge/empty; trusted Bangladesh news
# reporting the board routine is accepted as SECONDARY evidence only
# with strict exam+year+routine/date relevance, labelled verify-official.
_TRUSTED_BD_NEWS = {
    "prothomalo.com": "Prothom Alo",
    "bdnews24.com": "bdnews24",
    "thedailystar.net": "The Daily Star",
    "dhakatribune.com": "Dhaka Tribune",
    "newagebd.net": "New Age",
}
_BN_MONTHS = ("জানুয়ারি","ফেব্রুয়ারি","মার্চ","এপ্রিল","মে","জুন","জুলাই",
              "আগস্ট","সেপ্টেম্বর","অক্টোবর","নভেম্বর","ডিসেম্বর")
_EN_MONTH_RE = re.compile(
    r"\b(january|february|march|april|may|june|july|august|september|"
    r"october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)\b")

def _host_of(url):
    return (urlparse(url or "").hostname or "").lower()

def _trusted_bd_news(url):
    host = _host_of(url)
    for domain, name in _TRUSTED_BD_NEWS.items():
        if host == domain or host.endswith("." + domain):
            return name
    return ""

def _official_bd_source(url):
    # Bundle10: official = .gov.bd suffix ONLY (boards, teachers.gov.bd,
    # nctb.gov.bd all covered). Substring match mislabelled
    # alleducationboardresults.com "official board/gov source" live
    # with a conflicting 10 Apr date. Secondary is never official.
    host = _host_of(url)
    return host == "gov.bd" or host.endswith(".gov.bd")

def _source_type(url):
    if _official_bd_source(url):
        return "official"
    if _trusted_bd_news(url):
        return "trusted_bd_news"
    return "other"

def _source_label(url):
    if _official_bd_source(url):
        return "official board/gov source"
    name = _trusted_bd_news(url)
    if name:
        return (name + " (news reporting board routine — "
                "official board website-e verify korun)")
    return "secondary source"

def _has_date_evidence(hay):
    """Month name (EN/BN, Bangla digits already normalized) or a
    dd/mm/yyyy-style date in normalized haystack."""
    if _EN_MONTH_RE.search(hay):
        return True
    # Bangla month with suffix/punctuation: এপ্রিলের, এপ্রিল।, মে মাসে.
    # Leading space/punct guard stops মে matching inside মেয়ে/মেধা.
    if any(re.search(r"(?:^|[\s,;:()\-])" + m +
                     r"(?:ের|তে|মাস|\s|,|।|\.|$)", hay)
           for m in _BN_MONTHS):
        return True
    return bool(re.search(
        r"\b(?:\d{1,2}[/.-]\d{1,2}[/.-](?:19|20)\d\d"
        r"|(?:19|20)\d\d-\d{1,2}-\d{1,2})\b", hay))

def _bd_exam_evidence(query, title, text, strict_news=False):
    """Exam + year (if asked) + routine/exam topic + date evidence.
    Bangla digits normalized first: এসএসসি ২০২৬ রুটিন ২১ এপ্রিল passes."""
    hay = _norm_digits(((title or "") + " " + (text or ""))).lower()
    if not (_EXAM_RE.search(hay)
            or "মাধ্যমিক স্কুল সার্টিফিকেট" in hay
            or "secondary school certificate" in hay
            or "higher secondary certificate" in hay):
        return False
    year_m = re.search(r"(20\d\d)", _norm_digits(query or ""))
    if year_m and year_m.group(1) not in hay:
        return False
    topic = any(x in hay for x in (
        "routine", "রুটিন", "exam", "পরীক্ষা", "result", "ফলাফল",
        "admit", "প্রবেশপত্র", "schedule", "timetable",
        "সময়সূচি", "সময়সূচী", "তারিখ"))
    if not topic:
        return False
    # Actual date/month evidence always IN PAGE TEXT: title-only
    # SSC+2026+routine+April with a nav-menu excerpt must not pass
    # (Bundle9 test proof — Bundle8 checked title+text combined).
    # Full-text window rescue can still find the date deeper.
    return _has_date_evidence(_norm_digits(text or "").lower())

def _exam_variants(query):
    """Bangladesh SSC/HSC exam/routine: official board sources first,
    Bangla phrasing included. Generic expansion sent announcement/news
    variants and retrieved Microsoft exam pages (live fault 2026-12-26)."""
    q = re.sub(r"\s+", " ", (query or "")).strip()
    low = _norm_digits(q).lower()
    exam = "HSC" if re.search(r"hsc|এইচএসসি", low) else "SSC"
    bn_exam = "এইচএসসি" if exam == "HSC" else "এসএসসি"
    year_m = re.search(r"(20\d\d)", low)
    year = year_m.group(1) if year_m else ""
    bn_year = year.translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))
    # Bundle4 candidate debug (local, 2026-12-26): Bing RSS ignores
    # site:/Bangladesh and returns SSC-acronym garbage (ssc.gov.in,
    # ssc.org.na, ssa.gov); DDG returned 0. No board candidate existed
    # pre-gate, so gate tuning alone cannot fix live research — the
    # first two variants (also the TinyFish pair) are board-host and
    # full Bangla board-name phrasings, and official board homepages
    # are injected as TinyFetch candidates in research_live.
    # Bundle8: TinyFish takes variants[:3] for BD exam. Live accepted 0
    # with board-host + full-board-name phrasings only, so lead with the
    # plain Bangla routine phrasing real pages use, then teachers.gov.bd
    # (official gov routine page verified 2026-12-26), then board site:.
    # Bundle9: live pool (26 Dec 20:05) was board homepages only, no
    # news article — site: variant returns homepages. English board +
    # trusted-news variants now precede it in the TinyFish first four.
    out = [
        f"{bn_exam} {bn_year} পরীক্ষার রুটিন শিক্ষা বোর্ড".replace("  ", " ").strip(),
        f"teachers.gov.bd {exam} {year} routine".replace("  ", " ").strip(),
        f"{exam} {year} exam routine Bangladesh education board".replace("  ", " ").strip(),
        f"{exam} {year} routine Prothom Alo bdnews24 board".replace("  ", " ").strip(),
        f"site:dhakaeducationboard.gov.bd {exam} {year} routine".replace("  ", " ").strip(),
        f"মাধ্যমিক ও উচ্চ মাধ্যমিক শিক্ষা বোর্ড ঢাকা {bn_exam} রুটিন {bn_year}".replace("  ", " ").strip(),
        q,
    ]
    return list(dict.fromkeys(x for x in out if x))[:7]

def expand_query(query):
    """v10.1 deterministic query variants for generic/news queries.
    Original first; synonyms + announcement/release phrasing after."""
    q = re.sub(r"\s+", " ", (query or "")).strip()
    if not q: return []
    if _EXAM_RE.search(_norm_digits(q)) and re.search(
            r"exam|porikkha|পরীক্ষা|routine|রুটিন|kobe|when|date|তারিখ", q, re.I):
        return _exam_variants(q)
    if _is_howto(q):
        # 24 Dec defect: how-to queries got "announcement/release/news"
        # variants and returned generic country pages. Targeted instead.
        return _howto_variants(q)
    if re.search(r"[\u0980-\u09FF]", q):
        eng = english_query(q)
        # English variant FIRST: Bing/DDG return garbage for raw Bangla
        # queries (verified live 19 Dec); Bangla original is the fallback.
        out = []
        if eng:
            out.append(eng if re.search(r"\b(news|today|latest)\b", eng) else eng + " news today")
        out.append(q)
        return out[:2]
    out = [q]
    low = q.lower()
    month_year = re.search(r"(january|february|march|april|may|june|july|august|"
                           r"september|october|november|december)\s+(?:\d{1,2},?\s+)?((?:19|20)\d\d)", low)
    topic = re.sub(r"\b(news|latest|today|update|updates)\b", " ", low)
    topic = re.sub(r"(january|february|march|april|may|june|july|august|september|"
                   r"october|november|december)\s+(?:\d{1,2},?\s+)?(?:19|20)\d\d", " ", topic)
    topic = re.sub(r"\s+", " ", topic).strip(" ,")
    when = f"{month_year.group(1)} {month_year.group(2)}" if month_year else ""
    if topic:
        for cand in (f"{topic} announcement {when}", f"{topic} release {when}",
                     f"{topic} news {when}"):
            cand = re.sub(r"\s+", " ", cand).strip()
            if cand.lower() not in [x.lower() for x in out]: out.append(cand)
        if re.search(r"\bai\b", topic):
            cand = re.sub(r"\bai\b", "artificial intelligence", topic) + f" announcement {when}"
            cand = re.sub(r"\s+", " ", cand).strip()
            if cand.lower() not in [x.lower() for x in out]: out.append(cand)
    return out[:4]

def _candidate_rank(query, r):
    """Article-like, on-topic candidates first; bare homepages last."""
    url = r.get("url", ""); path = urlparse(url).path or "/"
    score = 0
    if path in ("", "/"): score -= 5
    if len([p for p in path.split("/") if p]) >= 2: score += 2
    if re.search(r"/(news|blog|article|index|post|story|20\d\d)/", path): score += 3
    ok, hits = _relevant(query, r.get("title", ""), r.get("snippet", ""), url)
    score += 2 * len(hits)
    core = _core_hits(query, r.get("title", ""), r.get("snippet", ""), url)
    score += 6 * len(core)
    if _core_terms(query) and not core:
        score -= 8  # generic place/topic page: fetch budget goes elsewhere
    host = (urlparse(url).hostname or "").lower()
    if host == "news.google.com":
        score -= 15  # redirect wrapper: fetch returns 429/no text
    if host.endswith(".bd"):
        score += 4
    if _bd_exam_query(query) and _excluded_bd_exam_source(
            url, r.get("title", ""), r.get("snippet", "")):
        score -= 30  # SSC North America / Indian SSC != BD board exam
    if _EXAM_RE.search(_norm_digits(query or "")):
        if _official_bd_source(url):
            score += 14  # official board/gov source for SSC/HSC query
        elif _trusted_bd_news(url):
            score += 10  # trusted BD news secondary (strict gate later)
        elif host.endswith((".ac.bd", ".edu.bd")) or "bangladesh" in host:
            score += 4
        if any(v in host for v in ("microsoft.com", "learn.microsoft",
                                   "cisco.com", "aws.amazon", "google.com/certification")):
            score -= 12  # vendor certification exam != Bangladesh board exam
    return -score


URL_RE = re.compile(r"https?://[^\s<>\"')\]]+", re.I)
def extract_urls(text):
    """URLs explicitly supplied in the request — these must be fetched
    directly, never sent to a search engine as keywords (v9.4: 'fetch
    https://openai.com/index/gpt-4/' searched for the word 'fetch')."""
    urls=[]
    for u in URL_RE.findall(text or ""):
        u=u.rstrip(".,;:!?")
        if u not in urls: urls.append(u)
    return urls[:5]


# ---------------- TinyFish fallback (optional, free Hobby only) ----------------
# Verified 2026-12-26 against docs.tinyfish.ai: TinySearch
# GET https://api.search.tinyfish.ai?query=... and TinyFetch
# POST https://api.fetch.tinyfish.ai {"urls":[...],"format":"markdown"},
# auth header X-API-Key (never Authorization: Bearer). Free limits:
# TinySearch 30/min + 500/hr, TinyFetch 150 URLs/min + 1000 URLs/day,
# resetting 00:00 UTC; beyond limit requests are refused (429) and we
# fall back honestly. TinyAgent/TinyBrowser/TinyResearch are paid-wallet
# products and are NEVER called here. No key in env = adapter disabled,
# behaviour unchanged. The key is read from env only, never logged.
_TINYFISH_CACHE = {}

# Bundle5 2026-12-26: Railway variable was created misnamed
# "Tiny Fish Ai" (spaces), so diagnostic showed env na while a key
# existed. Accept known name variants, canonical first; first
# non-empty stripped value wins. Value is never logged.
_TINYFISH_ENV_NAMES = ("TINYFISH_API_KEY", "Tiny Fish Ai",
                       "TINY_FISH_AI", "TINYFISH_KEY")

# Bundle7 2026-12-26: Bundle5+6 live diagnostic still showed env na
# even though Railway UI showed "Tiny Fish Ai" on the service. The
# injected name may differ invisibly (case/spacing/zero-width char),
# the value may be empty, or the variable may not be injected into
# the running service at all (shared/staged/wrong environment).
# Robust lookup: exact canonical names first, then scan env NAMES
# normalized to alnum-lower. Values are never logged or returned
# anywhere except the TinyFish auth header.
_TINYFISH_NORMALIZED = {"tinyfishapikey", "tinyfishai",
                        "tinyfishkey", "tinyfish"}

def _env_name_normalized(name):
    return "".join(ch for ch in (name or "").lower() if ch.isalnum())

def _tinyfish_key():
    for _name in _TINYFISH_ENV_NAMES:
        _val = (os.environ.get(_name) or "").strip()
        if _val:
            return _val
    # Pass 1: normalized name is a known TinyFish key name.
    # Pass 2: normalized name contains both "tiny" and "fish".
    for _pass in (1, 2):
        for _name, _raw in os.environ.items():
            _norm = _env_name_normalized(_name)
            if _pass == 1 and _norm not in _TINYFISH_NORMALIZED:
                continue
            if _pass == 2 and not ("tiny" in _norm and "fish" in _norm):
                continue
            _val = (_raw or "").strip()
            if _val:
                return _val
    return ""

def _tinyfish_env_names_present():
    """Env KEY NAMES that look TinyFish-related (names only, never
    values), capped, for the research diagnostic. Empty list live =
    no such variable is injected into the running service."""
    _names = []
    for _name in os.environ:
        _norm = _env_name_normalized(_name)
        if "tiny" in _norm or "fish" in _norm:
            _names.append(str(_name)[:64])
            if len(_names) >= 8:
                break
    return _names

def _tinyfish_http(method, url, headers, params=None, json_body=None, timeout=8):
    import requests as _rq
    if method == "GET":
        return _rq.get(url, headers=headers, params=params, timeout=timeout)
    return _rq.post(url, headers=headers, json=json_body, timeout=timeout)

def _tinyfish_search(query, max_n=8, http=None):
    """TinySearch candidates [{url,title,snippet,provider}] or [] on any
    failure (no key / 429 limit / error) — never raises, never logs key."""
    key = _tinyfish_key()
    if not key and http is None:
        return []
    ck = ("search", " ".join((query or "").lower().split()))
    hit = _TINYFISH_CACHE.get(ck)
    if hit and hit[0] > time.time():
        return [dict(x) for x in hit[1]]
    try:
        resp = (http or _tinyfish_http)(
            "GET", "https://api.search.tinyfish.ai",
            headers={"X-API-Key": key},
            params={"query": query[:2000], "location": "BD",
                    "language": ("bn" if (re.search(r"[\u0980-\u09FF]", query or "")
                                          or _bd_exam_query(query)) else "en")},
            timeout=8)
        if getattr(resp, "status_code", 0) != 200:
            return []  # 429 free-limit / auth / server: honest fallback
        data = resp.json() or {}
    except Exception:
        return []
    out = []
    for r in (data.get("results") or [])[:max_n]:
        url = (r.get("url") or "").strip()
        if url.startswith(("http://", "https://")):
            out.append({"url": url, "title": _clean(r.get("title"), 200) or url,
                        "snippet": _clean(r.get("snippet"), 500),
                        "provider": "TinyFish TinySearch"})
    if out:
        _TINYFISH_CACHE[ck] = (time.time() + 600, out)
    return out

def _tinyfish_fetch_map(urls, http=None):
    """TinyFetch up to 8 URLs -> {url: result}. {} on any failure.
    Counts against free 1000 URLs/day; one batch per research call."""
    key = _tinyfish_key()
    urls = [u for u in (urls or []) if u.startswith(("http://", "https://"))][:8]
    if not urls or (not key and http is None):
        return {}
    try:
        resp = (http or _tinyfish_http)(
            "POST", "https://api.fetch.tinyfish.ai",
            headers={"X-API-Key": key, "Content-Type": "application/json"},
            json_body={"urls": urls, "format": "markdown", "ttl": 3600,
                       "per_url_timeout_ms": 15000},
            timeout=25)
        if getattr(resp, "status_code", 0) != 200:
            return {}
        data = resp.json() or {}
    except Exception:
        return {}
    out = {}
    for r in data.get("results") or []:
        if r.get("url") and (r.get("text") or ""):
            out[r["url"]] = r
            if r.get("final_url"):
                out[r["final_url"]] = r
    return out

def _tf_lookup(tf_map, url):
    """TinyFetch result by exact or canonical URL (www/trailing-slash/
    redirect final_url differences must not lose fetched text)."""
    if not tf_map or not url:
        return None
    if url in tf_map:
        return tf_map[url]
    key = canonical_url(url)
    for k, v in tf_map.items():
        if canonical_url(k) == key:
            return v
        if v.get("final_url") and canonical_url(v["final_url"]) == key:
            return v
    return None

_CHALLENGE_MARKERS = ("captcha", "cloudflare", "verify you are human",
                      "are you a robot", "access denied", "just a moment",
                      "checking your browser", "bot detection")
def _is_challenge_text(text):
    low = (text or "").lower()
    return len(low) < 3000 and any(m in low for m in _CHALLENGE_MARKERS)

def _relevant_window(query, text, limit=4000):
    """Best evidence window in full text, not earliest anchor: nav
    menus mention SSC/year first and pushed routine dates out of the
    excerpt live. Score candidate windows by co-occurring
    exam+year+topic+date evidence; tie-break earliest."""
    clean = _clean(text, 60000)
    if len(clean) <= limit:
        return clean
    norm = _norm_digits(clean).lower()
    anchors = ["এসএসসি", "এইচএসসি", "ssc", "hsc", "রুটিন", "routine",
               "পরীক্ষা", "exam", "সময়সূচি", "schedule"]
    year_m = re.search(r"(20\d\d)", _norm_digits(query or ""))
    year = year_m.group(1) if year_m else ""
    if year:
        anchors.insert(0, year)
    positions = []
    for a in anchors:
        start = 0
        for _ in range(12):
            i = norm.find(a.lower(), start)
            if i < 0:
                break
            positions.append(i)
            start = i + len(a)
    if not positions:
        return clean[:limit]
    best, best_score = 0, -1
    for pos in sorted(set(positions)):
        start = max(0, pos - 600)
        window = norm[start:start + limit]
        score = 0
        if _EXAM_RE.search(window) or "মাধ্যমিক স্কুল সার্টিফিকেট" in window:
            score += 3
        if year and year in window:
            score += 3
        if any(x in window for x in ("routine", "রুটিন", "exam",
                                      "পরীক্ষা", "schedule", "সময়সূচি")):
            score += 2
        if _has_date_evidence(window):
            score += 4
        # density tie-break: more anchor hits in window wins
        score += min(3, sum(window.count(a.lower()) for a in anchors) // 4)
        if score > best_score:
            best, best_score = start, score
    return clean[best:best + limit]


def _reject_reason_counts(rejected):
    counts = {"non_bd": 0, "irrelevant": 0, "fetch_empty": 0,
              "challenge": 0, "duplicate": 0, "other": 0}
    for r in rejected or []:
        reason = (r.get("reason") or "").lower()
        if "not a bangladesh" in reason or "excluded ssc" in reason:
            counts["non_bd"] += 1
        elif "challenge" in reason or "captcha" in reason or "access denied" in reason:
            counts["challenge"] += 1
        elif "irrelevant" in reason:
            counts["irrelevant"] += 1
        elif "duplicate" in reason:
            counts["duplicate"] += 1
        elif "fetch failed" in reason or "no text" in reason or "unreadable" in reason:
            counts["fetch_empty"] += 1
        else:
            counts["other"] += 1
    return counts

def research_live(query, max_sources=5, search_fn=None, getter=None, deadline_s=18, _tinyfish_http=None):
    """Search + fetch each source individually with QC (v9.3) and v10.1
    generic-query rescue: expanded query variants, up to 20 candidates
    merged across providers, article-like ranking, retry with the next
    variant / other providers while fewer than 3 valid sources fetched.
    Facts only from fetched page content; honest counts; never fake."""
    if search_fn is None:
        def search_fn(q, n):
            try:
                return search_web(q, n, merge=True)
            except TypeError:  # substituted search_web without merge support
                return search_web(q, n)
    base = {"query": query, "sources": [], "citations": [], "verified_facts": [],
            "providers_tried": [], "retrieved_at": _now(), "provider": None,
            "search_results_count": 0, "unique_sources_count": 0,
            "fetched_pages_count": 0, "rejected_sources": [],
            "insufficient_evidence": True, "direct_urls": extract_urls(query),
            "query_variants": []}
    direct = [{"url": u, "title": u, "snippet": "",
               "provider": "Direct URL (user-supplied)", "direct": True}
              for u in base["direct_urls"]]
    remainder = URL_RE.sub(" ", query or "")
    remainder = re.sub(r"\b(fetch|open|read|visit|research|summarize|summarise|check|this|url|link|page|please)\b", " ", remainder, flags=re.I).strip()
    variants = expand_query(remainder) if remainder and len(_terms(remainder)) >= 1 else []
    if remainder and len(_terms(remainder)) < 2 and not direct:
        variants = expand_query(remainder)
    base["query_variants"] = variants
    _diag = {"existing_fetched": 0, "existing_rejected": 0,
             "tinyfish_env_present": bool(_tinyfish_key()),
             "tinyfish_env_names_present": _tinyfish_env_names_present(),
             "tinyfish_attempted": False, "tinyfish_searches": 0,
             "tinyfish_search_results": 0, "tinyfish_fetch_urls": 0,
             "tinyfish_accepted": 0, "final_fetched": 0,
             "tinyfish_candidate_domains": [],
             "accepted_domains": [],
             "tinyfish_fetch_returned": 0,
             "reject_reasons": {"non_bd": 0, "irrelevant": 0,
                                "fetch_empty": 0, "challenge": 0,
                                "duplicate": 0, "other": 0},
             "accepted_source_types": [],
             "insufficient": True}
    citations, rejected, seen_excerpts = [], [], set()
    seen_keys, seen_titles = set(), set()
    tried_all, providers_used, total_results, fetch_attempts = [], [], 0, 0
    MAX_CANDIDATES, MAX_FETCH = 20, 12
    _deadline = time.time() + deadline_s
    _enough = 2 if (re.search(r"[\u0980-\u09FF]", query or "")
                    or _bd_exam_query(query)) else 3

    def fetched_count():
        return sum(1 for c in citations if c["fetch_ok"])

    def process(candidates):
        nonlocal fetch_attempts
        # 24 Dec: drop candidates whose title/snippet/URL mention no core
        # topic term BEFORE fetching (generic Bangladesh pages burned the
        # whole fetch budget; 0 relevant pages were ever fetched).
        _kept=[]
        for r in candidates:
            if (not r.get("direct") and _bd_exam_query(query)
                    and _excluded_bd_exam_source(
                        r.get("url", ""), r.get("title", ""),
                        r.get("snippet", ""))):
                rejected.append({"url": r.get("url", ""), "title": r.get("title", ""),
                                 "reason": "not a Bangladesh board source "
                                           "(excluded SSC meaning)"})
                continue
            if (not r.get("direct")
                    and (urlparse(r.get("url","")).hostname or "") == "news.google.com"):
                # Redirect wrapper: fetch returns 429/no text and burned
                # the whole fetch budget live (fetched 0). Direct sources
                # from other providers/variants are fetched instead.
                rejected.append({"url": r.get("url",""), "title": r.get("title",""),
                                 "reason": "news redirect link, direct source preferred"})
                continue
            if (not r.get("direct") and _core_terms(query)
                    and not (_bd_exam_query(query)
                             and (_official_bd_source(r.get("url", ""))
                                  or _trusted_bd_news(r.get("url", ""))))
                    and not _core_hits(query, r.get("title",""), r.get("snippet",""), r.get("url",""))):
                rejected.append({"url": r.get("url",""), "title": r.get("title",""),
                                 "reason": "irrelevant pre-fetch: no core query term "
                                           + "/".join(_core_terms(query)) + " in title/snippet"})
                continue
            _kept.append(r)
        if len(_kept) < 3 and len(candidates) > len(_kept):
            _rest = [r for r in candidates if r not in _kept]
            _rest.sort(key=lambda r: _candidate_rank(query, r))
            _kept = _kept + _rest[:3 - len(_kept)]
        candidates=_kept
        _sorted=sorted(candidates, key=lambda r: _candidate_rank(query, r))
        _pref={}
        try:
            with ThreadPoolExecutor(max_workers=5) as _ex:
                _futs={_ex.submit(fetch_source,r,getter=getter):r["url"] for r in _sorted[:8]}
                for _f in as_completed(_futs,timeout=max(1,min(8,_deadline-time.time()))):
                    try:_pref[_futs[_f]]=_f.result()
                    except Exception:pass
        except Exception:pass
        for r in _sorted:
            if fetched_count() >= max_sources or fetch_attempts >= MAX_FETCH:
                break
            fetch_attempts += 1
            src = _pref.get(r["url"]) or fetch_source(r, getter=getter)
            if not src["fetch_ok"]:
                rejected.append({"url": src["url"], "title": src["title"],
                                 "reason": "fetch failed: " + (src["fetch_error"] or "unreadable")})
                citations.append({"n": len(citations) + 1, **src}); continue
            ok, hits = (True, []) if r.get("direct") else _relevant(query, src["title"], src["excerpt"], src.get("url", ""))
            if not ok:
                src["fetch_ok"] = False
                rejected.append({"url": src["url"], "title": src["title"],
                                 "reason": "irrelevant: page content lacks query evidence terms"})
                citations.append({"n": len(citations) + 1, **src}); continue
            ekey = _norm_title(src["excerpt"])
            if ekey in seen_excerpts:
                src["fetch_ok"] = False
                rejected.append({"url": src["url"], "title": src["title"],
                                 "reason": "duplicate page content (repeated snippet/excerpt)"})
                citations.append({"n": len(citations) + 1, **src}); continue
            seen_excerpts.add(ekey)
            src["source_type"] = _source_type(src.get("url", ""))
            src["source_label"] = _source_label(src.get("url", ""))
            try:
                src["quality"] = assess_source_quality(src, query)
            except Exception:
                src["quality"] = None
            citations.append({"n": len(citations) + 1, **src})

    def fresh(results):
        out = []
        for r in results or []:
            url = (r.get("url") or "").strip()
            if not url.startswith(("http://", "https://")):
                continue
            key, tkey = canonical_url(url), _norm_title(r.get("title"))
            if key in seen_keys or (tkey and len(tkey) > 8 and tkey in seen_titles):
                rejected.append({"url": url, "title": r.get("title", ""),
                                 "reason": "duplicate (canonical URL or normalized title)"})
                continue
            if len(seen_keys) >= MAX_CANDIDATES:
                break
            seen_keys.add(key)
            if tkey: seen_titles.add(tkey)
            out.append({"url": url, "title": _clean(r.get("title"), 200) or url,
                        "snippet": _clean(r.get("snippet"), 500),
                        "provider": r.get("provider", ""), "direct": bool(r.get("direct"))})
        return out

    if direct:
        process(fresh(direct))
    search_error = None
    empty_variants = 0
    seen_result_sets = set()
    for variant in variants:
        if fetched_count() >= max_sources or fetch_attempts >= MAX_FETCH:
            break
        if time.time() > _deadline:
            break  # hard budget: chat must not wait minutes for sources
        if citations and fetched_count() >= _enough and variant != variants[0]:
            break  # enough valid sources; do not burn more providers
        try:
            results, tried = search_fn(variant, MAX_CANDIDATES)
        except Exception as e:
            search_error = str(e)[:400]
            tried_all.append({"provider": "search", "ok": False, "error": search_error[:200],
                              "query": variant})
            break
        tried_all.extend({**t, "query": variant} for t in (tried or []))
        _set = frozenset(canonical_url(r.get("url", "")) for r in results or [])
        if _set not in seen_result_sets:
            seen_result_sets.add(_set); total_results += len(results or [])
        for r in results or []:
            if r.get("provider") and r["provider"] not in providers_used:
                providers_used.append(r["provider"])
        new = fresh(results)
        if not new:
            empty_variants += 1
            if empty_variants >= 2:
                break  # phrasings keep returning the same set — stop honestly
            continue
        empty_variants = 0
        process(new)
    _diag["existing_fetched"] = fetched_count()
    _diag["existing_rejected"] = len(rejected)
    # Live fault 2026-12-26: existing path fetched 1 irrelevant page,
    # so the old fetched==0 trigger never ran TinyFish. Run it when
    # accepted sources are insufficient (all fetched irrelevant, or
    # too few), still capped: <=2 searches + <=5 fetch URLs per call.
    if (not direct and fetched_count() < _enough
            and (_tinyfish_key() or _tinyfish_http is not None)
            and time.time() < _deadline + 15):
        _diag["tinyfish_attempted"] = True
        _tf_before = fetched_count()
        try:
            _tf_candidates = []
            for _v in (variants[:4 if _bd_exam_query(query) else 2] or [query]):
                _diag["tinyfish_searches"] += 1
                _tf_candidates.extend(_tinyfish_search(_v, 8, http=_tinyfish_http))
            _diag["tinyfish_search_results"] = len(_tf_candidates)
            _ranked_domains = []
            for _r in sorted(_tf_candidates,
                             key=lambda r: _candidate_rank(query, r)):
                if (_bd_exam_query(query) and _excluded_bd_exam_source(
                        _r.get("url", ""), _r.get("title", ""),
                        _r.get("snippet", ""))):
                    continue  # rejected domains never listed (Bundle4)
                _h = _host_of(_r.get("url", ""))
                if _h and _h not in _ranked_domains:
                    _ranked_domains.append(_h)
                if len(_ranked_domains) >= 5:
                    break
            _diag["tinyfish_candidate_domains"] = _ranked_domains
            # Bundle9 ROOT CAUSE (live 26 Dec 20:05, fetch 1->1):
            # fresh() drops every candidate whose canonical URL/title
            # was already seen in the existing-search path AND breaks
            # at MAX_CANDIDATES=20 seen keys. Existing variants fill
            # seen_keys, so ALL TinyFish candidates (teachers.gov.bd,
            # board articles) were discarded before TinyFetch; only
            # the injected official homepage was fetched. TinyFish
            # selection now dedupes within its own pool and allows
            # re-fetch of seen-but-not-accepted URLs (plain fetch
            # failed/irrelevant != TinyFetch text checked). Already
            # accepted URLs are excluded; gates unchanged post-fetch.
            _accepted_keys = {canonical_url(c.get("url", ""))
                              for c in citations if c.get("fetch_ok")}
            _tf_pool, _tf_seen = [], set()
            for r in _dedupe(_tf_candidates, 40):
                _url = (r.get("url") or "").strip()
                if not _url.startswith(("http://", "https://")):
                    continue
                _key = canonical_url(_url)
                if _key in _tf_seen or _key in _accepted_keys:
                    continue
                _tf_seen.add(_key)
                if (_bd_exam_query(query) and _excluded_bd_exam_source(
                        _url, r.get("title", ""), r.get("snippet", ""))):
                    rejected.append(
                        {"url": _url, "title": r.get("title", ""),
                         "reason": "not a Bangladesh board source "
                                   "(excluded SSC meaning)"})
                    continue
                _tf_pool.append({"url": _url,
                                 "title": _clean(r.get("title"), 200) or _url,
                                 "snippet": _clean(r.get("snippet"), 500),
                                 "provider": r.get("provider", ""),
                                 "direct": False})
                seen_keys.add(_key)
            _tf_pool.sort(key=lambda r: _candidate_rank(query, r))
            # Diversify fetch batch: max 2 per host, bare homepages
            # last (live pool was rajshahi/dhaka/sylhet homepages
            # crowding out articles). BD exam fetch batch 8 URLs in
            # one TinyFetch call (free limit 150/min, 1000/day).
            _tf_cap = 8 if _bd_exam_query(query) else 5
            _tf_fresh, _host_count = [], {}
            for _pass in (0, 1):
                for r in _tf_pool:
                    if len(_tf_fresh) >= _tf_cap or r in _tf_fresh:
                        continue
                    _host = _host_of(r["url"])
                    _is_home = (urlparse(r["url"]).path or "/") in ("", "/")
                    if _pass == 0 and _is_home:
                        continue
                    if _host_count.get(_host, 0) >= 2:
                        continue
                    _host_count[_host] = _host_count.get(_host, 0) + 1
                    _tf_fresh.append(r)
            if _bd_exam_query(query) and not any(
                    _official_bd_source(r["url"])
                    and (urlparse(r["url"]).path or "/") not in ("", "/")
                    for r in _tf_fresh):
                # No official article candidate: one official homepage
                # slot (Bundle8), replacing last non-official/non-news
                # candidate only when batch is full.
                _official = {"url": "https://dhakaeducationboard.gov.bd/",
                             "title": "Dhaka Education Board",
                             "snippet": "SSC HSC routine education board Bangladesh",
                             "provider": "Official board (direct)",
                             "direct": False}
                if canonical_url(_official["url"]) not in {
                        canonical_url(r["url"]) for r in _tf_fresh}:
                    if len(_tf_fresh) < _tf_cap:
                        _tf_fresh.append(_official)
                    elif _tf_fresh:
                        _tf_fresh[-1] = _official
            if _tf_fresh:
                _diag["tinyfish_fetch_urls"] = len(_tf_fresh)
                _tf_map = _tinyfish_fetch_map(
                    [r["url"] for r in _tf_fresh], http=_tinyfish_http)
                _diag["tinyfish_fetch_returned"] = sum(
                    1 for r in _tf_fresh
                    if _tf_lookup(_tf_map, r["url"]))
                if _tf_map:
                    def _tf_getter(url, timeout=5, headers=None):
                        hit = _tf_lookup(_tf_map, url)
                        if not hit:
                            raise ConnectionError("TinyFetch returned no text for this URL")
                        _raw = hit.get("text") or ""
                        if _is_challenge_text(_raw):
                            raise ConnectionError(
                                "TinyFetch challenge page (captcha/access denied)")
                        import html as _html
                        # Bundle8: chunk markdown into many <p> blocks.
                        # One giant <p> was truncated to 1200 chars by
                        # extract_page, losing routine text below nav.
                        _chunks, _cur = [], ""
                        for _line in _raw.splitlines():
                            if len(_cur) + len(_line) > 800 and _cur:
                                _chunks.append(_cur); _cur = ""
                            _cur += _line + " "
                        if _cur.strip():
                            _chunks.append(_cur)
                        class _Page:
                            status_code = 200
                            text = ("<html><head><title>"
                                    + _html.escape(hit.get("title") or "")
                                    + "</title></head><body>"
                                    + "".join("<p>" + _html.escape(c) + "</p>"
                                              for c in _chunks)
                                    + "</body></html>")
                        return _Page()
                    fetch_attempts = min(fetch_attempts, MAX_FETCH - len(_tf_fresh))
                    _saved_getter = getter
                    getter = _tf_getter
                    try:
                        process(_tf_fresh)
                    finally:
                        getter = _saved_getter
                    # Safety net: any citation still not fetch_ok but with
                    # TinyFetch text gets relevance-checked and upgraded.
                    # Bundle8: rescue on FULL TinyFetch text window,
                    # not only when fetched==0 and not first-4000 nav.
                    _rescued_keys = {canonical_url(c.get("url", ""))
                                     for c in citations if c.get("fetch_ok")}
                    for _c in citations:
                        if canonical_url(_c.get("url", "")) in _rescued_keys \
                                and not _c.get("fetch_ok"):
                            continue  # same URL already accepted via TF
                        _hit = _tf_lookup(_tf_map, _c.get("url"))
                        _needs_window = (not _c.get("fetch_ok") or (
                            _bd_exam_query(query) and not _has_date_evidence(
                                _norm_digits(_c.get("excerpt") or "").lower())))
                        if _hit and _needs_window and not _is_challenge_text(_hit.get("text") or ""):
                            _excerpt = _relevant_window(query, _hit.get("text") or "")
                            _ok, _hits = _relevant(query, _hit.get("title") or _c.get("title", ""), _excerpt, _c.get("url", ""))
                            if _ok and len(_excerpt) >= 120:
                                _rescued_keys.add(canonical_url(_c.get("url", "")))
                                _c.update(fetch_ok=True, excerpt=_excerpt,
                                          source_type=_source_type(_c.get("url", "")),
                                          source_label=_source_label(_c.get("url", "")),
                                          title=_hit.get("title") or _c.get("title"),
                                          # Bundle10: rescue must not erase
                                          # a date extract_page already found
                                          # (live t1 byline date lost -> None).
                                          published_date=(
                                              _hit.get("published_date")
                                              or _c.get("published_date")
                                              or extract_page(
                                                  "<html><body><p>"
                                                  + htmlmod.escape((_hit.get("text") or "")[:6000])
                                                  + "</p></body></html>"
                                              )["published_date"]),
                                          date_source=("page metadata/text" if (_hit.get("published_date") or _c.get("published_date")) else None),
                                          provider="TinyFish TinyFetch",
                                          fetch_error=None,
                                          paragraphs=[_excerpt],
                                          headings=[], statistics=[], quotes=[],
                                          author=_hit.get("author"),
                                          updated_date=None,
                                          excerpt_source="tinyfish markdown")
                                try:
                                    _c["quality"] = assess_source_quality(_c, query)
                                except Exception:
                                    _c["quality"] = None
                    if fetched_count() > 0 and "TinyFish TinySearch+TinyFetch" not in providers_used:
                        providers_used.append("TinyFish TinySearch+TinyFetch")
        except Exception:
            pass  # fallback must never break honest insufficient result
        _diag["tinyfish_accepted"] = max(0, fetched_count() - _tf_before)
    # Bundle10: BD exam + official accepted => low-trust secondary
    # aggregators (source_type other) are superseded, not displayed.
    # Their conflicting dates (alleducation 10 Apr live) must not sit
    # beside official consensus as equal evidence. Trusted BD news
    # stays, labelled secondary. No official => unchanged behaviour.
    if _bd_exam_query(query) and any(
            c["fetch_ok"] and _source_type(c.get("url", "")) == "official"
            for c in citations):
        for _c in citations:
            if _c["fetch_ok"] and _source_type(_c.get("url", "")) == "other":
                _c["fetch_ok"] = False
                rejected.append(
                    {"url": _c.get("url", ""), "title": _c.get("title", ""),
                     "reason": "secondary aggregator superseded by "
                               "official board/gov source"})
    # Bundle10 diagnostic: accepted/displayed domains exactly, in
    # display order with duplicates kept (teachers.gov.bd x2 live);
    # candidate domains stay separately labelled in UI.
    _diag["accepted_domains"] = [
        _host_of(c.get("url", "")) for c in citations if c["fetch_ok"]]
    _diag["reject_reasons"] = _reject_reason_counts(rejected)
    _diag["accepted_source_types"] = [
        c.get("source_type") or _source_type(c.get("url", ""))
        for c in citations if c["fetch_ok"]]
    base["retrieval_diagnostic"] = _diag
    base["providers_tried"] = tried_all
    base["search_results_count"] = total_results + len(direct)
    base["unique_sources_count"] = len(seen_keys)
    if direct and "Direct URL (user-supplied)" not in providers_used:
        providers_used.insert(0, "Direct URL (user-supplied)")
    provider = " + ".join(providers_used) or None
    base["provider"] = provider
    _diag["final_fetched"] = fetched_count()
    # Bundle8: 1 official or 1 trusted-news BD exam source (strict
    # gate passed) is usable evidence, labelled; generic research
    # still needs 3. Direct URL unchanged.
    _bd_strong = _bd_exam_query(query) and any(
        c["fetch_ok"] and (c.get("source_type") in ("official", "trusted_bd_news")
                           or _source_type(c.get("url", "")) in ("official", "trusted_bd_news"))
        for c in citations)
    _diag["insufficient"] = not (
        fetched_count() >= 3 or _bd_strong
        or (base["direct_urls"] and any(
            c["fetch_ok"] and c.get("direct") for c in citations)))
    # Diagnostic proof for live retest (counts + env boolean only,
    # never the key, never the query): shows whether TinyFish ran.
    logger.info(
        "research_retrieval existing_fetched=%d existing_rejected=%d "
        "tinyfish_env=%s tf_env_names=%s tinyfish_attempted=%s tf_searches=%d "
        "tf_results=%d tf_fetch_urls=%d tf_returned=%d tf_accepted=%d "
        "tf_domains=%s reject=%s final_fetched=%d insufficient=%s",
        _diag["existing_fetched"], _diag["existing_rejected"],
        _diag["tinyfish_env_present"],
        ",".join(_diag["tinyfish_env_names_present"]) or "-",
        _diag["tinyfish_attempted"],
        _diag["tinyfish_searches"], _diag["tinyfish_search_results"],
        _diag["tinyfish_fetch_urls"], _diag["tinyfish_fetch_returned"],
        _diag["tinyfish_accepted"],
        ",".join(_diag["tinyfish_candidate_domains"]) or "-",
        ",".join(f"{k}:{v}" for k, v in _diag["reject_reasons"].items() if v) or "-",
        _diag["final_fetched"], _diag["insufficient"])
    if not citations:
        return {**base, "live": False,
                "error": search_error or "Search returned no sources (offline, blocked, or no matches).",
                "summary": "Live research unavailable — no sources found, "
                           "so nothing was researched or fabricated."}
    # Bundle4: sources/citations returned to UI = ACCEPTED fetched only,
    # renumbered 1..N. Rejected/irrelevant pages (ssc.org.na live) must
    # never appear as numbered sources; they stay in rejected_sources.
    _accepted = [c for c in citations if c["fetch_ok"]]
    _renum = {c["n"]: i + 1 for i, c in enumerate(_accepted)}
    for _i, _c in enumerate(_accepted):
        _c["n"] = _i + 1
    verified = [{"n": c["n"], "title": c["title"], "url": c["url"],
                 "published_date": c["published_date"], "updated_date": c.get("updated_date"),
                 "author": c.get("author"), "headings": c.get("headings",[]),
                 "statistics": c.get("statistics",[]), "quotes": c.get("quotes",[]),
                 "passages": relevant_passages(query, c.get("paragraphs",[])),
                 "source_quality": c.get("quality"),
                 "source_type": c.get("source_type") or _source_type(c["url"]),
                 "source_label": c.get("source_label") or _source_label(c["url"]),
                 "fact_excerpt": " ".join(relevant_passages(query, c.get("paragraphs",[])))[:1500] or c["excerpt"][:500]}
                for c in _accepted]
    fetched = len(verified)
    insufficient = _diag["insufficient"]
    _contra = detect_contradictions(_accepted)
    return {**base, "live": True, "sources": _accepted, "citations": _accepted,
            "verified_facts": verified, "rejected_sources": rejected,
            "fetched_pages_count": fetched, "insufficient_evidence": insufficient,
            "contradictions": _contra,
            "confidence": ("insufficient evidence" if insufficient else
                           "moderate (deterministic evidence matching only)" if fetched >= 3 else "low"),
            "verification_method": VERIFY_METHOD,
            "engine": provider or "unknown provider",
            "error": None,
            "summary": ("Jotheshto bhalo source pawa jay nai, tai nishchit "
                        "uttor dewa jacche na. Ja pawa geche niche ache — "
                        "official jaygay check kore nishchit hon.")
                       if insufficient else None}


def quick_sources(query, max_n=3):
    """Chat-speed sources: Google News RSS first (real headlines, ~1s),
    snippet-only, NO page fetching. Deep research_live fetching 8 pages
    made Bangla news 12s search + slow model = 58s (19 Dec)."""
    variants = expand_query(query) or [query]
    for v in variants:
        try:
            out = _google_news(v, max_n + 2)
        except Exception:
            out = []
        out = [r for r in _dedupe(out, max_n + 2)
               if "wikipedia.org" not in r["url"] and "britannica.com" not in r["url"]]
        if out:
            return [{"title": r["title"], "url": r["url"],
                     "excerpt": r["snippet"], "snippet": r["snippet"]} for r in out[:max_n]]
    try:
        results, _ = search_web(variants[0], max_n + 2, merge=False)
    except Exception:
        return []
    results = [r for r in results if "wikipedia.org" not in r["url"]]
    return [{"title": r["title"], "url": r["url"], "excerpt": r["snippet"],
             "snippet": r["snippet"]} for r in results[:max_n]]
