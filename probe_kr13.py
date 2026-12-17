# 임시 시험(병합 안 함 · PR 전에 지움): 40차 — 국내 공식몰 상품 페이지 품번 칸·29CM 판매자 진단(결과는 암호화)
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
            elif len(e["unc"]) < 300:
                e["unc"].append(c)
    out = {"kc_ok": kc_ok, "n_raw": len(raw)}
    out["brands"] = {b: {**{k: v for k, v in e.items() if k not in ("shapes", "krst", "raw_names")},
                         "shapes": e["shapes"].most_common(10), "krst": dict(e["krst"]), "raw_names": dict(e["raw_names"].most_common(5))}
                     for b, e in sorted(by.items(), key=lambda kv: -kv[1]["sell"])}
    return out
from html import unescape
import hashlib
H = lambda b: hashlib.sha256(b.encode()).hexdigest()[:16]
KEY = lambda s: re.sub(r"[^0-9A-Z]", "", str(s or "").upper())
D = lambda s: base64.b64decode(s).decode()
HF, PY, FJ = D("aHR0cHM6Ly93d3cuaHlkcm8tZmxhc2suY28ua3I="), D("aHR0cHM6Ly9weXJlbmV4LWZhc2hpb24ua3I="), D("aHR0cHM6Ly93d3cuZmphbGxyYXZlbi5jby5rcg==")
BH = {"40cb218a7a84cb88": HF, "474f8309e9821eed": PY, "5dc5916efd517ede": FJ}
R29Q = {"60a36c88c94eff4c": D("U0hBS0EgV0VBUg=="), "81c9525a97adf3d1": D("S0FQS0E="), "41b088a349572a33": D("Q0hBTVBJT04="), "5c47de407575e11b": D("QVVST1JB"), "40cb218a7a84cb88": D("SFlEUk8gRkxBU0s=")}
LINKS = r'href="((?:https?://[^"/]+)?/(?:product/[^"?#]+?/\d+/?|product/detail\.html\?product_no=\d+|shop_view/\?idx=\d+|[^"?#]*\?idx=\d+|goods/goods_view\.php\?goodsNo=\d+|products/[^"?#]+|app/product/[^"]+|product/[^"]+)[^"]*)"'
GAPH = set()


def gap(host):
    if host not in GAPH:
        pf.HOST_GAP[host] = max(pf.HOST_GAP.get(host, 0), pf.KR_GAP); GAPH.add(host)


def page_info(u, codes=()):
    t, fu, st = T(u)
    if not t:
        return {"u": u[-90:], "err": fu}
    ld = [n for n in pf._ld_nodes(t) if pf._types(n) & {"product", "productgroup"}]
    txt = re.sub(r"<[^>]+>", " ", t)
    hits = [c for c in codes if KEY(c) and KEY(c) in KEY(t)]
    return {"u": u[-100:], "st": st, "final": str(fu)[-90:], "len": len(t),
            "ld": [{k: str(n.get(k))[:100] for k in ("name", "sku", "mpn", "productID", "gtin13", "model") if n.get(k)} for n in ld[:2]],
            "offers": [(str(o.get("priceCurrency")), o.get("price")) for n in ld[:1] for o in (n.get("offers") if isinstance(n.get("offers"), list) else [n.get("offers")]) if isinstance(o, dict)][:4],
            "meta": re.findall(r'(?:product:price:amount|og:price:amount|product:sale_price:amount)"\s+content="([^"]+)"', t)[:4],
            "code_fields": sn(txt, r"모델명|모델번호|품번|상품코드|자체상품코드|제품코드|스타일|STYLE|Style\s*No|제품번호|Article|SKU", 8, 80, 10),
            "price_fields": sn(txt, r"소비자가|판매가|정가|정상가|할인가", 6, 50, 10),
            "codehits": hits[:5], "code_ctx": [sn(t, re.escape(c), 2, 160, 160) for c in hits[:2]],
            "hf_ctx": sn(t, r"HF[A-Z]\d{2}[A-Z]{2,4}\d{3}", 3, 120, 60), "custom": sn(t, r"product_code|custom_product_code|model_name|prd_model|ma_product_code|prdCode", 4, 120, 30)}


