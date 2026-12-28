# -*- coding: utf-8 -*-
"""관세청 품목별 수출입실적(15101609) 월별 자료 → data/trade.json.gz
   {months:[YYYY.MM…], items:{HS10: [이름, {월번호: [수출액, 수입액, 수출중량, 수입중량]}]}, total:{…}}"""
import sys, json, gzip, pathlib, time, xml.etree.ElementTree as ET
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from api import call

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIRST_YEAR = 2022

def year_rows(a, b):
    for i in range(5):
        try:
            root = ET.fromstring(call("1220000/Itemtrade/getItemtradeList", strtYymm=a, endYymm=b).encode("utf-8"))
            if root.findtext(".//resultCode") == "00":
                return [{c.tag: (c.text or "").strip() for c in it} for it in root.iter("item")]
        except ET.ParseError:
            pass
        time.sleep(5 * (i + 1))
    raise RuntimeError("%s~%s 수집 실패" % (a, b))

now = time.localtime()
items, months, total = {}, set(), {}
for y in range(FIRST_YEAR, now.tm_year + 1):
    end = 12 if y < now.tm_year else now.tm_mon - 1
    if end < 1: continue
    rows = year_rows("%d01" % y, "%d%02d" % (y, end))
    print(y, len(rows), flush=True)
    for r in rows:
        m, code = r.get("year", ""), r.get("hsCode", "")
        if len(m) != 7: continue          # 총계 행
        months.add(m)
        vals = [int(float(r.get(k) or 0)) for k in ("expDlr", "impDlr", "expWgt", "impWgt")]
        if not (len(code) == 10 and code.isdigit()): continue
        e = items.setdefault(code, ["", {}])
        if r.get("statKor") and r["statKor"] != "-": e[0] = r["statKor"]
        e[1][m] = vals
        t = total.setdefault(m, [0, 0])
        t[0] += vals[0]; t[1] += vals[1]
months = sorted(months)
idx = {m: i for i, m in enumerate(months)}
out = {"months": months, "items": {c: [n, {idx[m]: v for m, v in d.items() if any(v)}] for c, (n, d) in items.items()}}
if len(out["items"]) < 8000: raise SystemExit("품목 수가 너무 적음: %d" % len(out["items"]))
(ROOT / "data").mkdir(exist_ok=True)
(ROOT / "data" / "trade.json.gz").write_bytes(gzip.compress(json.dumps(out, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), 9, mtime=0))
(ROOT / "data" / "asof.txt").write_text(time.strftime("%Y-%m-%d"))
print("saved items", len(out["items"]), "months", months[0], months[-1])
