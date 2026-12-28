# -*- coding: utf-8 -*-
"""정적 사이트 공용: 서식 도우미, 레이아웃, 파일 쓰기·사이트맵·검색 색인·링크 검증. 사이트별 값은 conf.py."""
import html, json, re, pathlib, urllib.parse, shutil, time, random
from conf import *

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "_site"
BASE = "https://%s" % DOMAIN
esc = html.escape
MAIL = "wooahouse02@gmail.com"

# ── 서식 ──
_JOSA = re.compile(r'(\S)((?:</[a-z]+>)*)(이\(가\)|은\(는\)|을\(를\)|과\(와\))')
_DIG = {"0": True, "1": True, "2": False, "3": True, "4": False, "5": False, "6": True, "7": True, "8": True, "9": False}
def _has_batchim(s, end):
    c = s[end]
    if c == ")":
        k = s.rfind("(", 0, end)
        return _has_batchim(s, k - 1) if k > 0 else False
    if c in _DIG: return _DIG[c]
    if "가" <= c <= "힣": return (ord(c) - 0xAC00) % 28 != 0
    if c.isascii() and c.isalpha(): return c in "lmnrLMNR"
    return False

def josa(t):
    def f(m):
        has = _has_batchim(m.string, m.start(1))
        pair = m.group(3)
        return m.group(1) + m.group(2) + (pair[0] if has else pair[2])
    return _JOSA.sub(f, t)

def q(path): return urllib.parse.quote(path, safe="/-_.~()")
def sl(s, n=40): return re.sub(r"[^0-9A-Za-z가-힣]+", "-", s).strip("-")[:n].strip("-") or "x"
def num(x): return "{:,}".format(x)

class Slugger:
    """같은 글자로 줄어드는 이름끼리 번호를 붙여 구분"""
    def __init__(self): self.used = set()
    def __call__(self, name, n=40):
        base = s = sl(name, n); i = 2
        while s.lower() in self.used: s = "%s-%d" % (base, i); i += 1
        self.used.add(s.lower())
        return s

def table(heads, rows, num_cols=()):
    th = "".join('<th%s>%s</th>' % (' class="num"' if i in num_cols else "", h) for i, h in enumerate(heads))
    body = "".join("<tr>%s</tr>" % "".join('<td%s>%s</td>' % (' class="num"' if i in num_cols else "", v) for i, v in enumerate(r)) for r in rows)
    return '<div class="tbl-wrap"><table class="tbl"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (th, body)

def chips(items): return '<div class="chips">%s</div>' % "".join('<a class="chip" href="%s">%s</a>' % (u, esc(t)) for t, u in items)
def h2(t): return '<h2 class="group-title">%s</h2>' % t
def lead(t): return '<p class="lead">%s</p>' % t
def head(h1, sub=""): return '<div class="page-head"><h1>%s</h1>%s</div>' % (h1, "<p>%s</p>" % sub if sub else "")
def note(): return '<p class="note">%s</p>' % DISCLAIMER

def ad():
    return ('<div class="ad-slot"><ins class="adsbygoogle" style="display:block" data-ad-client="ca-pub-6464921081676309" '
            'data-ad-slot="7080296704" data-ad-format="auto" data-full-width-responsive="true"></ins>'
            '<script>(adsbygoogle = window.adsbygoogle || []).push({});</script></div>')

COUPANG = ('<div class="coupang-partners" style="margin:36px auto 0;max-width:720px;padding:0 16px 8px;text-align:center;overflow-x:auto;">'
           '<script src="https://ads-partners.coupang.com/g.js"></script>'
           '<script>new PartnersCoupang.G({"id":980427,"trackingCode":"AF5600192","subId":"%s","template":"carousel","width":"680","height":"140"});</script>'
           '</div>') % SUBID
COUPANG_NOTE = '<p style="margin:6px 0 0;font-size:.7rem;opacity:.55;">이 페이지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</p>'

def search_box(placeholder):
    return ('<div class="search-box"><input id="q" type="search" autocomplete="off" placeholder="%s" aria-label="검색">'
            '<ul id="q-results" class="search-results"></ul></div><script src="/assets/js/search.js" defer></script>') % esc(placeholder)

