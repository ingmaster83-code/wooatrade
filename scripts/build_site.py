# -*- coding: utf-8 -*-
"""우아무역 정적 사이트 생성기 → _site/.  사용: python scripts/build_site.py  (data/trade.json.gz 필요)"""
import sys, json, gzip, shutil, time, collections, pathlib
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import *

D = json.loads(gzip.decompress((ROOT / "data" / "trade.json.gz").read_bytes()).decode("utf-8"))
ASOF = (ROOT / "data" / "asof.txt").read_text().strip()
MONTHS = D["months"]
LAST = MONTHS[-1]                       # 'YYYY.MM'
LY, LM = int(LAST[:4]), int(LAST[5:])
YEARS = sorted({m[:4] for m in MONTHS})
YI = {y: [i for i, m in enumerate(MONTHS) if m[:4] == y] for y in YEARS}
CUR = YI[str(LY)]                       # 올해 누계
PREV = [i for i, m in enumerate(MONTHS) if int(m[:4]) == LY - 1 and int(m[5:]) <= LM]   # 지난해 같은 기간
R12 = list(range(len(MONTHS) - 12, len(MONTHS)))
PERIOD = "%d년 1~%d월" % (LY, LM) if LM > 1 else "%d년 1월" % LY

CHAP = dict(x.split(":", 1) for x in """01:살아 있는 동물|02:육과 식용 설육|03:어류·갑각류·연체동물|04:낙농품·알·꿀|05:기타 동물성 생산품|06:산 나무·화초|07:채소|08:과실·견과류|09:커피·차·향신료|10:곡물|11:제분공업 생산품|12:채유용 종자·약용식물|13:수지·식물성 엑스|14:식물성 편조 재료|15:동식물성 유지|16:육·어류 조제품|17:당류·설탕과자|18:코코아와 조제품|19:곡물 조제품·베이커리|20:채소·과실 조제품|21:기타 조제 식료품|22:음료·주류·식초|23:식품 잔재물·사료|24:담배|25:소금·황·토석·시멘트|26:광·슬랙·회|27:광물성 연료·석유|28:무기화학품|29:유기화학품|30:의료용품(의약품)|31:비료|32:염료·안료·페인트|33:향료·화장품|34:비누·세제·왁스|35:단백질계 물질·접착제·효소|36:화약류·성냥|37:사진·영화용 재료|38:기타 화학공업 생산품|39:플라스틱과 그 제품|40:고무와 그 제품|41:원피·가죽|42:가죽제품·가방|43:모피·인조모피|44:목재와 목제품|45:코르크|46:짚·조물 세공품|47:펄프|48:지·판지와 그 제품|49:인쇄서적·신문|50:견|51:양모·동물의 털|52:면|53:기타 식물성 방직섬유|54:인조필라멘트|55:인조스테이플섬유|56:워딩·펠트·끈|57:양탄자·바닥깔개|58:특수 직물·레이스·자수|59:침투·도포한 방직용 섬유|60:편물|61:의류(편직)|62:의류(직물)|63:기타 섬유제품·중고의류|64:신발|65:모자|66:우산·지팡이|67:조제 깃털·조화·가발|68:돌·시멘트·석면 제품|69:도자제품|70:유리와 유리제품|71:귀석·귀금속·장신구|72:철강|73:철강 제품|74:구리와 그 제품|75:니켈과 그 제품|76:알루미늄과 그 제품|78:납과 그 제품|79:아연과 그 제품|80:주석과 그 제품|81:기타 비금속|82:비금속제 공구·칼붙이|83:각종 비금속 제품|84:기계류·보일러·컴퓨터|85:전기기기·전자제품|86:철도차량|87:자동차·자전거와 부분품|88:항공기·우주선|89:선박|90:광학·의료·정밀기기|91:시계|92:악기|93:무기·총포탄|94:가구·침구·조명|95:완구·게임·운동용구|96:잡품|97:예술품·골동품|98:특수 분류|99:기타""".split("|"))

def money(v):
    sign = "-" if v < 0 else ""; v = abs(v)
    if v >= 100_000_000: return "%s%s억 달러" % (sign, "{:,.1f}".format(v / 100_000_000))
    if v >= 10_000: return "%s%s만 달러" % (sign, num(int(round(v / 10_000))))
    return "%s%s달러" % (sign, num(int(v)))

def change(a, b):
    if not b: return "-"
    r = (a - b) / b * 100
    return "%s%.1f%%" % ("+" if r > 0 else "", r)

def agg(data, idx, col):
    return sum(data[str(i)][col] for i in idx if str(i) in data)