def sitemap(base, n=6):
    o = {"maps": [], "urls": []}
    seeds = [base + "/sitemap.xml"]
    seen = set()
    while seeds and len(o["maps"]) < n:
        u = seeds.pop(0)
        if u in seen:
            continue
        seen.add(u)
        t, fu, st = T(u)
        locs = [unescape(x).strip() for x in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", t or "")]
        o["maps"].append([u[-70:], st, len(locs)])
        if t and "<sitemapindex" in t[:3000]:
            seeds += sorted(locs, key=lambda x: not re.search(r"(?i)product|goods|shop", x))
        else:
            o["urls"] += locs
    o["n"] = len(o["urls"])
    o["ex"] = o["urls"][:8]
    o["pat"] = collections.Counter(re.sub(r"\d+", "9", re.sub(r"^https?://[^/]+", "", u))[:40] for u in o["urls"]).most_common(8)
    return o


def mall40(base, unc, t_end):
    host = urllib.parse.urlsplit(base).netloc
    gap(host)
    o = {"n_unc": len(unc), "unc_ex": unc[:6]}
    t, fu, st = T(base + "/")
    links = list(dict.fromkeys(re.findall(LINKS, t or "")))
    o["home"] = {"st": st, "final": str(fu)[:90], "links": links[:10], "cate": list(dict.fromkeys(re.findall(r'href="([^"]*(?:cate_no=\d+|/category/[^"]+|/shop/\?[^"]*|/[a-z_]+/\?category=[^"]+)[^"]*)"', t or "")))[:10],
                 "scripts": list(dict.fromkeys(re.findall(r'<script[^>]+src="([^"]+)"', t or "")))[:8], "next": "__NEXT_DATA__" in (t or ""), "api": sn(t or "", r"/api/[a-z]", 4, 80, 30)}
    o["sm"] = sitemap(base)
    pu = [u for u in o["sm"]["urls"] if re.search(r"(?i)product|idx=|goods|/p/|shop_view", u)][:200]
    o["sm"]["n_prod"] = len(pu)
    o["sm"]["m_code"] = sum(1 for c in unc if any(KEY(c) in KEY(u) for u in pu))
    # 상품 페이지 3개(사이트맵 → 없으면 첫 화면 링크)
    cand = (pu[:3] or [l if l.startswith("http") else base + l for l in links][:3])
    o["pages"] = [page_info(u, unc) for u in cand if time.time() < t_end]
    # 검색 변형
    o["search"] = []
    for c in unc[:4]:
        m = re.split(r"[-./ ]", c)[0]
        for q in dict.fromkeys([c, "HF" + c, m, c[:6]]):
            if time.time() > t_end:
                break
            for pat in ("/product/search.html?keyword={q}", "/search?keyword={q}"):
                u = base + pat.format(q=urllib.parse.quote(q))
                t, fu, st = T(u)
                if st is None and "404" in str(fu):
                    continue
                ls = list(dict.fromkeys(re.findall(LINKS, t or "")))
                o["search"].append({"q": q, "pat": pat[:24], "st": st, "len": len(t or ""), "links": len(ls), "l0": ls[:3],
                                    "empty": bool(re.search(r"검색\s*결과가 없|일치하는 정보가 없", t or "")), "n_prod": len(re.findall(r'class="[^"]*prdList|xans-product-listnormal|shop-item|item-wrap', t or ""))})
                if ls and len(o.get("spages", [])) < 3:
                    o.setdefault("spages", []).append(page_info(ls[0] if ls[0].startswith("http") else base + ls[0], unc))
    return o


def jibbitz(c):
    t, fu, st = T("https://www.crocs.co.kr/p/x/" + c + ".html")
    if not t:
        return {"c": c, "err": fu}
    tt = t.replace('\\"', '"')
    o = {"c": c, "st": st, "final": str(fu)[-60:]}
    o["pid_n"] = len(re.findall(r'"productId":"' + c + r'"', tt))
    o["blocks"] = [tt[max(0, m.start() - 700): m.end() + 500] for m in re.finditer(r'"retailPrice":', tt)][:4]
    o["ld"] = [{k: n.get(k) for k in ("name", "sku", "productID", "mpn") if n.get(k)} | {"offers": n.get("offers")} for n in pf._ld_nodes(t) if "product" in pf._types(n)][:2]
    try:
        o["crocs_list"] = repr(pf.crocs_list(t, c, "KRW"))[:300]
    except Exception as e:
        o["crocs_list"] = f"{type(e).__name__}: {str(e)[:150]}"
    return o


def r29brand(q):
    try:
        d = pf._json(pf.get(pf.R29_SEARCH.format(urllib.parse.quote(q))))
    except Exception as e:
        return {"err": f"{type(e).__name__}: {str(e)[:100]}"}
    its = [it for it in (d.get("data") or []) if isinstance(it, dict)]
    brs = collections.Counter((str(it.get("frontBrandNameEng")), str(it.get("frontBrandNo"))) for it in its)
    o = {"n": len(its), "brands": brs.most_common(5), "names": [[str(it.get("itemNo")), str(it.get("itemName"))[:90], it.get("consumerPrice"), it.get("lastSalePrice")] for it in its[:15]], "pages": {}}
    top = brs.most_common(1)[0][0] if brs else None
    for it in [x for x in its if (str(x.get("frontBrandNameEng")), str(x.get("frontBrandNo"))) == top][:3]:
        no = str(it.get("itemNo"))
        t, fu, st = T(f"{pf.R29_WWW}/products/{no}")
        if not t:
            o["pages"][no] = {"err": fu}; continue
        rows = re.findall(r'<td[^>]*data-stn-id="([^"]*)"[^>]*>\s*([^<]{0,160}?)\s*<', t)
        txt = re.sub(r"<[^>]+>", " ", t)
        o["pages"][no] = {"rows": [[a.rsplit("_", 1)[-1][:24], unescape(b)[:90]] for a, b in rows][:30],
                          "direct": sn(txt, r"직수입|병행수입|구매대행|정품\s*수입|공식\s*수입|수입원|수입자", 4, 100, 60)}
    return o


def p40a(B):
    t_end = time.time() + 46 * 60
    out = {}
    for h, base in BH.items():
        e = B.get(h) or {}
        try:
            out[h[:6]] = mall40(base, e.get("unc") or [], t_end)
        except Exception:
            out[h[:6]] = {"tb": traceback.format_exc()[-800:]}
        print(f"p40a {h[:6]} done", flush=True)
    return out


def p40b(B):
    out = {"jib": [jibbitz(c) for c in ("10008179", "10008182")]}
    out["r29"] = {h[:6]: r29brand(q) for h, q in R29Q.items()}
    return out


res = {}
try:
    E = erp()
    if E.get("err"):
        res["err"] = E["err"]
    else:
        B = {}
        for b, e in (E.get("brands") or {}).items():
            B[H(b)] = e; B[b] = e
        for h_ in set(pf.SKU_KR_HOSTS) | set(pf.R29_HOSTS) | {"www.crocs.co.kr"}:
            gap(h_)
        res[TASK] = p40a(B) if TASK == "p40a" else p40b(B) if TASK == "p40b" else {"err": "task?"}
except Exception:
    res[TASK + "_tb"] = traceback.format_exc()[-2500:]
enc_out(res)
