# 임시 시험(병합 안 함 · PR 전에 지움): KREAM 상품 페이지 가격 칸(발매가·지금 구매가·브랜드 배송 정가·할인) 확인(결과는 암호화)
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


# ---------- 28차: KREAM 상품 페이지 가격 칸 — 발매가 · 지금 구매가 · 브랜드 배송 정가·할인 표시(결과는 암호화) ----------
H = lambda b: hashlib.sha256(b.encode()).hexdigest()[:16]
TG = set(["bef75b1897b874ea", "8bc93f1a0a639d7a", "7e521bfe0e2a7416", "12add55c61881a00", "9dd5f2c4266aafbc", "8ece57a4c7e836a9", "dca76bccbe60cfac", "633bd754d00dc3da", "a5c4e432dbbeef86"])
PLINK = re.compile(r'/products/(\d{2,9})')
KEYS = r'(?:original_price|release_price|sale_price|discount_rate|discount_price|discounted_price|price_before|list_price|retail_price|display_price|immediate_price|market_price|lowest_ask|brand_price|b2c_price|is_b2c|b2c|brand_delivery|delivery_type|price_type|display_type)'


def ctx(t, rx, n=8, w=220, back=120):
    return [re.sub(r"\s+", " ", t[max(0, m.start() - back): m.end() + w]) for m in list(re.finditer(rx, t or ""))[:n]]


def page(pid):
    t, u, st = T(f"https://kream.co.kr/products/{pid}")
    ld = [n for n in pf._ld_nodes(t or "") if pf._types(n) & {"product", "productgroup"}]
    vis = re.sub(r"<!--.*?-->", "", t or "", flags=re.S)
    vis_txt = re.sub(r"<[^>]+>", " ", vis)
    vis_txt = re.sub(r"\s+", " ", vis_txt)
    return {"id": pid, "st": st, "len": len(t or ""),
            "ld": [{k: str(n.get(k))[:400] for k in ("name", "sku", "offers") if n.get(k)} for n in ld[:1]],
            "release": ctx(vis_txt, r"발매가", 2, 60, 10),
            "vis_price": ctx(vis_txt, r"즉시 구매가|구매가|정가|할인|판매가|브랜드배송|브랜드 배송|%\s*할인|\d{1,2}%", 12, 80, 60),
            "keys": ctx(t, KEYS, 20, 160, 40),
            "strike": ctx(t, r"<(?:del|s|strike)\b|line-through|text-decoration-line", 5, 200, 60)}


def p28():
    E = erp()
    B = E.get("brands") or {}
    R = {}
    seen = set()
    for b, e in B.items():
        h = H(b)
        if h not in TG:
            continue
        o = {"tries": [], "pages": []}
        for c in (e.get("unc") or [])[:6]:
            time.sleep(4)
            t, u, st = T(f"https://kream.co.kr/search?keyword={urllib.parse.quote(c)}&tab=products")
            ps = list(dict.fromkeys(PLINK.findall(t or "")))
            o["tries"].append({"c": c, "st": st, "n": len(ps)})
            if len(ps) == 1 and ps[0] not in seen and len(o["pages"]) < 2:
                seen.add(ps[0])
                time.sleep(4)
                pg = page(ps[0])
                pg["c"] = c
                pg["code_in"] = c.upper() in json.dumps(pg, ensure_ascii=False).upper()
                o["pages"].append(pg)
        R[h] = o
        print(f"p28 {h[:6]}", flush=True)
    return R


res = {}
if TASK == "p28":
    try:
        res["p28"] = p28()
    except Exception:
        res["p28_tb"] = traceback.format_exc()[-2500:]
enc_out(res)