ITEMS = {c: (n or "이름 미상", d) for c, (n, d) in D["items"].items() if d}
HEAD = collections.defaultdict(list)
for c in ITEMS: HEAD[c[:4]].append(c)
CH = collections.defaultdict(list)
for h in HEAD: CH[h[:2]].append(h)

def vol(c, idx=R12): return agg(ITEMS[c][1], idx, 0) + agg(ITEMS[c][1], idx, 1)
def plain(n): return n.strip() not in ("기타", "기타의 것", "그 밖의 것", "-", "이름 미상")
HLABEL = {}
for h, cs in HEAD.items():
    named = [c for c in cs if plain(ITEMS[c][0])]
    HLABEL[h] = ITEMS[max(named, key=vol)][0] if named else CHAP.get(h[:2], "기타 품목")

def title_of(c):
    n = ITEMS[c][0]
    if plain(n): return n
    return "%s 관련 기타 품목" % HLABEL[c[:4]][:30]

def ipath(c): return "/hs/%s/" % c
def hpath(h): return "/heading/%s/" % h
def chpath(k): return "/chapter/%s/" % k
def alink(u, t): return '<a href="%s">%s</a>' % (u, esc(t))
def dotted(c): return "%s.%s-%s" % (c[:4], c[4:6], c[6:])

def item_row(c, idx=CUR):
    d = ITEMS[c][1]
    return [alink(ipath(c), title_of(c)[:60]), c, money(agg(d, idx, 0)), money(agg(d, idx, 1))]

def page_item(c):
    name, d = ITEMS[c]; t = title_of(c); h, k = c[:4], c[:2]
    ex, im = agg(d, CUR, 0), agg(d, CUR, 1); pex, pim = agg(d, PREV, 0), agg(d, PREV, 1)
    body = head("%s 수출입 실적" % esc(t), "HS코드 %s · %s" % (dotted(c), esc(CHAP.get(k, "기타"))))
    intro = "HS코드 <b>%s</b> <b>%s</b>의 %s 수출액은 <b>%s</b>, 수입액은 <b>%s</b>이며 무역수지는 <b>%s</b>입니다." % (c, esc(t), PERIOD, money(ex), money(im), money(ex - im))
    if pex or pim: intro += " 지난해 같은 기간보다 수출은 %s, 수입은 %s입니다." % (change(ex, pex), change(im, pim))
    body += lead(intro) + ad()
    rows = []
    for y in reversed(YEARS):
        e, i = agg(d, YI[y], 0), agg(d, YI[y], 1)
        rows.append(["%s년%s" % (y, " (1~%d월)" % LM if int(y) == LY and LM < 12 else ""), money(e), money(i), money(e - i)])
    body += h2("📅 연도별 수출입") + table(["연도", "수출액", "수입액", "무역수지"], rows, (1, 2, 3))
    mrows = [[MONTHS[i], money(d[str(i)][0]), money(d[str(i)][1]), num(d[str(i)][2]) + " kg", num(d[str(i)][3]) + " kg"]
             for i in range(len(MONTHS) - 1, max(-1, len(MONTHS) - 25), -1) if str(i) in d]
    if mrows: body += h2("📈 최근 24개월 월별 실적") + table(["월", "수출액", "수입액", "수출 중량", "수입 중량"], mrows, (1, 2, 3, 4))
    ew, iw = agg(d, R12, 2), agg(d, R12, 3)
    unit = []
    if ew: unit.append(["수출 평균 단가", "%.2f 달러/kg" % (agg(d, R12, 0) / ew)])
    if iw: unit.append(["수입 평균 단가", "%.2f 달러/kg" % (agg(d, R12, 1) / iw)])
    if unit: body += h2("⚖️ 최근 12개월 평균 단가") + table(["구분", "kg당 금액"], unit, (1,))
    sib = sorted((x for x in HEAD[h] if x != c), key=vol, reverse=True)[:15]
    if sib: body += h2("🔁 같은 호(%s)의 다른 품목" % h) + table(["품목", "HS코드", "%s 수출" % PERIOD, "%s 수입" % PERIOD], [item_row(x) for x in sib], (2, 3))
    body += chips([("%s호 전체" % h, hpath(h)), ("제%s류 %s" % (k, CHAP.get(k, "기타")), chpath(k))]) + note()
    p = ipath(c)
    page(p, "%s HS코드 %s — 수출입 실적" % (t[:40], c), "HS코드 %s %s의 수출액·수입액·무역수지. %s 수출 %s, 수입 %s." % (c, t[:50], PERIOD, money(ex), money(im)),
         body, crumbs=[("홈", "/"), ("부(류)별", "/chapter/"), ("제%s류" % k, chpath(k)), ("%s호" % h, hpath(h)), (c, p)], prio="0.4")

