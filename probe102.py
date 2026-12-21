# 임시 시험(병합 안 함 · PR 전에 지움): 102차 — 굿러너 상품 페이지 몇 개를 못 읽은 까닭(공개 상품 번호만 · 평문)
import time, traceback, re
import price_fetch as pf
pf.HOST_GAP["goodrunner.co.kr"] = 3
for n in ("5704", "5712", "5715", "5726", "5728", "4796", "5721"):
    u = pf.GR_PAGE.format(n=n)
    t0 = time.time()
    try:
        r = pf.get(u)
        has, c = pf._gr_ps(r.text)
        print(n, "HTTP", r.status_code, "len", len(r.text), "url", r.url, "ok", pf._gr_ok(__import__("urllib.parse").parse.urlsplit(str(r.url)), u), "has", has, "code", c, f"{time.time()-t0:.1f}s",
              "title", (re.search(r"<title>(.*?)</title>", r.text, re.S) or [None, ""])[1][:60].strip())
    except Exception as e:
        print(n, "ERR", type(e).__name__, str(e)[:200], f"{time.time()-t0:.1f}s")
