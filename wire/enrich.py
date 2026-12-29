"""Give the curator something real to read, and every story a real picture.

For each candidate this adds:
  text   up to ~3,000 characters of source text (feed body, README, or the article page)
  image  the publisher's own share image

Ground rules
  * Prefer what the publisher already syndicates (full feed body, official JSON, a repo's README).
  * Only open a web page if its robots.txt lets a generic reader in AND doesn't turn Anthropic's crawlers
    away. Those sites still get in through their own feed text, nothing more.
  * `text` is never committed: this repo is public and the articles aren't ours. fetch.py writes it to
    data/fulltext/ (gitignored), curate.py reads it in the same job, and the page links to the source.
  * Everything here is best effort. A dead page just means a shorter `text`.
"""
from __future__ import annotations

import html
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests

from .common import clean_text

UA = "DadNickWire/1.0 (weekly family digest)"
TEXT_LIMIT = 3000
MAX_IMAGE_BYTES = 700_000  # it's read on a phone; a lead photo should be ~150 KB
AI_AGENTS = ("ClaudeBot", "anthropic-ai", "Claude-Web", "Claude-SearchBot")

_robots: dict[str, RobotFileParser | None] = {}


def _get(url: str, timeout: int = 12, **kw) -> requests.Response:
    r = requests.get(url, headers={"User-Agent": UA, "Accept": "*/*"}, timeout=timeout, **kw)
    r.raise_for_status()
    return r


def may_read(url: str) -> bool:
    """robots.txt check. Unreachable robots.txt = allowed, the usual convention."""
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.netloc:
        return False
    host = f"{p.scheme}://{p.netloc}"
    if host not in _robots:
        rp = RobotFileParser()
        try:
            r = requests.get(host + "/robots.txt", headers={"User-Agent": UA}, timeout=8)
            body = r.text if r.ok else ""
            rp.parse(body.splitlines())
            rp.no_ai = bool(re.search(r"(?im)^content-signal:.*ai-input\s*=\s*no", body))
        except requests.RequestException:
            rp.parse([])
            rp.no_ai = False
        _robots[host] = rp
    rp = _robots[host]
    if rp.no_ai or not rp.can_fetch(UA, url):
        return False
    return all(rp.can_fetch(a, url) for a in AI_AGENTS)


# ---------------------------------------------------------------- page parsing
_META = re.compile(r"<meta\b[^>]*>", re.I)


def _attr(tag: str, name: str) -> str | None:
    m = re.search(rf"""\b{name}\s*=\s*("([^"]*)"|'([^']*)')""", tag, re.I)
    return html.unescape(m.group(2) if m.group(2) is not None else m.group(3)) if m else None


def meta(page: str, *names: str) -> str | None:
    found = {}
    for tag in _META.findall(page):
        key = (_attr(tag, "property") or _attr(tag, "name") or "").lower()
        if key in names and _attr(tag, "content"):
            found.setdefault(key, _attr(tag, "content"))
    return next((found[n] for n in names if n in found), None)


def paragraphs(page: str) -> str:
    """Readable text: the <p>s inside <article>/<main> when there is one. Good enough for a blurb."""
    page = re.sub(r"(?is)<(script|style|nav|footer|header|aside|form|noscript)\b.*?</\1>", " ", page)
    m = re.search(r"(?is)<article\b.*?</article>", page) or re.search(r"(?is)<main\b.*?</main>", page)
    ps = re.findall(r"(?is)<p\b[^>]*>(.*?)</p>", m.group(0) if m else page)
    ps = [clean_text(p, 1200) for p in ps]
    return " ".join(p for p in ps if len(p) > 50)


def read_page(url: str) -> tuple[str, str | None]:
    r = _get(url)
    if "html" not in r.headers.get("content-type", ""):
        return "", None
    if "charset" not in r.headers.get("content-type", ""):
        r.encoding = "utf-8"  # requests would guess latin-1 and mangle every dash
    page = r.text[:900_000]
    img = meta(page, "og:image", "og:image:url", "twitter:image")
    desc = meta(page, "og:description", "description") or ""
    body = paragraphs(page)
    text = body if desc[:60] in body else f"{desc} {body}"
    return clean_text(text, TEXT_LIMIT), urljoin(r.url, img) if img else None


