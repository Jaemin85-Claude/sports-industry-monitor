# 임시 시험(병합 안 함 · PR 전에 지움): 29·30차 — 국내 빈칸 다시 셈 · 빠진 품번 29CM 전체 검색 · a-rt·슈마커 플러스 진단 · 브랜드 자체 한국 몰 사이트맵·쇼피파이 대조(결과는 암호화)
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
EXCL = set(json.loads(os.environ.get("P29_EXCL", "[]")))   # 분모 밖 브랜드(해시) — 시험하지 않음
KEY = lambda s: re.sub(r"[^0-9A-Z]", "", str(s or "").upper())


def ctx(t, rx, n=8, w=220, back=120):
    return [re.sub(r"\s+", " ", t[max(0, m.start() - back): m.end() + w]) for m in list(re.finditer(rx, t or ""))[:n]]


def miss_brands(E, lo=3):
    out = []
    for b, e in (E.get("brands") or {}).items():
        if H(b) in EXCL:
            continue
        miss = e["sell"] - e["cov"] - e["none"]
        if miss >= lo and e.get("unc"):
            out.append((b, miss, e["unc"]))
    return sorted(out, key=lambda x: -x[1])


def gap_summary(E):
    return {H(b): {"b": b, "sell": e["sell"], "cov": e["cov"], "none": e["none"], "krst": e.get("krst"), "shapes": e.get("shapes"), "n_unc": len(e.get("unc") or [])}
            for b, e in (E.get("brands") or {}).items()}


# ---------- p29r: 빠진 품번을 29CM 전체 검색 → 어느 브랜드관·판매자에 있는지 ----------
def r29_page(no):
    t, u, st = T(f"{pf.R29_WWW}/products/{no}")
    ld = [n for n in pf._ld_nodes(t or "") if pf._types(n) & {"product", "productgroup"}]
    sm = re.search(r'<td[^>]*data-stn-id="[^"]*_상호명"[^>]*>\s*([^<]{1,60}?)\s*<', t or "")
    vis = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t or ""))
    return {"no": no, "st": st, "seller": sm.group(1) if sm else None,
            "ld": [{k: str(n.get(k))[:300] for k in ("name", "sku", "mpn", "offers") if n.get(k)} for n in ld[:1]],
            "imp": ctx(vis, r"수입자|수입여부|제조자|제조국|직수입|병행수입|해외\s*직수입|A/S", 8, 90, 20)}


def p29r():
    E = erp()
    if E.get("err"):
        return {"err": E["err"]}
    out = {"gap": gap_summary(E), "r29": {}}
    t0 = time.time()
    for b, miss, unc in miss_brands(E):
        if time.time() - t0 > 40 * 60:
            out["cut"] = b; break
        k = 8 if miss >= 20 else 5 if miss >= 8 else 3
        o = {"miss": miss, "q": [], "pages": []}
        halls = collections.Counter()
        first = {}
        for c in unc[:k]:
            try:
                d = pf._json(pf.get(pf.R29_SEARCH.format(urllib.parse.quote(c))))
            except Exception as e:
                o["q"].append({"c": c, "err": f"{type(e).__name__}: {str(e)[:120]}"}); continue
            its = d.get("data") if isinstance(d.get("data"), list) else []
            tok = re.compile(r"(?<![0-9A-Z])" + re.escape(c.upper()) + r"(?![0-9A-Z])")
            tk = KEY(c)
            hit = [it for it in its if isinstance(it, dict) and (tok.search(str(it.get("itemName") or "").upper()) or (len(tk) >= 6 and tk in KEY(it.get("itemName"))))]
            o["q"].append({"c": c, "n": len(its), "hit": [{"b": it.get("frontBrandNameEng"), "bno": it.get("frontBrandNo"), "no": it.get("itemNo"),
                                                           "cp": it.get("consumerPrice"), "sp": it.get("sellPrice") or it.get("lastSalePrice"),
                                                           "nm": str(it.get("itemName"))[:90]} for it in hit[:4]],
                           "top": collections.Counter(str(it.get("frontBrandNameEng")) for it in its[:20] if isinstance(it, dict)).most_common(3),
                           "keys": sorted((its[0] or {}).keys())[:60] if its and not out.get("_keys") else None})
            if its and not out.get("_keys"):
                out["_keys"] = sorted(its[0].keys())
            for it in hit:
                hk = (str(it.get("frontBrandNameEng")), str(it.get("frontBrandNo")))
                halls[hk] += 1
                first.setdefault(hk, it.get("itemNo"))
        o["halls"] = [[a, bno, n] for (a, bno), n in halls.most_common(4)]
        for (a, bno), n in halls.most_common(2):
            no = first.get((a, bno))
            if no and re.fullmatch(r"\d{1,12}", str(no)):
                try:
                    o["pages"].append({"hall": [a, bno], **r29_page(no)})
                except Exception as e:
                    o["pages"].append({"hall": [a, bno], "err": f"{type(e).__name__}"})
        out["r29"][H(b)] = o
        print(f"p29r {H(b)[:6]} q{len(o['q'])} halls{len(o['halls'])}", flush=True)
    return out


