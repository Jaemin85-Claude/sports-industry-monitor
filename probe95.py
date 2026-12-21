# 임시 시험(병합 안 함 · PR 전에 지움): 95차 — 폴더(에이비씨마트 코리아) 호카·어그 브랜드 목록·상품 페이지 가격 칸 + 온더스팟 어그 목록 조각(사이트 구조는 평문 · ERP 품번 대조는 암호화)
# 우리 봇 이름(price_fetch get) · robots.txt 준수 · 봇 확인 화면이면 멈춤(우회 없음) · 결과는 암호화해서만 찍음(ERP 품번·브랜드 구성이 공개 로그에 남지 않게)
import base64, collections, json, os, re, subprocess, sys, tempfile, time, traceback, urllib.parse, zlib
import price_fetch as pf

PUB = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe_kr13.pub")).read()
TASK = {"ugg": "어그", "hoka": "호카"}.get(os.environ.get("PROBE_TASK", "all"), os.environ.get("PROBE_TASK", "all"))


def enc_out(obj):
    raw = zlib.compress(json.dumps(obj, ensure_ascii=False, default=str).encode(), 9)
    with tempfile.TemporaryDirectory() as d:
        open(f"{d}/pub.pem", "w").write(PUB)
        open(f"{d}/k", "w").write(os.urandom(32).hex())
        open(f"{d}/p", "wb").write(raw)
        subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-in", f"{d}/p", "-out", f"{d}/c", "-pass", f"file:{d}/k"], check=True)
        subprocess.run(["openssl", "pkeyutl", "-encrypt", "-pubin", "-inkey", f"{d}/pub.pem", "-pkeyopt", "rsa_padding_mode:oaep",
                        "-pkeyopt", "rsa_oaep_md:sha256", "-in", f"{d}/k", "-out", f"{d}/ek"], check=True)
        ek = base64.b64encode(open(f"{d}/ek", "rb").read()).decode()
        c = base64.b64encode(open(f"{d}/c", "rb").read()).decode()
    print("=== ENC-KEY ==="); print(ek); print("=== ENC-DATA ===")
    for i in range(0, len(c), 1500):
        print(c[i:i + 1500])
    print("=== ENC-END ===")



import hashlib, hmac, urllib.request

SNAPS = [("prev", "e9cdcc13e3d2e64431e864a6f790000bf638c008"), ("now", "a784844c13f3f1ae2af615c38cac215cc1a1add6")]
LAST = "now"


def erp_list():
    url, tok = os.environ.get(pf.SKU_ENV_URL, "").strip(), pf._sku_token()
    if not url or not tok:
        return None, None
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/json", "User-Agent": pf.UA})
    opener = urllib.request.build_opener(pf._NoRedirect)
    for w in (0, 15, 30, 60):
        time.sleep(w)
        try:
            with opener.open(req, timeout=40) as r:
                return json.loads(r.read()).get("items"), tok
        except Exception:
            pass
    return None, tok


def snap(sha):
    u = f"https://raw.githubusercontent.com/{os.environ.get('GITHUB_REPOSITORY')}/{sha}/docs/prices.json"
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": pf.UA}), timeout=60) as r:
        return json.loads(r.read())



BRANDS = ("어그", "호카")


def seg(c):
    return re.split(r"[-.]", c)[0]


