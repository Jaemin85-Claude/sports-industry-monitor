# 임시 시험(병합 안 함 · PR 전에 지움): 100차 — 굿러너(카페24) 호카 분류 목록 화면 원문을 받아 읽는 법 시험용으로(공개 상품만 · 평문 — ERP 품번 없음)
import base64, gzip, sys, time, urllib.parse
import price_fetch as pf

GR = "https://goodrunner.co.kr"
pf.HOST_GAP["goodrunner.co.kr"] = 3
pages = [("c1", "/category/hoka/77/"), ("c1q", "/category/hoka/77/?page=1"), ("c6", "/category/hoka/77/?page=6"), ("c7", "/category/hoka/77/?page=7"), ("c8", "/category/hoka/77/?page=8"), ("cd", "/product/list.html?cate_no=77&page=2")]
_x = [("p4796", "/product/detail.html?product_no=4796"), ("p5721", "/product/detail.html?product_no=5721"), ("p4393", "/product/detail.html?product_no=4393"),
         ("p3113", "/product/detail.html?product_no=3113"), ("s1162012", "/product/search.html?keyword=1162012"), ("s1135061", "/product/search.html?keyword=1135061"),
         ("s1162011-SSTC", "/product/search.html?keyword=1162011-SSTC"), ("snone", "/product/search.html?keyword=ZZQX99999"), ("s1162032", "/product/search.html?keyword=1162032")]
for lab, p in pages:
    try:
        r = pf.get(GR + p)
        b = base64.b64encode(gzip.compress(r.content, 9)).decode()
        print(f"=== RAW {lab} {r.status_code} {len(r.content)} {r.url}")
        for i in range(0, len(b), 3000):
            print("R|" + lab + "|" + b[i:i + 3000])
    except Exception as e:
        print("=== ERR", lab, type(e).__name__, str(e)[:200])