# ---------------------------------------------------------------- per-source tricks
_GH = re.compile(r"https://github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?/?$")


def read_github(owner: str, repo: str) -> tuple[str, str | None]:
    text = ""
    try:
        md = _get(f"https://raw.githubusercontent.com/{owner}/{repo}/HEAD/README.md").text
        md = re.sub(r"(?s)```.*?```|<!--.*?-->|<[^>]+>", " ", md)
        md = re.sub(r"!\[[^\]]*\]\([^)]*\)|\[!\[.*?\]\([^)]*\)\]\([^)]*\)", " ", md)
        md = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", md)
        text = clean_text(re.sub(r"[#*`|>]+|-{3,}", " ", md), TEXT_LIMIT)
    except requests.RequestException:
        pass
    return text, f"https://opengraph.githubassets.com/1/{owner}/{repo}"  # GitHub's own share card


_YT_JUNK = re.compile(
    r"(?i)https?://|patreon|sponsor|subscribe|instagram|merch|discount|promo|kickstarter|pre-?order|sign up|"
    r"special thanks|supporters|music|follow|licens|copyright|▀|free trial|% off|t-shirt|sticker"
)


def youtube_text(desc: str) -> str:
    """Video descriptions are half sponsor links. Keep the sentences that say something."""
    lines = [ln.strip() for ln in (desc or "").splitlines()]
    return clean_text(" ".join(ln for ln in lines if len(ln) > 25 and not _YT_JUNK.search(ln)), TEXT_LIMIT)


def image_ok(url: str | None) -> bool:
    """A real, reasonably sized picture. Phones pay for every byte."""
    if not url or not url.startswith("https://") or re.search(r"avatars\.githubusercontent|favicon|/logo", url):
        return False
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=10, stream=True)
        kind, size = r.headers.get("content-type", ""), int(r.headers.get("content-length") or 0)
        if not size:  # chunked: count, but stop at the cap
            for chunk in r.iter_content(65536):
                size += len(chunk)
                if size >= MAX_IMAGE_BYTES:
                    break
        r.close()
        return r.ok and kind.startswith("image/") and "svg" not in kind and size < MAX_IMAGE_BYTES
    except (requests.RequestException, ValueError):
        return False


def slim(url: str | None) -> str | None:
    """Ask for a phone-sized copy where the host offers one. Returns None if there's no usable picture."""
    if not url:
        return None
    tries = [url]
    if "/wp-content/uploads/" in url or "cdn.shopify.com" in url:  # WordPress and Shopify both resize on request
        base = url.split("?")[0]
        tries = [f"{base}?w=1200" if "/wp-content/" in url else f"{url}{'&' if '?' in url else '?'}width=1200", url]
    return next((u for u in tries if image_ok(u)), None)


def enrich_one(it: dict) -> dict:
    url, images = it["url"], list(it.pop("images", []) or [])
    text = it.get("text") or ""
    if it.get("image"):
        images.insert(0, it["image"])
    try:
        # A Show HN text post points at its own comments; the project link is inside the post.
        target = url
        if "news.ycombinator.com" in url:
            m = re.search(r"https?://(?!news\.ycombinator)[^\s\"<>)]+", text)
            target = m.group(0).rstrip(".,") if m else url
            it["project_url"] = target if m else None
        gh = _GH.match(target)
        if gh:
            t, img = read_github(*gh.groups())
            text, images = (t if len(t) > len(text) else text), images + [img]
        elif "youtube.com" in url or "minecraft.wiki" in url:
            pass  # description / official patch notes are all we may use
        elif (len(text) < 900 or not images) and "news.ycombinator" not in target and may_read(target):
            t, img = read_page(target)
            text = t if len(t) > len(text) + 200 else text
            images = ([img] if img else []) + images
    except Exception as ex:  # noqa: BLE001 - one strange page must never cost us the issue
        print(f"    (thin: {it['title'][:50]}: {type(ex).__name__})")
    it["text"] = clean_text(text, TEXT_LIMIT)
    it["image"] = next((s for s in (slim(u) for u in dict.fromkeys(images)) if s), None)
    return it


def enrich(items: list[dict]) -> list[dict]:
    with ThreadPoolExecutor(8) as ex:
        return list(ex.map(enrich_one, items))
