# -*- coding: utf-8 -*-
# 임시 시험 5차(검토 반영 뒤) — price_fetch v1.57 살로몬 한국 새 쇼핑몰 읽기를 GitHub 서버에서 그대로 · 브랜치 전용 · PR 전에 지움
import sys, time
sys.path.insert(0, ".")
import price_fetch as pf

pf.HOST_GAP["salomon.co.kr"] = pf.KR_GAP
t0 = time.time()
import requests
r = requests.get("https://salomon.co.kr/shop/detail.php?pno=C4F796AFBC6267501964B46427B3F6BA", headers=pf.HDR, timeout=25)
m = pf.WISA_TOP.search(r.text)
cl = pf._elem_close(r.text, m.end(), m.group(1)) if m else None
print("price_top 원문:", repr(r.text[m.start():cl[1]])[:1500] if cl else "못 찾음")
time.sleep(3)
for p in pf.PRODUCTS:
    if p["brand"] != "살로몬":
        continue
    try:
        (full, ex), u = pf.fetch_one(p, "KR")
        print(f"대표 {p['id']} KR: 정가 {full:g} · 지금 {ex.get('cur_price')} · 정가 표시 {ex.get('lst')} · {ex.get('by')} · {u}")
    except Exception as e:
        print(f"대표 {p['id']} KR: 오류 {type(e).__name__}: {e}")
codes = ["412529", "L47762000", "LC2182600", "LC2182900", "LC2183200", "L99999900", "ABC"]
ix = pf._sku_index("살로몬", "KR", set(codes))
print(f"색인 {len(ix)}개 · partial {ix.partial}")
for c in codes:
    try:
        g, none = pf._sku_fetch_main("살로몬", "KR", c, [c], ix)
        print(f"SKU {c}: {g if not any(k for k in g if not k.startswith('__')) else {k: (v[0], v[1], v[2], v[4]) for k, v in g.items()}} · 없음 {none}")
    except Exception as e:
        print(f"SKU {c}: 오류 {type(e).__name__}: {e}")
print(f"요청 {pf._HCOUNT} · {time.time()-t0:.0f}초")
