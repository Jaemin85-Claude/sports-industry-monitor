# 임시 시험(병합 안 함 · PR 전에 지움): 국내 공식몰 SKU 읽기 진단 — 새로 확인한 국내 공식몰(카페24 등)·코오롱몰에서 ERP 품번 찾기(결과는 암호화)
# 우리 봇 이름(price_fetch get) · robots.txt 준수 · 봇 확인 화면이면 멈춤(우회 없음) · 결과는 암호화해서만 찍음(ERP 품번·브랜드 구성이 공개 로그에 남지 않게)
import base64, collections, json, os, re, subprocess, sys, tempfile, time, traceback, urllib.parse, zlib
import price_fetch as pf

PUB = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe_kr13.pub")).read()
TASK = os.environ.get("PROBE_TASK", "all")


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


def T(u):
    try:
        r = pf.get(u)
        return r.text, str(r.url), r.status_code
    except Exception as e:
        return None, f"{type(e).__name__}: {str(e)[:200]}", None


def sn(t, rx, n=6, w=260, back=80):
    return [re.sub(r"\s+", " ", t[max(0, m.start() - back): m.start() + w]) for m in list(re.finditer(rx, t or "", re.I))[:n]]


def shape(c):
    return re.sub(r"[A-Z]", "A", re.sub(r"\d", "9", c))


# ---------- A. ERP 목록 진단(암호화) ----------
def erp():
    url, tok = os.environ.get(pf.SKU_ENV_URL, "").strip(), pf._sku_token()
    if not url or not tok:
        return {"err": "secrets 없음"}
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/json", "User-Agent": pf.UA})
    opener = urllib.request.build_opener(pf._NoRedirect)
    raw = None
    for w in (0, 15, 30, 60):
        time.sleep(w)
        try:
            with opener.open(req, timeout=40) as r:
                raw = json.loads(r.read()).get("items")
            break
        except Exception as e:
            why = type(e).__name__
    if not isinstance(raw, list):
        return {"err": "목록 못 받음"}
    P = json.load(open("docs/prices.json"))
    items = P.get("items") or []
    sku_kr = {}   # (brand, code) -> lvl
    rep_kr = []   # (brand, code)
    krst = {}
    for it in items:
        kr = ((it.get("m") or {}).get("KR") or {})
        b, c = it.get("brand"), pf._sku_norm(it.get("code"))
        if it.get("kind") == "sku":
            if kr.get("p"):
                sku_kr[(b, c)] = kr.get("lvl") or "color"
            elif it.get("kr_status"):
                krst[(b, c)] = it.get("kr_status")
        elif kr.get("p"):
            rep_kr.append((b, c))
    kn = P.get("kr_none") or {}
    import hashlib, hmac
    key = hashlib.pbkdf2_hmac("sha256", tok.encode(), b"kr-none|v1", pf.KR_NONE_ITER, 32)
    tags = set(kn.get("tags") or [])
    d_ = kn.get("d") or ""
    kc_ok = hmac.new(key, f"{d_}|check".encode(), hashlib.sha256).hexdigest()[:16] == kn.get("kc")
    by = collections.defaultdict(lambda: {"sell": 0, "plan": 0, "cov": 0, "none": 0, "krst": collections.Counter(), "shapes": collections.Counter(),
                                          "unc": [], "cov_s": [], "raw_names": collections.Counter()})
    for it in raw:
        if not isinstance(it, dict):
            continue
        rb = str(it.get("brand") or "?")
        b = pf._SKU_AL.get(pf._SKU_KEY(rb)) or ("?" + rb)
        c = pf._sku_norm(it.get("code"))
        if not c:
            continue
        e = by[b]
        e["raw_names"][rb] += 1
        sell = str(it.get("status") or "").lower() != "planned"
        e["sell" if sell else "plan"] += 1
        if not sell:
            continue
        e["shapes"][shape(c)] += 1
        seg = re.split(r"[-.]", c)[0]
        cov = (b, c) in sku_kr or (sku_kr.get((b, seg)) == "model") or any(b == rb_ and c.startswith(rc) for rb_, rc in rep_kr)
        if not cov:
            # 정리한 품번(norm·model)으로도
            h = pf.SKU_BRANDS.get(b)
            if h:
                cn = h["norm"](c) if h.get("norm") else c
                if h.get("model"):
                    cn = h["q"](cn)
                cov = (b, cn) in sku_kr or sku_kr.get((b, re.split(r"[-.]", cn)[0])) == "model"
        none = kc_ok and hmac.new(key, f"{d_}|{c}".encode(), hashlib.sha256).hexdigest()[:16] in tags
        if cov:
            e["cov"] += 1
            if len(e["cov_s"]) < 4:
                e["cov_s"].append(c)
        else:
            st = krst.get((b, c))
            if st:
                e["krst"][st] += 1
            if none or st == "none":
                e["none"] += 1
            elif len(e["unc"]) < 40:
                e["unc"].append(c)
    out = {"kc_ok": kc_ok, "n_raw": len(raw)}
    out["brands"] = {b: {**{k: v for k, v in e.items() if k not in ("shapes", "krst", "raw_names")},
                         "shapes": e["shapes"].most_common(10), "krst": dict(e["krst"]), "raw_names": dict(e["raw_names"].most_common(5))}
                     for b, e in sorted(by.items(), key=lambda kv: -kv[1]["sell"])}
    return out


