# 임시 시험(병합 안 함 · PR 전에 지움): 41차 — 컨버스·락포트 국내 공식몰(카페24) 검색 '결과 없음' 화면 표시(공개 품번·없는 낱말만 — 암호화 안 함)
import re, sys
import price_fetch as pf
for base, kws in ((pf.CONVERSE_KR, ("ZQX9Z9C", "132170C")), (pf.ROCKPORT_KR, ("ZQX9Z9C", "CI1360"))):
    for kw in kws:
        try:
            r = pf.get(f"{base}/product/search.html?keyword={kw}")
            t = r.text
            print("==", base, kw, r.status_code, len(t))
            for m in list(re.finditer(r"xans-search-result|xans-product-normalpackage|xans-product-listnormal|prdList|noData|class=\"empty|search_result|searchResult|result_count|class=\"count|<strong>\s*\d+\s*</strong>\s*개|record\"", t))[:14]:
                print("   ", re.sub(r"\s+", " ", t[max(0, m.start() - 60): m.end() + 220]))
        except Exception as e:
            print("==", base, kw, "ERR", type(e).__name__, str(e)[:150])