def layout(path, title, desc, body, faq=None, crumbs=None, coupang=False, noindex=False):
    canon = BASE + q(path)
    title, desc, body = josa(title), josa(desc), josa(body)
    if faq: faq = [(josa(a), josa(b)) for a, b in faq]
    full_title = title if (SITE in title or path == "/") else title + " | " + SITE
    ld = []
    if crumbs:
        ld.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + q(u)} for i, (n, u) in enumerate(crumbs)]})
    if faq:
        ld.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in faq]})
    ld_html = "".join('<script type="application/ld+json">%s</script>' % json.dumps(x, ensure_ascii=False).replace("</", "<\\/") for x in ld)
    nav = "".join('<a href="%s">%s</a>' % (u, n) for n, u in NAV)
    crumb_html = ""
    if crumbs:
        crumb_html = '<nav class="breadcrumb" aria-label="위치">' + ' <span>›</span> '.join(
            ('<a href="%s">%s</a>' % (u, esc(n))) if i < len(crumbs) - 1 else '<span>%s</span>' % esc(n) for i, (n, u) in enumerate(crumbs)) + '</nav>'
    faq_html = ""
    if faq:
        faq_html = '<div class="faq-block"><h2>자주 묻는 질문</h2>' + "".join(
            '<details><summary>%s</summary><p>%s</p></details>' % (esc(a), esc(b)) for a, b in faq) + '</div>'
    naver = '<meta name="naver-site-verification" content="%s" />' % NAVER_TOKEN if NAVER_TOKEN else ""
    robots = '<meta name="robots" content="noindex,follow">' if noindex else ""
    related = "".join('<a href="%s" style="display:inline-block;padding:6px 12px;border:1px solid rgba(128,128,128,.35);border-radius:999px;font-size:.88rem;text-decoration:none;color:inherit">%s</a>' % (u, t) for t, u in RELATED)
    return """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
%(naver)s%(robots)s
<link rel="canonical" href="%(canon)s">
<meta property="og:type" content="website">
<meta property="og:title" content="%(title)s">
<meta property="og:description" content="%(desc)s">
<meta property="og:url" content="%(canon)s">
<meta property="og:site_name" content="%(site)s">
<meta property="og:image" content="%(base)s/assets/og-image.png">
<meta name="twitter:card" content="summary_large_image">
<link href="https://fonts.googleapis.com/css2?family=Pretendard:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/css/main.css?v=1">
<script async src="https://www.googletagmanager.com/gtag/js?id=G-9ZGENFSXWC"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());gtag('config','G-9ZGENFSXWC');</script>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-6464921081676309" crossorigin="anonymous"></script>
%(ld)s
</head>
<body>
<header class="site-header"><div class="header-inner">
<a href="/" class="site-logo"><span class="logo-icon">%(emoji)s</span><span class="logo-text">%(site)s</span></a>
<nav class="header-nav">%(nav)s</nav></div></header>
<script src="/assets/js/wooa-sites-bar.js"></script>
<script src="/assets/js/ad-dev-placeholder.js"></script>
<main class="site-main">
<div class="page-with-sidebar">
<div class="cal-page">
%(crumb)s
%(body)s
%(faq)s
</div>
<aside class="tool-sidebar"></aside>
</div>
</main>
<script src="/assets/js/wooa-sidebar.js"></script>
%(coupang)s
<section class="wooa-related" style="max-width:1100px;margin:32px auto 8px;padding:0 16px"><h2 style="font-size:1.05rem;margin:0 0 10px">함께 보면 좋은 우아하우스 서비스</h2><div style="display:flex;flex-wrap:wrap;gap:8px">%(related)s</div></section>
<footer class="site-footer"><div class="footer-inner">
<p class="footer-disclaimer">%(disclaimer)s</p>
<p class="footer-links"><a href="https://wooahouse.com">WooaHouse</a> · <a href="/about/">데이터 설명</a> · <a href="/privacy/">개인정보처리방침</a></p>
<p class="copyright">&copy; 2026 %(site)s · WooaHouse. All rights reserved.</p>
%(cnote)s
</div></footer>
</body>
</html>
""" % dict(title=esc(full_title), desc=esc(desc), naver=naver, robots=robots, canon=canon, base=BASE, ld=ld_html, nav=nav,
           site=SITE, emoji=EMOJI, crumb=crumb_html, body=body, faq=faq_html, related=related, disclaimer=DISCLAIMER,
           coupang=COUPANG if coupang else "", cnote=COUPANG_NOTE if coupang else "")

# ── 쓰기 ──
WRITTEN = []
def write(path, html_text, prio="0.6", sitemap=True):
    out = OUT / path.strip("/") / "index.html" if path != "/" else OUT / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html_text, encoding="utf-8")
    if sitemap: WRITTEN.append((path, prio))

def page(path, title, desc, body, faq=None, crumbs=None, prio="0.6", coupang=False, sitemap=True):
    write(path, layout(path, title, desc, body, faq, crumbs, coupang=coupang), prio, sitemap)