from html import unescape
import hashlib


# ---------- 25차: 새로 확인한 국내 공식몰에서 ERP 품번 찾기(브랜드는 해시로 고름 — 결과는 암호화) ----------
H = lambda b: hashlib.sha256(b.encode()).hexdigest()[:16]
C24 = {   # 해시 → 카페24형 국내 공식몰
    "c1": "https://www.shakawear.co.kr", "c2": "https://www.bearpaw.co.kr", "c3": "https://www.altra.co.kr", "c4": "https://www.lowakorea.com",
    "c5": "https://www.deuterkorea.co.kr", "c6": "https://www.superga.co.kr", "c7": "https://romand.co.kr",
}
GEN = {"g1": "https://www.fjallraven.co.kr", "g2": "https://www.gfore.kr", "g3": "https://pyrenex-fashion.kr"}
KOL = {"k1": "REQINS"}
MAPH = {"60a36c88c94eff4c": "c1", "0035afe0c743149b": "c2", "5bb6a94c4b171856": "c3", "6e093f538a5bf5c3": "c4", "c862e543c7749998": "c5", "207606b153dce4a8": "c6", "7dd96a6ec440018c": "c7", "5dc5916efd517ede": "g1", "92b37107d8245a95": "g2", "474f8309e9821eed": "g3", "037b92eb9f72b44c": "k1"}   # ERP 브랜드 이름 해시 → 몰 키
LINK = re.compile(r'href="(/product/[^"?#]+?/\d+/)(?:category/\d+/display/\d+/?)?"')


def page_info(t, q):
    ld = [n for n in pf._ld_nodes(t or "") if pf._types(n) & {"product", "productgroup"}]
    pi = {"len": len(t or ""), "ld": [{k: str(n.get(k))[:140] for k in ("name", "sku", "mpn", "description", "productID", "model", "gtin13") if n.get(k)} for n in ld[:2]],
          "where": sn(t, re.escape(q), 4, 180, 140) if q else [],
          "fields": sn(t, r"ma_product_code|상품코드|모델명|품번|자체상품코드|product_code|스타일\s*:|제품코드|Model|SKU|style", 8, 220, 60),
          "price_meta": re.findall(r'<meta\s+property="product:(?:price|sale_price):amount"\s+content="([0-9.,]+)"', t or "")[:4]}
    try:
        pi["c24"] = pf.cafe24_full(t or "")
    except Exception as e:
        pi["c24_err"] = str(e)[:140]
    return pi


def c24(base, codes):
    out = {"search": []}
    t, u, st = T(base + "/")
    home = list(dict.fromkeys(LINK.findall(t or "")))
    out["home"] = {"st": st, "final": u, "n_links": len(home), "ex": home[:4], "search_form": sn(t, r'search\.html|keyword', 3, 160, 80)}
    if home:   # 품번 자리 배우기 — 첫 화면 상품 2개
        out["home_pages"] = []
        for l in home[:2]:
            time.sleep(3)
            t2, u2, st2 = T(base + l)
            out["home_pages"].append({"u": l, "st": st2, **page_info(t2, None)})
    for c in codes[:5]:
        qs = [c] + ([re.split(r"[-./_ ]", c)[0]] if re.search(r"[-./_ ]", c) else [])
        for q in qs:
            time.sleep(3)
            t, u, st = T(f"{base}/product/search.html?keyword={urllib.parse.quote(q)}")
            ls = list(dict.fromkeys(LINK.findall(t or "")))
            ent = {"c": c, "q": q, "st": st, "n": len(ls), "ls": ls[:4], "cnt": sn(t, r"검색결과|상품이 없|개의 상품|건의 상품|total", 2, 140, 40)}
            pages = []
            for l in ls[:2]:
                time.sleep(3)
                t2, u2, st2 = T(base + l)
                pages.append({"u": l, "st": st2, **page_info(t2, q)})
            ent["pages"] = pages
            out["search"].append(ent)
            if ls:
                break
    return out


