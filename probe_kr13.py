# 임시 시험(병합 안 함 · PR 전에 지움): 국내 SKU 읽기 진단 — 마켓(KREAM 공식 브랜드샵·컬리)에서 ERP 품번 찾기(결과는 암호화)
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


# ---------- 27차: 마켓(KREAM 공식 브랜드샵 · 컬리)에서 ERP 품번 찾기 — robots.txt 허용 확인(26차) · 결과는 암호화 ----------
H = lambda b: hashlib.sha256(b.encode()).hexdigest()[:16]
KR_SLUG = {"9dd5f2c4266aafbc": ["WildDonkey", "Wild%20Donkey", "wilddonkey", "WILD%20DONKEY"], "a5c4e432dbbeef86": ["Howlin", "HOWLIN"], "dca76bccbe60cfac": ["Baserange", "BASERANGE"], "633bd754d00dc3da": ["HAI", "Hai"], "8ece57a4c7e836a9": ["Barebones"], "bef75b1897b874ea": ["Represent"], "8bc93f1a0a639d7a": ["CEP"], "12add55c61881a00": ["HouseofSunny", "House%20of%20Sunny", "houseofsunny"], "7e521bfe0e2a7416": ["Melissa", "MELISSA"]}
KU_Q = {"e074bf9603013ee5": "스포티앤리치", "a08ddedcaa6a9c82": "이뮤", "40cb218a7a84cb88": "하이드로플라스크"}
PLINK = re.compile(r'/products/(\d{2,9})')


def kream(slugs, codes):
    o = {"stores": [], "search": [], "pages": []}
    pl = []
    for sg in slugs:
        time.sleep(4)
        t, u, st = T(f"https://kream.co.kr/brand-stores/{sg}")
        ps = list(dict.fromkeys(PLINK.findall(t or "")))
        o["stores"].append({"slug": sg, "st": st, "final": u, "len": len(t or ""), "n": len(ps), "nuxt": bool(re.search(r"__NUXT|window\.__", t or "")),
                            "names": [unescape(x) for x in re.findall(r'"(?:name|translated_name|style_code)"\s*:\s*"([^"]{2,90})"', t or "")][:20],
                            "codes_in": [c for c in codes[:40] if c.upper() in (t or "").upper() or re.split(r"[-./_ ]", c)[0].upper() in (t or "").upper()][:10]})
        if ps:
            pl = ps
            break
    for c in codes[:3]:
        time.sleep(4)
        t, u, st = T(f"https://kream.co.kr/search?keyword={urllib.parse.quote(c)}&tab=products")
        ps = list(dict.fromkeys(PLINK.findall(t or "")))
        o["search"].append({"c": c, "st": st, "len": len(t or ""), "n": len(ps), "has": c.upper() in (t or "").upper(), "where": sn(t, re.escape(c), 2, 200, 120)})
        if ps and not pl:
            pl = ps
    for pid in pl[:2]:
        time.sleep(4)
        t, u, st = T(f"https://kream.co.kr/products/{pid}")
        ld = [n for n in pf._ld_nodes(t or "") if pf._types(n) & {"product", "productgroup"}]
        o["pages"].append({"id": pid, "st": st, "len": len(t or ""), "title": sn(t, r"<title", 1, 160, 0),
                           "ld": [{k: str(n.get(k))[:160] for k in ("name", "sku", "mpn", "model", "brand", "offers") if n.get(k)} for n in ld[:2]],
                           "model": sn(t, r"모델번호|style_code|styleCode", 4, 200, 60), "price": sn(t, r"발매가|정가|브랜드 배송|브랜드배송|공식 브랜드|original_price|retail_price|display_price", 6, 200, 80),
                           "codes_in": [c for c in codes[:40] if c.upper() in (t or "").upper()][:5]})
    return o


def kurly(q, codes):
    o = {}
    t, u, st = T("https://www.kurly.com/sitemap/index-sitemap.xml")
    maps = [unescape(x) for x in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", t or "")]
    o["index"] = {"st": st, "n": len(maps), "ex": maps[:8]}
    time.sleep(3)
    t, u, st = T(f"https://www.kurly.com/search?sword={urllib.parse.quote(q)}")
    gl = list(dict.fromkeys(re.findall(r'/goods/(\d{4,12})', t or "")))
    o["search"] = {"st": st, "len": len(t or ""), "n": len(gl), "next": bool(re.search(r"__NEXT_DATA__", t or "")),
                   "names": [unescape(x) for x in re.findall(r'"(?:name|goodsName|productName)"\s*:\s*"([^"]{2,120})"', t or "")][:20]}
    o["code_search"] = []
    for c in codes[:3]:
        time.sleep(3)
        t2, u2, st2 = T(f"https://www.kurly.com/search?sword={urllib.parse.quote(c)}")
        o["code_search"].append({"c": c, "st": st2, "n": len(set(re.findall(r'/goods/(\d{4,12})', t2 or ""))), "has": c.upper() in (t2 or "").upper()})
    o["pages"] = []
    for g in gl[:2]:
        time.sleep(3)
        t3, u3, st3 = T(f"https://www.kurly.com/goods/{g}")
        o["pages"].append({"g": g, "st": st3, "len": len(t3 or ""), "title": sn(t3, r"<title", 1, 160, 0),
                           "fields": sn(t3, r"품번|모델명|상품코드|제품코드|style", 4, 200, 60), "price": sn(t3, r'"(?:retailPrice|basePrice|discountedPrice|price)"\s*:', 5, 120, 20),
                           "seller": sn(t3, r"판매자|수입자|제조자", 3, 160, 30), "codes_in": [c for c in codes[:40] if c.upper() in (t3 or "").upper()][:5]})
    return o


def p27():
    E = erp()
    B = E.get("brands") or {}
    R = {}
    for b, e in B.items():
        h = H(b)
        codes = e.get("unc") or []
        try:
            if h in KR_SLUG:
                R[h] = {"m": "kream", "sell": e.get("sell"), "n": len(codes), "shapes": e.get("shapes"), "r": kream(KR_SLUG[h], codes)}
            elif h in KU_Q:
                R[h] = {"m": "kurly", "sell": e.get("sell"), "n": len(codes), "shapes": e.get("shapes"), "r": kurly(KU_Q[h], codes)}
            else:
                continue
        except Exception:
            R[h] = {"tb": traceback.format_exc()[-1500:]}
        print(f"p27 {h[:6]}", flush=True)
    return R


res = {}
if TASK == "p27":
    try:
        res["p27"] = p27()
    except Exception:
        res["p27_tb"] = traceback.format_exc()[-2500:]
enc_out(res)
