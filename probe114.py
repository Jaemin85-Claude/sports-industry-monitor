# 임시 시험(병합 안 함 · PR 전에 지움): 114차 — 뮬라웨어 국내 공식몰 어느 주소가 403인지(검색 화면·상품 페이지 · price_fetch get과 단순 요청) — 공개 주소만
import os, time, urllib.request, json
import price_fetch as pf
out = {"task": os.environ.get("PROBE_TASK")}
B = "https://www.mulawear.co.kr"
U = [B + "/robots.txt", B + "/product/detail.html?product_no=4673", B + "/product/search.html?keyword=AWNETS709", B + "/product/search.html?keyword=%EB%B8%8C%EB%9D%BC"]
for u in U:
    req = urllib.request.Request(u, headers={"User-Agent": pf.UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            out["plain " + u[-34:]] = [r.status, len(r.read())]
    except urllib.error.HTTPError as e:
        out["plain " + u[-34:]] = [e.code, e.read(400).decode("utf-8", "replace")[:200].replace("\n", " ")]
    except Exception as e:
        out["plain " + u[-34:]] = [type(e).__name__, str(e)[:100]]
    time.sleep(5)
for u in U[1:]:
    try:
        r = pf.get(u)
        out["pf " + u[-34:]] = [r.status_code, len(r.text)]
    except Exception as e:
        out["pf " + u[-34:]] = [type(e).__name__, str(e)[:120]]
    time.sleep(5)
print("RESULT", json.dumps(out, ensure_ascii=False))