def classify(P, raw, key):
    """어그·호카 판매 중 품번 → [(브랜드, 품번, 상태)] 상태 = r1·r2·r3·none·gap"""
    items = P.get("items") or []
    sku_c, sku_m, rep = {}, {}, collections.defaultdict(list)
    krst = {}
    for it in items:
        kr = ((it.get("m") or {}).get("KR") or {})
        b, c = it.get("brand"), pf._sku_norm(it.get("code"))
        if kr.get("p"):
            if it.get("kind") == "sku":
                sku_c[(b, c)] = kr
                if kr.get("lvl") == "model":
                    sku_m[(b, c)] = kr
            else:
                rep[b].append(c)
        elif it.get("kind") == "sku" and it.get("kr_status"):
            krst[(b, c)] = it["kr_status"]
    kn = P.get("kr_none") or {}
    d_ = kn.get("d") or ""
    tags = set(kn.get("tags") or [])
    out = []
    for it in raw:
        if not isinstance(it, dict) or str(it.get("status") or "").lower() == "planned":
            continue
        b = pf._SKU_AL.get(pf._SKU_KEY(str(it.get("brand") or "?")))
        if b not in BRANDS:
            continue
        raw_c = str(it.get("code") or "").upper()
        c = pf._sku_norm(raw_c)
        if not c:
            continue
        r1 = (b, raw_c) in sku_c
        r2 = (b, seg(raw_c)) in sku_m
        r3 = any(r and raw_c.startswith(r) for r in rep.get(b, ()))
        none = hmac.new(key, f"{d_}|{c}".encode(), hashlib.sha256).hexdigest()[:16] in tags or krst.get((b, c)) == "none"
        st = "r1" if r1 else "r2" if r2 else "r3" if r3 else "none" if none else "gap"
        kr = sku_c.get((b, raw_c)) or sku_m.get((b, seg(raw_c))) or {}
        out.append({"b": b, "c": raw_c, "st": st, "shop": kr.get("shop"), "p": kr.get("p"), "name": str(it.get("name") or "")[:60]})
    return out



OTS = "https://www.onthespot.co.kr"


def g(u, ua=None):
    time.sleep(3)
    if ua:
        return requests.get(u, headers={"User-Agent": ua}, timeout=25, allow_redirects=False)
    return pf.get(u)


