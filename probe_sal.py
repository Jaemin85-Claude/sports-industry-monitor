# -*- coding: utf-8 -*-
# 임시 시험 — 살로몬 한국 공식몰(salomon.co.kr) 응답 진단 · 브랜치 전용 · PR 전에 지움
import json, re, socket, sys, time, urllib.parse, urllib.robotparser
import requests
sys.path.insert(0, ".")
import price_fetch as pf

UAS = [("지금 이름", pf.UA), ("11-23 전 이름", pf.OLD_UA)]
HOSTS = ["salomon.co.kr", "www.salomon.co.kr"]
PATHS = ["/robots.txt", "/", "/products/l47450600.json", "/products/l47450600", "/products/l41086600.json",
         "/products.json?limit=1", "/sitemap.xml", "/collections/all", "/search?q=L47450600"]
KEYS = ["shopify", "cdn.shopify", "cafe24", "echosting", "godomall", "makeshop", "imweb", "sixshop", "salesforce", "demandware",
        "magento", "next.js", "__next_data__", "vtex", "cloudflare", "just a moment", "challenge", "captcha", "perimeterx", "px-captcha",
        "akamai", "access denied", "점검", "리뉴얼", "오픈", "maintenance", "coming soon", "password", "amer sports", "아머스포츠"]
HK = ["Content-Type", "Content-Length", "Server", "Location", "X-Shopify-Stage", "X-Sorting-Hat-ShopId", "X-Shopid", "Powered-By",
      "X-Powered-By", "CF-Ray", "Via", "X-Cache", "X-Request-Id", "Set-Cookie", "Cache-Control", "X-Frame-Options", "Link"]


def show(lbl, r, t0):
    b = r.content or b""
    txt = r.text if b else ""
    title = re.search(r"<title[^>]*>(.*?)</title>", txt, re.S | re.I)
    print(f"    HTTP {r.status_code} · {len(b)}바이트 · {time.time()-t0:.1f}초 · 제목 {title.group(1).strip()[:120] if title else '-'}")
    for k in HK:
        v = r.headers.get(k)
        if v:
            if k == "Set-Cookie":
                v = " ".join(sorted(set(re.findall(r"(?:^|,\s*)([A-Za-z0-9_\-]+)=", v))))   # 쿠키 이름만
            print(f"      {k}: {v[:200]}")
    low = txt.lower()
    hits = [k for k in KEYS if k in low]
    print(f"      표식: {', '.join(hits) or '-'}")
    try:
        d = r.json()
        print(f"      JSON: {type(d).__name__} 키 {list(d)[:8] if isinstance(d, dict) else len(d)}")
        if isinstance(d, dict) and "product" in d:
            p = d["product"]; v = (p.get("variants") or [{}])[0]
            print(f"      상품: {p.get('title')} · 변형 {len(p.get('variants') or [])} · 첫 변형 sku {v.get('sku')} price {v.get('price')} compare {v.get('compare_at_price')}")
        if isinstance(d, dict) and "products" in d:
            print(f"      products {len(d['products'])}")
    except Exception as e:
        head = re.sub(r"\s+", " ", txt[:700])
        print(f"      JSON 아님({type(e).__name__}) · 앞부분: {head}")
        # 메타 넘김·스크립트 넘김
        m = re.findall(r'(?:http-equiv=["\']refresh["\'][^>]*content=["\'][^"\']*url=([^"\']+))|(?:location\.(?:href|replace)\s*[=(]\s*["\']([^"\']+))', txt, re.I)
        if m:
            print(f"      넘김 단서: {m[:3]}")
        links = sorted(set(re.findall(r'https?://([a-z0-9.\-]+)', low)))[:25]
        print(f"      본문 속 주소(호스트): {', '.join(links)}")


for h in HOSTS:
    try:
        print(f"[DNS] {h}: {sorted(set(a[4][0] for a in socket.getaddrinfo(h, 443)))}")
    except Exception as e:
        print(f"[DNS] {h}: 실패 {type(e).__name__}")
    try:
        print(f"[CNAME 추정] {h}: {socket.gethostbyname_ex(h)}")
    except Exception as e:
        print(f"[CNAME 추정] {h}: 실패 {type(e).__name__}")

for lbl, ua in UAS:
    s = requests.Session()
    hd = dict(pf.HDR); hd["User-Agent"] = ua
    for h in HOSTS:
        base = f"https://{h}"
        rp, rtxt = None, None
        print(f"\n=== {lbl} · {h} ===")
        for path in PATHS:
            url = base + path
            if path != "/robots.txt" and rp is not None:
                bot = pf.BOT if ua == pf.UA else "sports-industry-monitor"
                if not (rp.can_fetch(bot, url) and rp.can_fetch("*", url)):
                    print(f"  {path}: robots.txt가 막음 — 요청 안 함"); continue
            t0 = time.time()
            try:
                r = s.get(url, headers=hd, timeout=25, allow_redirects=False)
            except Exception as e:
                print(f"  {path}: 요청 실패 {type(e).__name__}: {str(e)[:200]}")
                time.sleep(3); continue
            print(f"  {path}:")
            show(lbl, r, t0)
            if path == "/robots.txt" and r.status_code == 200:
                rtxt = r.text
                rp = urllib.robotparser.RobotFileParser(); rp.parse(rtxt.splitlines())
                print("      robots.txt 앞 40줄:")
                for ln in rtxt.splitlines()[:40]:
                    print("        " + ln[:160])
            time.sleep(3)

print("\n=== price_fetch get() 그대로(지금 이름) ===")
for u in ["https://salomon.co.kr/products/l47450600.json", "https://salomon.co.kr/products.json?limit=1&page=1"]:
    t0 = time.time()
    try:
        r = pf.get(u)
        print(f"  {u}"); show("get", r, t0)
        try:
            pf._json(r); print("      _json OK")
        except Exception as e:
            print(f"      _json 오류 {type(e).__name__}: {e}")
    except Exception as e:
        print(f"  {u}: get 오류 {type(e).__name__}: {str(e)[:300]}")
    time.sleep(3)