# ---------- p29s: a-rt·슈마커 플러스 진단(29CM은 p29r에서) ----------
ART_BR = ("뉴발란스", "아디다스", "반스", "어그", "언더아머", "아식스", "컨버스", "노스페이스", "호카", "팀버랜드", "락포트", "캠퍼", "수부", "리바이스")


def art_raw(q):
    res = []
    for ch, host, shop in pf.ART_CH:
        try:
            d = pf._json(pf.get(pf.ART_SEARCH.format(h=host, q=urllib.parse.quote(q), ch=ch)))
        except Exception as e:
            res.append({"ch": shop, "err": f"{type(e).__name__}: {str(e)[:100]}"}); continue
        rows = []
        st = [d]
        while st:
            x = st.pop()
            if isinstance(x, dict):
                if "PRDT_NO" in x and ("STYLE_INFO" in x or "PRDT_NAME" in x):
                    rows.append(x)
                else:
                    st.extend(x.values())
            elif isinstance(x, list):
                st.extend(x)
        tk = KEY(q)
        res.append({"ch": shop, "n": len(rows), "rows": [{k: str(r.get(k))[:60] for k in ("STYLE_INFO", "BRAND_EN_NAME", "BRAND_NAME", "PRDT_NAME", "NRMAL_AMT", "PRDT_DC_PRICE", "MNFTR_NAME")}
                                                         for r in rows if tk in KEY(r.get("STYLE_INFO")) or tk in KEY(r.get("PRDT_NAME"))][:4],
                    "brands": collections.Counter(str(r.get("BRAND_EN_NAME")) for r in rows).most_common(3)})
    return res


def smk_raw(q):
    try:
        t = pf.get(pf.SMK_SEARCH.format(q=urllib.parse.quote(q))).text
    except Exception as e:
        return {"err": f"{type(e).__name__}: {str(e)[:100]}"}
    m = re.search(r'search_rec_cnt"[^>]*>\s*([\d,]+)', t)
    cards = pf._SMK_CARD.findall(t)
    o = {"total": m.group(1) if m else None, "noresult": "검색 결과가 없습니다" in t, "cards": [[a, unescape(b_), unescape(c_)[:70]] for a, b_, c_ in cards[:6]], "pages": []}
    for pc, br, nm in cards[:2]:
        try:
            tt = pf.get(pf.SMK_PAGE.format(n=pc)).text
            code, brd, name, hid = pf._smk_head(tt)
            o["pages"].append({"pc": pc, "code": code, "brand": brd, "name": name[:70], "tag": hid.get("TagPrice"), "sale": hid.get("SalePrice"),
                               "codes": re.findall(r'class="item-summary__code">\s*([^<]*?)\s*<', tt)[:3]})
        except Exception as e:
            o["pages"].append({"pc": pc, "err": f"{type(e).__name__}: {str(e)[:100]}"})
    return o


def p29s():
    E = erp()
    if E.get("err"):
        return {"err": E["err"]}
    out = {"gap": gap_summary(E), "diag": {}}
    B = E.get("brands") or {}
    t0 = time.time()
    for b in ART_BR:
        e = B.get(b)
        if not e or not e.get("unc"):
            continue
        h = pf.SKU_BRANDS.get(b) or {}
        rx = h.get("rx")
        o = {"rx_bad": [c for c in e["unc"] if rx and not re.match(rx, c)][:15], "n_rx_bad": sum(1 for c in e["unc"] if rx and not re.match(rx, c)), "t": []}
        cand = [c for c in e["unc"] if not rx or re.match(rx, c)][:6 if b != "호카" else 10]
        for c in cand:
            if time.time() - t0 > 45 * 60:
                break
            q = h["q"](c) if h.get("q") else c
            r = {"c": c, "q": q}
            if b == "호카" or h.get("smk"):
                r["smk"] = smk_raw(q)
                if b == "호카" and q != c:
                    r["smk_c"] = smk_raw(c)
            if h.get("art") or b in ("팀버랜드", "락포트", "캠퍼", "컨버스", "리바이스", "수부", "노스페이스", "호카"):
                r["art"] = art_raw(q)
            o["t"].append(r)
        out["diag"][H(b)] = o
        print(f"p29s {H(b)[:6]} {len(o['t'])}", flush=True)
    return out