def ots_page(html):
    """온더스팟 상품 페이지 → {style, color, normal, sell, hide, ld_color, ld_price, name, brand}"""
    o = {}
    m = re.search(r'data-product="style-code"[^>]*>(.*?)</li>', html, re.S)
    o["style_li"] = re.sub(r"\s+", " ", pf.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))).strip()[:80] if m else None
    m = re.search(r'data-product="color-code"[^>]*>(.*?)</li>', html, re.S)
    o["color_li"] = re.sub(r"\s+", " ", pf.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))).strip()[:80] if m else None
    for k in ("normal-price-amount", "sell-price-amount"):
        m = re.findall(r'data-product="' + k + r'"[^>]*>\s*([\d,]+)', html)
        o[k] = sorted(set(m))[:4]
    m = re.search(r'class="([^"]*price-normal-cost[^"]*)"', html)
    o["normal_cls"] = m.group(1) if m else None
    lds = []
    for blk in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            j = json.loads(blk)
        except Exception:
            continue
        for x in (j if isinstance(j, list) else [j]):
            if isinstance(x, dict) and x.get("@type") == "Product":
                of = x.get("offers") or {}
                of = of[0] if isinstance(of, list) and of else of
                lds.append({"name": str(x.get("name"))[:60], "sku": x.get("sku"), "color": x.get("color"), "brand": (x.get("brand") or {}).get("name") if isinstance(x.get("brand"), dict) else x.get("brand"),
                            "price": of.get("price") if isinstance(of, dict) else None, "cur": of.get("priceCurrency") if isinstance(of, dict) else None})
    o["ld"] = lds[:2]
    nt = re.search(r'id="product-detail-notice"(.*?)</table>', html, re.S)
    if nt:
        cells = [re.sub(r"\s+", " ", pf.unescape(re.sub(r"<[^>]+>", " ", c))).strip() for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", nt.group(1), re.S)]
        o["notice"] = [c[:60] for c in cells[:24]]
    return o


def ots_cards(html):
    return sorted(set(re.findall(r'prdtNo=(\d{6,14})', html)))



FOLDER = "https://www.folderstyle.com"
GR = "https://goodrunner.co.kr"
MAB = "https://mabseoul.com"


def txt(x):
    return re.sub(r"\s+", " ", pf.unescape(re.sub(r"<[^>]+>", " ", x or ""))).strip()


def ldp(html):
    out = []
    for blk in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            j = json.loads(blk)
        except Exception:
            continue
        for x in (j if isinstance(j, list) else [j]):
            if isinstance(x, dict) and x.get("@type") in ("Product", "ProductGroup"):
                of = x.get("offers") or {}
                of = of[0] if isinstance(of, list) and of else of
                out.append({"t": x.get("@type"), "name": str(x.get("name"))[:70], "sku": x.get("sku"), "mpn": x.get("mpn"), "color": x.get("color"),
                            "price": of.get("price") if isinstance(of, dict) else None, "cur": of.get("priceCurrency") if isinstance(of, dict) else None,
                            "nv": len(x.get("hasVariant") or [])})
    return out[:3]


def cafe24_page(html):
    o = {"ld": ldp(html)}
    m = re.search(r'상품코드\s*</(?:th|span|strong)>.*?<(?:td|span)[^>]*>(.*?)</(?:td|span)>', html, re.S)
    o["code_row"] = txt(m.group(1))[:60] if m else None
    for k in ("span_product_price_custom", "span_product_price_text", "span_product_price_sale"):
        m = re.search(r'id="' + k + r'"[^>]*>(.*?)</span>', html, re.S)
        o[k] = txt(m.group(1))[:40] if m else None
    for k in ("product:price:amount", "product:sale_price:amount"):
        m = re.search(r'property="' + re.escape(k) + r'"\s+content="([^"]*)"', html)
        o[k] = m.group(1) if m else None
    m = re.search(r'<title>(.*?)</title>', html, re.S)
    o["title"] = txt(m.group(1))[:90] if m else None
    o["soldout"] = "품절" in html[:200000] and "displaynone" not in html[:1]
    return o


def cafe24_search(base, kw):
    t = pf.get(base + "/product/search.html?keyword=" + urllib.parse.quote(kw)).text
    nos = []
    for m in re.finditer(r'(?:product_no=|/product/[^"/]*/)(\d{1,7})(?=[/&"])', t):
        if m.group(1) not in nos:
            nos.append(m.group(1))
    alts = sorted({txt(a)[:80] for a in re.findall(r'alt="([^"]{4,120})"', t) if re.search(r"\d{5}", a)})[:20]
    cnt = re.findall(r'<strong[^>]*>\s*([\d,]+)\s*</strong>\s*개의 상품', t) or re.findall(r'총\s*<[^>]*>\s*([\d,]+)', t)
    return {"nos": nos[:30], "alts": alts, "cnt": cnt[:2], "nores": ("검색결과가 없습니다" in t or "검색된 상품이 없습니다" in t or "검색 결과가 없습니다" in t), "len": len(t)}


def folder_page(html):
    o = {"ld": ldp(html)}
    m = re.search(r'<title>(.*?)</title>', html, re.S)
    o["title"] = txt(m.group(1))[:100] if m else None
    o["codes"] = sorted(set(re.findall(r'\[([0-9A-Z]{4,12}(?:-[0-9A-Z]{2,6})?)/(\d{5,8})\]', html)))[:6]
    prices = []
    for m in re.finditer(r'<(del|s|strike|span|p|strong|em|div)[^>]*class="([^"]*(?:price|consumer|sale|cost)[^"]*)"[^>]*>(.*?)</\1>', html, re.S):
        v = txt(m.group(3))
        if re.search(r"\d{2,3},\d{3}", v):
            prices.append((m.group(1), m.group(2)[:40], v[:50]))
    o["prices"] = prices[:14]
    o["dels"] = [txt(x)[:40] for x in re.findall(r"<(?:del|s|strike)[^>]*>(.*?)</(?:del|s|strike)>", html, re.S)][:6]
    o["member"] = "신규회원가" in html
    return o


def folder_search(kw):
    out = {}
    for path in ("/m/search.html?search=", "/shop/shopbrand.html?search=&prize1=", "/m/search.html?keyword="):
        try:
            t = pf.get(FOLDER + path + urllib.parse.quote(kw)).text
            bu = []
            for m in re.finditer(r'branduid=(\d{5,12})', t):
                if m.group(1) not in bu:
                    bu.append(m.group(1))
            names = sorted({txt(n)[:90] for n in re.findall(r'(?:alt|title)="([^"]*\[[^\]]+\][^"]*)"', t)})[:12]
            out[path] = {"bu": bu[:20], "names": names, "len": len(t), "kwin": kw.upper() in t.upper()}
            if bu:
                break
        except Exception as e:
            out[path] = {"err": f"{type(e).__name__}: {str(e)[:150]}"}
    return out




def snip(t, pat, n=3, w=300):
    out = []
    for m in re.finditer(pat, t):
        out.append(re.sub(r"\s+", " ", t[max(0, m.start() - 80): m.start() + w]))
        if len(out) >= n:
            break
    return out


def show(lab, t):
    print(f"--- {lab}: len {len(t)}")
    print("  forms:", [re.sub(r"\s+", " ", f)[:300] for f in re.findall(r"<form[^>]*>.*?</form>", t, re.S)[:4]])
    print("  inputs(search):", sorted(set(re.findall(r'<input[^>]*name="([^"]*(?:search|keyword|word|prize)[^"]*)"', t, re.I)))[:10])
    print("  links sample:", sorted(set(re.findall(r'href="([^"]{5,120})"', t)))[:80])
    print("  ajax/url hints:", sorted(set(re.findall(r'["\'](/[a-zA-Z0-9_/\-]*(?:list|search|product|goods)[a-zA-Z0-9_/\-]*(?:\.html|\.do|\.php)?)["\']', t)))[:40])



CARD = re.compile(r"\[([0-9A-Z]{4,12}(?:-[0-9A-Z]{2,6})?)/(\d{5,8})\]")


def folder_brand(bid, maxp=8):
    """폴더 브랜드 목록 → [(branduid, [코드/내부], 이름, 가격 글)] · 쪽 수"""
    out, pages = [], 0
    for pg in range(1, maxp + 1):
        t = pf.get(FOLDER + f"/m/brand.html?brand_type=BRAND&brand_id={bid}&brand_mid=0&brand_sid=0&brand_sort=order&page={pg}&viewtype=gallery").text
        pages += 1
        got = 0
        for m in re.finditer(r'branduid=(\d{8,12})', t):
            bu = m.group(1)
            if any(bu == o[0] for o in out):
                continue
            seg_ = t[m.start(): m.start() + 2500]
            nxt = seg_.find("branduid=", 20)
            seg_ = seg_[: nxt if nxt > 0 else 2500]
            cm = CARD.search(seg_)
            nums = re.findall(r"(\d{1,3}(?:,\d{3})+)\s*원?", txt(seg_))
            out.append((bu, cm.group(0) if cm else None, txt(seg_)[:160], nums[:4]))
            got += 1
        if not got:
            break
    return out, pages


def struct():
    for bid in (2416, 2423, 2426, 2431, 2433, 2436):
        try:
            t = pf.get(FOLDER + f"/m/brand.html?brand_type=BRAND&brand_id={bid}").text
            m = re.search(r"<title>(.*?)</title>", t, re.S)
            hd = re.findall(r'class="[^"]*(?:brand|tit)[^"]*"[^>]*>\s*([^<]{2,40})<', t)[:6]
            print("폴더 브랜드", bid, "제목", txt(m.group(1))[:60] if m else None, "머리", hd, "카드 코드", sorted(set(c.group(0) for c in CARD.finditer(t)))[:4])
        except Exception as e:
            print("폴더 브랜드", bid, "오류", type(e).__name__, str(e)[:150])
    try:
        cards, pages = folder_brand(2433)
        print("폴더 호카 목록:", pages, "쪽", len(cards), "상품")
        for c in cards[:10]:
            print("   ", c)
        t = pf.get(FOLDER + "/m/brand.html?brand_type=BRAND&brand_id=2433").text
        i = t.find(cards[0][0]) if cards else -1
        print("  카드 HTML:", re.sub(r"\s+", " ", t[max(0, i - 300): i + 2200]) if i > 0 else "")
        for bu in [c[0] for c in cards[:2]]:
            for path in ("/m/product.html?branduid=", "/shop/shopdetail.html?branduid="):
                r = pf.get(FOLDER + path + bu)
                h = r.text
                print("  상품", path, bu, "HTTP", r.status_code, "len", len(h), json.dumps(folder_page(h), ensure_ascii=False)[:1600])
                for k in ("price", "consumer", "정가", "판매가", "할인"):
                    j = h.find(k, 60000) if len(h) > 60000 else h.find(k)
                print("   가격 둘레:", [re.sub(r"\s+", " ", h[max(0, m.start() - 200): m.start() + 300]) for m in re.finditer(r"(?:consumer|price_sale|org_price|price-org|strike|line-through|<del)", h)][:5])
    except Exception as e:
        print("폴더 호카 오류", type(e).__name__, str(e)[:300])
    for q in ("1016222", "UGG", "%EC%96%B4%EA%B7%B8", "1123112"):
        try:
            t = pf.get(FOLDER + "/m/search.html?s=" + q).text
            print("폴더 검색 s=", q, "len", len(t), "branduid", sorted(set(re.findall(r"branduid=(\d{8,12})", t)))[:8], "코드", sorted(set(c.group(0) for c in CARD.finditer(t)))[:6],
                  "브랜드 링크", sorted(set(re.findall(r"brand_id=(\d+)", t)))[:20])
        except Exception as e:
            print("폴더 검색 오류", q, type(e).__name__, str(e)[:150])
    for p in ("/display/search-word/result/list?searchPageType=brand&brandNo=000071&page=1", "/product/brand/list?brandNo=000071&page=1", "/display/search-word/result/list?brandNo=000071&searchPageType=brand", "/product/brand/page/list?brandNo=000071&page=1"):
        try:
            t = pf.get(OTS + p).text
            pn = sorted(set(re.findall(r'prdtNo=(\d{6,14})', t)))
            print("온더스팟", p, "len", len(t), "상품", len(pn), pn[:5])
        except Exception as e:
            print("온더스팟", p, "오류", type(e).__name__, str(e)[:150])


def codes(raw, key):
    P = snap("main")
    rows = classify(P, raw, key)
    out = {"rows": [{k: r[k] for k in ("b", "c", "st", "shop", "p")} for r in rows], "folder": {}, "folder_pages": {}, "ots": {}}
    want = {seg(r["c"]) for r in rows}
    for bid in (2433,) + tuple(int(x) for x in os.environ.get("FOLDER_UGG", "").split(",") if x):
        try:
            cards, pages = folder_brand(bid)
            out["folder"][bid] = {"pages": pages, "cards": cards}
            for bu, code, nm, nums in cards:
                if code and code.strip("[]").split("/")[0].split("-")[0] in want:
                    try:
                        out["folder_pages"][bu] = folder_page(pf.get(FOLDER + "/m/product.html?branduid=" + bu).text)
                    except Exception as e:
                        out["folder_pages"][bu] = {"err": f"{type(e).__name__}: {str(e)[:120]}"}
        except Exception as e:
            out["folder"][bid] = {"err": f"{type(e).__name__}: {str(e)[:150]}"}
    for s in sorted({seg(r["c"]) for r in rows if r["b"] == "어그"}):
        try:
            t = pf.get(OTS + "/display/search-word/result/list?searchWord=" + urllib.parse.quote(s) + "&page=1&perPage=40").text
            pn = sorted(set(re.findall(r'prdtNo=(\d{6,14})', t)))
            e = {"cards": pn, "pages": {}}
            for n in pn[:8]:
                try:
                    e["pages"][n] = ots_page(pf.get(OTS + "/product?prdtNo=" + n).text)
                except Exception as ex:
                    e["pages"][n] = {"err": f"{type(ex).__name__}: {str(ex)[:120]}"}
            out["ots"][s] = e
        except Exception as ex:
            out["ots"][s] = {"err": f"{type(ex).__name__}: {str(ex)[:150]}"}
    return out


def main():
    for h in ("www.folderstyle.com", "goodrunner.co.kr", "mabseoul.com", "www.onthespot.co.kr"):
        pf.HOST_GAP[h] = 3
    if TASK == "struct":
        struct(); return
    raw, tok = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    key = hashlib.pbkdf2_hmac("sha256", tok.encode(), b"kr-none|v1", pf.KR_NONE_ITER, 32)
    pf._QUIET[0] = True
    enc_out(codes(raw, key))


if __name__ == "__main__":
    import requests
    try:
        main()
    except Exception:
        if TASK == "struct":
            raise
        enc_out({"err": traceback.format_exc()[-1500:]})
