# 임시 시험(병합 안 함 · PR 전에 지움): 92차 — 어그 국내 판매처 온더스팟(에이비씨마트 코리아)·신세계V 읽는 길(사이트 구조는 평문 · ERP 품번 대조는 암호화)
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


def ots_struct():
    for lab, ua in (("지금 이름", pf.UA), ("옛 이름", pf.OLD_UA)):
        try:
            r = g(OTS + "/robots.txt", ua)
            print(f"온더스팟 robots.txt({lab}): HTTP", r.status_code, r.headers.get("Location", ""), r.text[:300].replace("\n", " | ") if r.status_code == 200 else "")
            r = g(OTS + "/product/brand/page?brandNo=000071", ua)
            print(f"  UGG 브랜드 목록({lab}): HTTP", r.status_code, "len", len(r.text), "상품 번호", len(ots_cards(r.text)), "봇 확인?", pf._challenge(r) if hasattr(pf, "_challenge") else "")
        except Exception as e:
            print(f"  ({lab}) 오류", type(e).__name__, str(e)[:200])
    try:
        r = g(OTS + "/display/search-word/result?searchWord=1016222")
        c = ots_cards(r.text)
        print("  공개 품번 검색 1016222: HTTP", r.status_code, "상품", c[:5], "PRODUCTS 표시", re.findall(r"(\d+)\s*PRODUCTS", r.text)[:2], "no-data" in r.text)
        r = g(OTS + "/display/search-word/result?searchWord=ZZQX99999")
        print("  없는 검색어: 상품", ots_cards(r.text)[:3], "PRODUCTS", re.findall(r"(\d+)\s*PRODUCTS", r.text)[:2], "등록된 제품이 없습니다" in r.text)
        r = g(OTS + "/display/search-word/result?searchWord=HOKA")
        print("  HOKA 검색: 상품", len(ots_cards(r.text)), re.findall(r"(\d+)\s*PRODUCTS", r.text)[:2])
        if c:
            r = g(OTS + "/product?prdtNo=" + c[0])
            print("  상품 페이지", c[0], "HTTP", r.status_code, json.dumps(ots_page(r.text), ensure_ascii=False)[:1500])
    except Exception as e:
        print("  검색 오류", type(e).__name__, str(e)[:300])
    # 신세계V
    for u in ("https://www.shinsegaev.com/robots.txt", "https://m.shinsegaev.com/robots.txt", "https://www.sivillage.com/robots.txt", "https://m.shinsegaev.com/store/ugg"):
        for lab, ua in (("지금 이름", pf.UA),):
            try:
                t0 = time.time()
                r = g(u, ua)
                print(f"신세계V {u}({lab}): HTTP", r.status_code, r.headers.get("Location", ""), f"{time.time()-t0:.1f}초", r.text[:400].replace("\n", " | ") if "robots" in u and r.status_code == 200 else f"len {len(r.text)}")
            except Exception as e:
                print(f"신세계V {u}: 오류", type(e).__name__, str(e)[:160])


def ots_codes(raw, key):
    P = snap("main")
    rows = classify(P, raw, key)
    out = {"rows": [{k: r[k] for k in ("b", "c", "st")} for r in rows if r["b"] == "어그"], "brand": {}, "search": {}}
    # UGG 브랜드 목록 전체
    try:
        r = pf.get(OTS + "/product/brand/page?brandNo=000071")
        cards = ots_cards(r.text)
        out["brand_n"] = len(cards)
        out["brand_total"] = re.findall(r"All\s*\(\s*(\d+)\s*\)", r.text)[:2]
        for n in cards[:60]:
            time.sleep(3)
            try:
                out["brand"][n] = ots_page(pf.get(OTS + "/product?prdtNo=" + n).text)
            except Exception as e:
                out["brand"][n] = {"err": f"{type(e).__name__}: {str(e)[:120]}"}
    except Exception as e:
        out["brand_err"] = f"{type(e).__name__}: {str(e)[:200]}"
    styles = sorted({seg(r["c"]) for r in rows if r["b"] == "어그" and r["st"] in ("none", "gap")})
    for s in styles:
        time.sleep(3)
        try:
            t = pf.get(OTS + "/display/search-word/result?searchWord=" + urllib.parse.quote(s)).text
            out["search"][s] = {"cards": ots_cards(t), "n": re.findall(r"(\d+)\s*PRODUCTS", t)[:2], "nodata": "등록된 제품이 없습니다" in t}
        except Exception as e:
            out["search"][s] = {"err": f"{type(e).__name__}: {str(e)[:150]}"}
    return out


def main():
    if TASK == "struct":
        ots_struct(); return
    raw, tok = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    key = hashlib.pbkdf2_hmac("sha256", tok.encode(), b"kr-none|v1", pf.KR_NONE_ITER, 32)
    pf._QUIET[0] = True
    enc_out(ots_codes(raw, key))


if __name__ == "__main__":
    import requests
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