def gen(base, codes):
    out = {}
    t, u, st = T(base + "/")
    out["home"] = {"st": st, "final": u, "len": len(t or ""), "forms": [re.sub(r"\s+", " ", m)[:200] for m in re.findall(r"<form[^>]*>", t or "", re.I)][:5],
                   "links": list(dict.fromkeys(re.findall(r'href="(/[^"#]{3,120})"', t or "")))[:60],
                   "next": bool(re.search(r"__NEXT_DATA__", t or "")), "plat": sorted(set(re.findall(r"cafe24|godomall|makeshop|shopify|imweb|sixshop|magento|salesforce|demandware|wix", (t or "").lower())))}
    prods = [l for l in out["home"]["links"] if re.search(r"/(?:product|products|goods|p)/", l)][:2]
    out["pages"] = []
    for l in prods:
        time.sleep(3)
        t2, u2, st2 = T(base + l)
        out["pages"].append({"u": l, "st": st2, **page_info(t2, None)})
    out["search"] = []
    for c in codes[:3]:
        for path in ("/search?keyword={}", "/search?q={}", "/goods/goods_search.php?keyword={}", "/shop/search_result.html?search_str={}", "/product/search.html?keyword={}"):
            time.sleep(3)
            t3, u3, st3 = T(base + path.format(urllib.parse.quote(c)))
            out["search"].append({"c": c, "path": path, "st": st3, "len": len(t3 or ""), "has": (c.upper() in (t3 or "").upper()), "where": sn(t3, re.escape(c), 2, 160, 120)})
            if t3 and c.upper() in t3.upper():
                break
    return out


def kol(slug, codes):
    out = {}
    t, u, st = T(f"https://www.kolonmall.com/Brands/{slug}")
    lists = list(dict.fromkeys(re.findall(r'/Brands/' + slug + r'/List/\d+', t or "", re.I)))
    out["brand"] = {"st": st, "final": u, "lists": lists[:5]}
    if lists:
        time.sleep(3)
        t2, u2, st2 = T("https://www.kolonmall.com" + lists[0])
        names = [unescape(x) for x in re.findall(r'"(?:name|productName|goodsName)"\s*:\s*"([^"]{4,140})"', t2 or "")]
        out["list"] = {"st": st2, "len": len(t2 or ""), "n_names": len(names), "names": names[:25],
                       "psc": sn(t2, r"productSearchCodes", 1, 1500, 20), "total": sn(t2, r'"total(?:Count|Elements)?"\s*:', 2, 80, 10)}
        blob = (t2 or "").upper()
        out["hits"] = [{"c": c, "full": c.upper() in blob, "seg": re.split(r"[-./_ ]", c)[0].upper() in blob, "nodash": re.sub(r"[-./_ ]", "", c).upper() in blob} for c in codes[:40]]
    return out


def p25():
    E = erp()
    B = E.get("brands") or {}
    R = {}
    for b, e in B.items():
        k = MAPH.get(H(b))
        if not k:
            continue
        codes = e.get("unc") or []
        o = {"sell": e.get("sell"), "cov": e.get("cov"), "unc": codes, "shapes": e.get("shapes")}
        try:
            if k in C24:
                o["r"] = c24(C24[k], codes)
            elif k in GEN:
                o["r"] = gen(GEN[k], codes)
            elif k in KOL:
                o["r"] = kol(KOL[k], codes)
        except Exception:
            o["tb"] = traceback.format_exc()[-1500:]
        R[k] = o
        print(f"p25 {k}", flush=True)
    return R


res = {}
if TASK == "p25":
    try:
        res["p25"] = p25()
    except Exception:
        res["p25_tb"] = traceback.format_exc()[-2500:]
enc_out(res)
