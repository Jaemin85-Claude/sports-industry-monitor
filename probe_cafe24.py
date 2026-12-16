# 임시 시험(병합 안 함 · PR 전에 지움): 41차 — 컨버스 국내 공식몰(카페24) 검색 '결과 없음' 화면 표시(공개 품번·없는 낱말만 — 암호화 안 함)
import re, sys
import price_fetch as pf
for kw in ("ZQX9Z9C", "132170C", "A99999C"):
    r = pf.get(f"{pf.CONVERSE_KR}/product/search.html?keyword={kw}")
    t = r.text
    print("==", kw, r.status_code, len(t))
    for pat in (r"xans-search-result", r"noresult|no_result|noData|nodata", r"displaynone", r"\$count\s*=\s*\d+", r"search_count|prd_count|prdCount", r"검색결과|검색 결과", r"상품이 없|없습니다"):
        ms = list(re.finditer(pat, t))
        print("  ", pat, len(ms))
        for m in [x for x in ms if not re.search(r"[{};]\s*$", t[max(0, x.start() - 3):x.start()])][:3]:
            seg = re.sub(r"\s+", " ", t[max(0, m.start() - 100): m.end() + 200])
            if "console" in seg or "{" in seg[:30]:
                continue
            print("      ", seg)