def page_heading(h):
    k = h[:2]; cs = sorted(HEAD[h], key=vol, reverse=True)
    ex = sum(agg(ITEMS[c][1], CUR, 0) for c in cs); im = sum(agg(ITEMS[c][1], CUR, 1) for c in cs)
    yr = []
    for y in reversed(YEARS):
        e = sum(agg(ITEMS[c][1], YI[y], 0) for c in cs); i = sum(agg(ITEMS[c][1], YI[y], 1) for c in cs)
        yr.append(["%s년%s" % (y, " (1~%d월)" % LM if int(y) == LY and LM < 12 else ""), money(e), money(i), money(e - i)])
    label = HLABEL[h][:40]
    body = head("HS %s호 — %s 등" % (h, esc(label)), "제%s류 %s" % (k, esc(CHAP.get(k, "기타")))) + \
        lead("HS <b>%s</b>호에 속한 %d개 품목의 %s 수출액 합계는 <b>%s</b>, 수입액 합계는 <b>%s</b>입니다." % (h, len(cs), PERIOD, money(ex), money(im))) + ad() + \
        h2("📅 연도별 합계") + table(["연도", "수출액", "수입액", "무역수지"], yr, (1, 2, 3)) + \
        h2("📦 품목(10자리) 목록") + table(["품목", "HS코드", "%s 수출" % PERIOD, "%s 수입" % PERIOD], [item_row(c) for c in cs], (2, 3)) + note()
    page(hpath(h), "HS %s호 %s 수출입 실적" % (h, label), "HS %s호(%s 등) %d개 품목의 수출액과 수입액." % (h, label, len(cs)), body,
         crumbs=[("홈", "/"), ("부(류)별", "/chapter/"), ("제%s류" % k, chpath(k)), ("%s호" % h, hpath(h))], prio="0.5")

def sums(codes, idx):
    return sum(agg(ITEMS[c][1], idx, 0) for c in codes), sum(agg(ITEMS[c][1], idx, 1) for c in codes)

def chapters():
    rows = []
    for k in sorted(CH):
        hs = sorted(CH[k])
        codes = [c for h in hs for c in HEAD[h]]
        ex, im = sums(codes, CUR)
        hrows = []
        for h in hs:
            e, i = sums(HEAD[h], CUR)
            hrows.append([alink(hpath(h), "%s호 %s 등" % (h, HLABEL[h][:40])), num(len(HEAD[h])), money(e), money(i)])
        name = CHAP.get(k, "기타")
        body = head("제%s류 %s 수출입" % (k, esc(name)), "HS 2자리 분류") + \
            lead("HS 제%s류(%s)의 %s 수출액은 <b>%s</b>, 수입액은 <b>%s</b>입니다." % (k, esc(name), PERIOD, money(ex), money(im))) + ad() + \
            table(["호(4자리)", "품목 수", "수출액", "수입액"], hrows, (1, 2, 3)) + note()
        page(chpath(k), "%s 수출입 통계 (HS 제%s류)" % (name, k), "HS 제%s류 %s의 호별 수출액·수입액." % (k, name), body,
             crumbs=[("홈", "/"), ("부(류)별", "/chapter/"), ("제%s류" % k, chpath(k))], prio="0.6")
        rows.append([alink(chpath(k), "제%s류 %s" % (k, name)), money(ex), money(im)])
    body = head("HS 류별 수출입 통계", PERIOD + " 누계") + search_box("품목명 또는 HS코드 검색") + ad() + table(["류", "수출액", "수입액"], rows, (1, 2)) + note()
    page("/chapter/", "HS코드 류(2자리)별 수출입 통계 목록", "HS코드 97개 류별 수출액과 수입액.", body, crumbs=[("홈", "/"), ("부(류)별", "/chapter/")], prio="0.8", coupang=True)

def rank_rows(col, n):
    top = sorted(ITEMS, key=lambda c: agg(ITEMS[c][1], R12, col), reverse=True)[:n]
    return [[str(i + 1), alink(ipath(c), title_of(c)[:60]), c, money(agg(ITEMS[c][1], R12, col))] for i, c in enumerate(top)]