def paged(path, items, per, render, prio="0.5"):
    """목록이 길면 /path/, /path/2/ … 로 나눠 쓴다. render(묶음, 쪽, 전체쪽, 쪽번호html, 경로)"""
    total = max(1, (len(items) + per - 1) // per)
    def url(n): return path if n == 1 else "%s%d/" % (path, n)
    for n in range(1, total + 1):
        nav = ""
        if total > 1:
            span = [x for x in range(1, total + 1) if x in (1, total) or abs(x - n) <= 4]
            parts, prev = [], 0
            for x in span:
                if x - prev > 1: parts.append('<span class="chip">…</span>')
                parts.append('<a class="chip%s" href="%s">%d</a>' % (" active" if x == n else "", url(x), x))
                prev = x
            nav = '<div class="chips pager">%s</div>' % "".join(parts)
        render(items[(n - 1) * per:n * per], n, total, nav, url(n))

def static_files(search_index, about_html, privacy_extra=""):
    shutil.copytree(ROOT / "assets", OUT / "assets", dirs_exist_ok=True)
    for nf in ROOT.glob("naver*.html"): shutil.copy(nf, OUT / nf.name)
    (OUT / "assets" / "search.json").write_text(json.dumps(search_index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    page("/about/", "데이터 설명 — 출처와 한계", "%s 데이터 출처와 정리 방법, 한계." % SITE,
         head("데이터 설명", "정보의 출처와 한계") + about_html + h2("📬 문의·정정") + lead('오류 제보와 삭제·정정 요청은 <a href="mailto:%s">%s</a> 으로 보내 주세요.' % (MAIL, MAIL)),
         crumbs=[("홈", "/"), ("데이터 설명", "/about/")], prio="0.4")
    body = head("개인정보처리방침") + lead("%s(%s, 이하 “서비스”)은 회원가입·로그인을 요구하지 않으며 이용자의 개인정보를 직접 수집하지 않습니다." % (SITE, DOMAIN)) + \
        "<h3>자동 수집 정보</h3>" + lead('서비스 개선을 위해 Google Analytics로 방문자 수·페이지뷰 등 익명 통계를 수집하며, Google AdSense와 쿠팡 파트너스는 맞춤 광고를 위해 쿠키를 사용할 수 있습니다. 쿠키는 브라우저 설정에서 비활성화할 수 있습니다. (<a href="https://policies.google.com/privacy">Google 개인정보처리방침</a>, <a href="https://policies.google.com/technologies/ads">Google 광고 정책</a>)') + \
        "<h3>쿠팡 파트너스</h3>" + lead("일부 페이지에는 쿠팡 파트너스 활동의 일환으로 광고가 포함되어 있으며 이에 따른 수수료를 제공받을 수 있습니다.") + privacy_extra + \
        "<h3>문의</h3>" + lead('<a href="mailto:%s">%s</a>' % (MAIL, MAIL)) + '<p class="note">최종 수정일: 2026년 12월 28일</p>'
    page("/privacy/", "개인정보처리방침", "%s 개인정보처리방침" % SITE, body, crumbs=[("홈", "/"), ("개인정보처리방침", "/privacy/")], sitemap=False)
    (OUT / "404.html").write_text(layout("/404.html", "페이지를 찾을 수 없습니다", "요청한 페이지를 찾을 수 없습니다.",
        head("페이지를 찾을 수 없습니다") + chips([("홈", "/")] + [(n, u) for n, u in NAV]), noindex=True), encoding="utf-8")
    (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % BASE, encoding="utf-8")
    (OUT / "CNAME").write_text(DOMAIN + "\n", encoding="utf-8")
    (OUT / "ads.txt").write_text("google.com, pub-6464921081676309, DIRECT, f08c47fec0942fa0\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")

def write_sitemaps():
    today = time.strftime("%Y-%m-%d"); per = 40000
    chunks = [WRITTEN[i:i + per] for i in range(0, len(WRITTEN), per)]
    for n, ch in enumerate(chunks, 1):
        urls = "".join("<url><loc>%s%s</loc><lastmod>%s</lastmod><priority>%s</priority></url>" % (BASE, q(p), today, pr) for p, pr in ch)
        (OUT / ("sitemap-%d.xml" % n)).write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>\n' % urls, encoding="utf-8")
    idx = "".join("<sitemap><loc>%s/sitemap-%d.xml</loc><lastmod>%s</lastmod></sitemap>" % (BASE, n, today) for n in range(1, len(chunks) + 1))
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</sitemapindex>\n' % idx, encoding="utf-8")

def verify(sample=3000):
    """허브 + 표본 페이지의 내부 링크가 실제 파일로 있는지 확인. 깨진 링크가 있으면 실패 처리."""
    def fp(u):
        u = urllib.parse.unquote(u)
        return OUT / u.lstrip("/") if not u.endswith("/") else OUT / u.strip("/") / "index.html"
    random.seed(7)
    paths = [p for p, _ in WRITTEN]
    smp = paths if len(paths) <= sample else paths[:200] + random.sample(paths, sample)
    bad, seen = [], {}
    for p in smp:
        for h in re.findall(r'href="(/[^"#?]*)', fp(p).read_text(encoding="utf-8")):
            if h not in seen: seen[h] = fp(h).exists()
            if not seen[h]: bad.append((p, h))
    size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
    print("sample pages", len(smp), "links", len(seen), "broken", len(bad), bad[:5])
    print("total size MB", size // 1048576)
    if bad: raise SystemExit("깨진 링크 %d개" % len(bad))
