# 임시 시험(병합 안 함 · PR 전에 지움): 41차 — 컨버스·락포트 국내 공식몰(카페24) 검색 '결과 없음' 화면 표시(공개 품번·없는 낱말만 — 암호화 안 함)
import re, sys
import price_fetch as pf
for base in (pf.CONVERSE_KR, pf.ROCKPORT_KR):
    for kw in ("ZQX9Z9C", "132170C" if "converse" in base else "CI1360"):
        try:
            r = pf.get(f"{base}/product/search.html?keyword={kw}")
            t = r.text
            print("==", base, kw, r.status_code, str(r.url)[:120], len(t))
            for m in list(re.finditer(r"검색\s*결과|검색결과|xans-search|record|개의 상품|상품이 없|없습니다|prdCount|total", t))[:12]:
                print("   ", re.sub(r"\s+", " ", t[max(0, m.start() - 120): m.end() + 160]))
            print("   links", re.findall(r'href="(/product/[^"?#]+?/\d+/)', t)[:3])
        except Exception as e:
            print("==", base, kw, "ERR", type(e).__name__, str(e)[:150])