def ranks():
    for key, col, label in (("export", 0, "수출"), ("import", 1, "수입")):
        body = head("%s액 상위 품목 300" % label, "최근 12개월(%s~%s)" % (MONTHS[R12[0]], LAST)) + ad() + \
            table(["순위", "품목", "HS코드", "%s액" % label], rank_rows(col, 300), (0, 3)) + note()
        page("/rank/%s/" % key, "%s 품목 순위 TOP 300 — HS코드별 %s액" % (label, label), "최근 12개월 %s액이 큰 HS 10자리 품목 300개." % label, body,
             crumbs=[("홈", "/"), ("%s 순위" % label, "/rank/%s/" % key)], prio="0.8")

GUIDE = [("HS코드란?", "국제 무역에서 물품을 분류하는 공통 번호입니다. 앞 6자리는 세계 공통이고, 우리나라는 뒤에 4자리를 더해 10자리(HSK)를 씁니다. 앞 2자리를 류, 4자리를 호, 6자리를 소호라고 합니다."),
         ("무역수지", "수출액에서 수입액을 뺀 값입니다. 0보다 크면 흑자, 작으면 적자입니다."),
         ("내 물품의 HS코드 확인", "이 사이트의 분류는 참고용입니다. 실제 신고와 세율 확인은 관세청의 품목분류 조회나 관세사를 이용하세요."),
         ("평균 단가", "금액을 중량으로 나눈 값입니다. 같은 코드 안에 여러 물품이 섞여 있어 실제 거래 가격과 다를 수 있습니다.")]

def guide():
    body = head("HS코드와 수출입 통계 읽는 법") + ad() + "".join(h2(t) + lead(d) for t, d in GUIDE) + note()
    page("/guide/", "HS코드란? 10자리 구조와 수출입 통계 보는 법", "HS코드의 류·호·소호 구조, 무역수지, 평균 단가.", body,
         faq=[(t, d) for t, d in GUIDE[:3]], crumbs=[("홈", "/"), ("안내", "/guide/")], prio="0.7")

def home():
    ex = sum(agg(d, CUR, 0) for _, d in ITEMS.values()); im = sum(agg(d, CUR, 1) for _, d in ITEMS.values())
    body = ('<div class="hero"><h1>%s 품목별 수출입 통계 — HS코드 %s개</h1><p>어떤 물건을 얼마나 수출하고 수입하는지 품목명이나 HS코드로 찾아보세요.</p></div>' % (EMOJI, num(len(ITEMS)))) + \
        search_box("품목명 또는 HS코드 검색 (예: 스마트폰, 8517)") + ad() + \
        lead("%s 우리나라 수출은 <b>%s</b>, 수입은 <b>%s</b>, 무역수지는 <b>%s</b>입니다(품목 합계 기준)." % (PERIOD, money(ex), money(im), money(ex - im))) + \
        h2("📤 수출 상위 15") + table(["순위", "품목", "HS코드", "최근 12개월"], rank_rows(0, 15), (0, 3)) + \
        h2("📥 수입 상위 15") + table(["순위", "품목", "HS코드", "최근 12개월"], rank_rows(1, 15), (0, 3)) + \
        lead("관세청 품목별 수출입실적(%s ~ %s)을 정리했습니다. 수집일 %s." % (MONTHS[0], LAST, ASOF)) + note()
    page("/", "우아무역 — HS코드 품목별 수출액·수입액 검색", "HS코드 %s개 품목의 월별·연도별 수출액, 수입액, 무역수지를 검색하세요." % num(len(ITEMS)), body,
         faq=[(t, d) for t, d in GUIDE[:2]], prio="1.0", coupang=True)

def main():
    t0 = time.time()
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    home(); chapters(); ranks(); guide()
    for h in HEAD: page_heading(h)
    for i, c in enumerate(ITEMS):
        page_item(c)
        if i % 4000 == 0: print(" item", i, round(time.time() - t0), "s", flush=True)
    index = [[title_of(c)[:60], c, ipath(c), c] for c in ITEMS]
    static_files(index, h2("📚 출처") + lead("관세청 ‘품목별 수출입실적’(공공데이터포털 15101609)을 %s에 수집했습니다. 금액은 미국 달러, 중량은 kg입니다." % ASOF) +
                 h2("🧭 정리 방법") + lead("10자리 품목별 월 자료를 연도·호·류 단위로 합산했습니다. 품목명이 ‘기타’인 코드는 같은 호의 대표 품목 이름을 함께 적었습니다.") +
                 h2("⚠️ 한계") + lead(DISCLAIMER))
    write_sitemaps()
    print("pages", len(WRITTEN), "elapsed", round(time.time() - t0), "s")
    verify()

if __name__ == "__main__":
    main()