import gzip, io
CAND = dict(sorted(json.loads(os.environ.get("P30_CAND", "{}")).items())[int(os.environ.get("P30_PART", "0"))::2])   # 브랜드 해시 → [사이트 주소] · 두 작업으로 나눔
LOC = re.compile(r"(?i)(?:/ko-kr/|/en-kr/|/kr/|/ko/|/kr-ko/|/ko_kr/|/en_kr/|/kr_ko/|/kr$|/ko-kr$|/en-kr$|://kr\.|[?&](?:country|shipto|loc)=kr)")



def body(u):
    r = pf.get(u)
    c = r.content
    if u.endswith(".gz") or c[:2] == b"\x1f\x8b":
        try:
            c = gzip.decompress(c)
        except Exception:
            pass
    return c.decode("utf-8", "replace"), r.status_code, str(r.url)


def sitemap_urls(base, budget=45, cap=400000, t_end=None):
    host = urllib.parse.urlsplit(base).netloc
    seeds, info = [], {"robots": None, "maps": 0, "errs": []}
    try:
        rb, st, _ = body(f"https://{host}/robots.txt")
        info["robots"] = st
        seeds = [l.split(":", 1)[1].strip() for l in rb.splitlines() if l.lower().startswith("sitemap:")]
    except Exception as e:
        info["errs"].append(f"robots {type(e).__name__}: {str(e)[:80]}")
    if not seeds:
        seeds = [f"https://{host}/sitemap.xml", f"https://{host}/sitemap_index.xml"]
    seen, q, urls = set(), list(dict.fromkeys(seeds)), []
    while q and info["maps"] < budget and len(urls) < cap:
        if t_end and time.time() > t_end:
            info["cut"] = "time"; break
        # 상품·한국 사이트맵 먼저
        q.sort(key=lambda u: (not re.search(r"(?i)kr|ko", u), not re.search(r"(?i)product|goods|item|pdp", u)))
        u = q.pop(0)
        if u in seen:
            continue
        seen.add(u)
        try:
            t, st, fu = body(u)
            info["maps"] += 1
        except Exception as e:
            info["errs"].append(f"{u[-60:]} {type(e).__name__}: {str(e)[:60]}"); continue
        locs = [unescape(x).strip() for x in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", t)]
        if "<sitemapindex" in t[:2000] or (locs and all(re.search(r"(?i)\.xml(\.gz)?(\?|$)", x) for x in locs[:20])):
            q += [x for x in locs if x not in seen]
        else:
            urls += locs
    info["left"] = len(q)
    return urls, info


def ld_page(u):
    t, st, fu = body(u)
    ld = [n for n in pf._ld_nodes(t or "") if pf._types(n) & {"product", "productgroup"}]
    offs = []
    for n in ld[:2]:
        s_ = [n.get("offers")]
        while s_:
            x = s_.pop()
            if isinstance(x, list): s_.extend(x); continue
            if isinstance(x, dict):
                offs.append((x.get("priceCurrency"), x.get("price")))
                for k in ("offers", "priceSpecification"):
                    if x.get(k): s_.append(x.get(k))
    return {"st": st, "final": fu[:150], "len": len(t),
            "ld": [{k: str(n.get(k))[:160] for k in ("name", "sku", "mpn", "productID") if n.get(k)} for n in ld[:2]],
            "offers": offs[:6],
            "meta_price": re.findall(r'(?:product:price:amount|og:price:amount)"\s+content="([^"]+)"', t)[:3],
            "meta_cur": re.findall(r'(?:product:price:currency|og:price:currency)"\s+content="([^"]+)"', t)[:3],
            "krw": ctx(re.sub(r"<[^>]+>", " ", t), r"₩\s?[\d,]{4,}|[\d,]{4,}\s?원|KRW", 4, 40, 40)}


def shopify(base, unc):
    o = {}
    for pre in ("", "/ko-kr", "/en-kr", "/kr", "/ko"):
        try:
            d = pf._json(pf.get(f"{base}{pre}/products.json?limit=250&page=1"))
        except Exception as e:
            o[pre or "/"] = f"{type(e).__name__}: {str(e)[:80]}"; continue
        ps = [p for p in d.get("products") or [] if isinstance(p, dict)]
        r = {"n1": len(ps)}
        if ps:
            p0 = next((p for p in ps if p.get("handle")), None)
            try:
                dd = pf._json(pf.get(f"{base}{pre}/products/{p0['handle']}.json")).get("product") or {}
                r["cur"] = sorted({str(v.get("price_currency")) for v in dd.get("variants") or [] if isinstance(v, dict)})[:3]
                r["p0"] = [str(dd.get("title"))[:50], [v.get("price") for v in (dd.get("variants") or [])[:2]]]
            except Exception as e:
                r["cur_err"] = f"{type(e).__name__}: {str(e)[:60]}"
            skus = [KEY(v.get("sku")) for p in ps for v in p.get("variants") or [] if isinstance(v, dict) and v.get("sku")]
            r["sku_ex"] = skus[:5]
            r["match1"] = sum(1 for c in unc if any(KEY(c) and (KEY(c) in s or s.startswith(KEY(c))) for s in skus))
        o[pre or "/"] = r
        if not ps and pre == "":
            break
    return o


def p30():
    E = erp()
    if E.get("err"):
        return {"err": E["err"]}
    B = {H(b): e for b, e in (E.get("brands") or {}).items()}
    out = {}
    t_all = time.time() + 48 * 60
    for h, bases in CAND.items():
        e = B.get(h)
        if not e:
            out[h] = {"err": "목록에 없음"}; continue
        unc = e.get("unc") or []
        keys = [(c, KEY(c), KEY(re.split(r"[-./ ]", c)[0])) for c in unc]
        o = {"sell": e["sell"], "cov": e["cov"], "n_unc": len(unc), "shapes": e.get("shapes"), "ex": unc[:3], "sites": {}}
        for base in bases:
            if time.time() > t_all:
                o["cut"] = True; break
            s = {}
            try:
                s["shopify"] = shopify(base, unc)
            except Exception as e_:
                s["shopify"] = f"{type(e_).__name__}"
            try:
                urls, info = sitemap_urls(base, t_end=min(t_all, time.time() + 240))
                s["sm"] = info
                s["n_urls"] = len(urls)
                kr = [u for u in urls if LOC.search(u)]
                s["n_kr"] = len(kr)
                s["loc_ex"] = collections.Counter(re.sub(r"^https?://[^/]+", "", u).split("/")[1][:12] if "/" in re.sub(r"^https?://[^/]+", "", u) else "" for u in urls).most_common(8)
                ku = [(u, KEY(u)) for u in urls]
                kk = [(u, KEY(u)) for u in kr]
                full = [(c, next((u for u, k in kk if ck in k), None)) for c, ck, _ in keys if len(ck) >= 5]
                sty = [(c, next((u for u, k in kk if sk in k), None)) for c, _, sk in keys if len(sk) >= 5]
                anyl = [(c, next((u for u, k in ku if ck in k), None)) for c, ck, _ in keys if len(ck) >= 5]
                s["m_full_kr"] = sum(1 for _, u in full if u)
                s["m_style_kr"] = sum(1 for _, u in sty if u)
                s["m_full_any"] = sum(1 for _, u in anyl if u)
                s["ex_kr"] = [[c, u] for c, u in full if u][:4] or [[c, u] for c, u in sty if u][:4]
                s["ex_any"] = [[c, u] for c, u in anyl if u][:3]
                pg = [u for _, u in (full + sty) if u][:2] or [u for _, u in anyl if u][:1]
                s["pages"] = []
                for u in pg:
                    try:
                        s["pages"].append({"u": u, **ld_page(u)})
                    except Exception as e_:
                        s["pages"].append({"u": u, "err": f"{type(e_).__name__}: {str(e_)[:80]}"})
            except Exception as e_:
                s["sm_err"] = f"{type(e_).__name__}: {str(e_)[:120]}"
            o["sites"][base] = s
            print(f"p30 {h[:6]} {base[:30]} urls{s.get('n_urls')} kr{s.get('n_kr')} m{s.get('m_full_kr')}/{s.get('m_style_kr')}", flush=True)
        out[h] = o
    return out



res = {}
try:
    res[TASK] = p29r() if TASK == "p29r" else p29s() if TASK == "p29s" else p30() if TASK.startswith("p30") else {"err": "task?"}
except Exception:
    res[TASK + "_tb"] = traceback.format_exc()[-2500:]
enc_out(res)
