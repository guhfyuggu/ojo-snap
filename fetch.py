import json, os, re, sys, time, urllib.parse, urllib.request

BASE = "https://myseed.sbs"
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")

CATS = {
    "foreign-movies": "/category/foreign-movies/",
    "arabic-movies": "/category/arabic-movies/",
    "dubbed-movies": "/category/dubbed-movies/",
    "animation-movies": "/category/animation-movies/",
    "turkish-movies": "/category/turkish-movies/",
    "asian-movies": "/category/asian-movies/",
    "indian-movies": "/category/indian-movies/",
    "arabic-series": "/category/arabic-series/",
    "turkish-series": "/category/turkish-series/",
    "dubbed-series": "/category/dubbed-series/",
    "cartoon-series": "/category/cartoon-series/",
}
PAGES = int(os.environ.get("SNAP_PAGES", "12"))

CARD_RE = re.compile(r'<a href="(https://myseed\.sbs/[^"]+)" title="([^"]*)" class="movie__block')
IMG_RE = re.compile(r'<img[^>]+(?:src|data-src|data-lazy-src|data-original)="([^"]+)"')


def get(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "accept": "text/html"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception as e:
            last = e
            time.sleep(1.5 * (i + 1))
    print("fail", url, repr(last)[:120], file=sys.stderr)
    return ""


def cards(html, limit=60):
    out, seen = [], set()
    for m in CARD_RE.finditer(html):
        path = urllib.parse.urlparse(m.group(1)).path
        title = re.sub(r"\s+", " ", m.group(2)).strip()
        if not path or not title or path in seen:
            continue
        block = html[m.start():m.start() + 1400]
        im = IMG_RE.search(block)
        poster = im.group(1) if im else ""
        if poster.startswith("http://"):
            poster = "https://" + poster[7:]
        ym = re.search(r"\b(19|20)\d{2}\b", title)
        year = int(ym.group(0)) if ym else 0
        kind = "series" if ("/selary/" in path or "مسلسل" in title) else "movie"
        seen.add(path)
        out.append({"id": path, "title": title, "year": year, "poster": poster, "kind": kind})
        if len(out) >= limit:
            break
    return out


def main():
    os.makedirs("pages", exist_ok=True)
    report = {}
    for cat, path in CATS.items():
        merged, seen = [], set()
        for page in range(1, PAGES + 1):
            url = BASE + path + (f"page/{page}/" if page > 1 else "")
            html = get(url)
            if not html:
                continue
            for c in cards(html):
                if c["id"] in seen:
                    continue
                seen.add(c["id"])
                merged.append(c)
            time.sleep(0.8)
        old = f"pages/{cat}.json"
        if not merged and os.path.exists(old):
            print("keep-old", cat)
            report[cat] = "kept-old"
            continue
        with open(old, "w", encoding="utf-8") as f:
            json.dump({"cat": cat, "at": int(time.time()), "count": len(merged), "cards": merged}, f, ensure_ascii=False)
        report[cat] = len(merged)
        print(cat, len(merged))
    with open("pages/_index.json", "w", encoding="utf-8") as f:
        json.dump({"at": int(time.time()), "cats": report}, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
