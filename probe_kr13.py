# 임시 시험(병합 안 함 · PR 전에 지움): 국내 SKU 늘리기 진단 — ERP 목록 품번 모양·국내 확보(브랜드별) + 국내 몰 구조(공개 페이지)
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


# ---------- B. 국내 몰 구조(공개 페이지) ----------
def site_burberry():
    o = {}
    t, u, st = T("https://kr.burberry.com/robots.txt")
    o["robots"] = (t or u)[:1500] if t else u
    maps = [l.split(":", 1)[1].strip() for l in (t or "").splitlines() if l.lower().startswith("sitemap:")]
    o["maps"] = maps[:10]
    if maps:
        t2, u2, _ = T(maps[0])
        o["map0_head"] = (t2 or u2)[:1200]
        locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", t2 or "")
        o["map0_n"] = len(locs); o["map0_locs"] = locs[:25]
        kid = [x for x in locs if "product" in x.lower()][:2] or locs[:2]
        for k in kid:
            t3, u3, _ = T(k)
            l3 = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", t3 or "")
            o.setdefault("kids", []).append({"u": k, "n": len(l3), "p": sum(1 for x in l3 if re.search(r"-p\d{8}$", x)), "s": l3[:8], "err": None if t3 else u3})
    t4, u4, st4 = T("https://kr.burberry.com/mid-length-gabardine-kensington-trench-coat-p81332441")
    o["page"] = {"st": st4, "u": u4, "ld": sn(t4, r'"@type"\s*:\s*"Product"', 2, 900, 20), "sku": sn(t4, r'"sku"', 4, 120, 20)}
    return o


def site_hunter():
    o = {}
    t, u, st = T(pf.KOLON + "/Brands/HUNTER/List/133010071605")
    if not t:
        return {"err": u}
    tt = t.replace('\\"', '"')
    dec = json.JSONDecoder()
    for mm in re.finditer(r'"productSearchCodes":\s*', tt):
        try:
            d, _ = dec.raw_decode(tt, mm.end())
        except ValueError:
            continue
        if isinstance(d, dict) and isinstance(d.get("results"), list):
            o["total"] = (d.get("page") or {}).get("totalCount")
            o["n"] = len(d["results"])
            o["names"] = [(r.get("code"), r.get("name"), r.get("color"), r.get("supplierBrandName"), (r.get("price") or {}).get("price"), (r.get("price") or {}).get("wishPrice"))
                          for r in d["results"][:60]]
            break
    return o


def site_cafe24(base, rep):
    o = {}
    t, u, st = T(base + "/robots.txt")
    o["robots"] = (t or u)[:1200] if t else u
    t, u, st = T(base + "/")
    o["home_st"] = st
    cates = list(dict.fromkeys(re.findall(r"/product/list\.html\?cate_no=(\d+)", t or "") + re.findall(r'/category/[^"]*?/(\d+)/', t or "")))
    o["cates"] = cates[:40]
    o["home_prod"] = list(dict.fromkeys(re.findall(r'href="(/product/[^"]+/\d+/(?:category/\d+/)?[^"]*)"', t or "")))[:10]
    if cates:
        t2, u2, st2 = T(f"{base}/product/list.html?cate_no={cates[0]}")
        o["list_st"] = st2
        o["list_prod"] = list(dict.fromkeys(re.findall(r'href="(/product/[^"]+?/(\d+)/[^"]*)"', t2 or "")))[:12]
        o["list_cnt"] = sn(t2, r"prdCount|총\s*<|개의 상품|item-count", 3, 200, 40)
        o["list_paging"] = sn(t2, r"xans-product-normalpaging|page=\d", 3, 300, 20)
        o["list_img"] = sn(t2, r"<img[^>]+(?:prdImg|thumb|product/(?:medium|big|small|tiny))", 4, 300, 40)
    t3, u3, st3 = T(rep)
    o["rep"] = {"st": st3, "model": sn(t3, r"모델|상품코드|자체상품코드|prd_model|품번|style", 8, 260, 60), "ld": sn(t3, r'"@type"\s*:\s*"Product"', 1, 800, 20)}
    t4, u4, st4 = T(base + "/sitemap.xml")
    o["sitemap"] = {"st": st4, "u": u4, "head": (t4 or "")[:600]}
    return o


def site_oofos():
    o, base = {}, "https://www.oofos.co.kr"
    t, u, st = T(base + "/")
    tops = list(dict.fromkeys(re.findall(r"goods_list\.php\?cateCd=(\d{3,})", t or "")))
    o["tops"] = tops[:30]
    o["home_imgs"] = sn(t, r'goods_view\.php\?goodsNo=\d+', 4, 600, 10)
    if tops:
        t2, u2, st2 = T(f"{base}/goods/goods_list.php?cateCd={tops[0]}")
        o["list_st"] = st2
        o["list_cards"] = sn(t2, r'goods_view\.php\?goodsNo=\d+', 6, 700, 30)
        o["pages"] = sorted(set(int(x) for x in re.findall(r"[?&](?:amp;)?page=(\d+)", t2 or "")))[-5:]
    t3, u3, st3 = T(base + "/goods/goods_view.php?goodsNo=1000000050")
    o["rep"] = {"st": st3, "art": sn(t3, r"Article|ARTICLE|품번|모델|style", 8, 300, 60), "fixed": sn(t3, r'set_goods_fixedPrice|set_goods_price', 3, 160, 10)}
    t4, u4, st4 = T(base + "/goods/goods_search.php?keyword=1000")
    o["search"] = {"st": st4, "cards": len(re.findall(r'goods_view\.php\?goodsNo=\d+', t4 or ""))}
    return o


def site_onitsuka():
    o, base = {}, "https://www.onitsukatiger.com"
    t, u, st = T(base + "/robots.txt")
    o["robots"] = (t or u)[:2500] if t else u
    for p in ("/kr/ko-kr/", "/kr/ko-kr/men/shoes", "/kr/ko-kr/mens/shoes", "/kr/ko-kr/shoes"):
        t2, u2, st2 = T(base + p)
        links = list(dict.fromkeys(re.findall(r'/kr/ko-kr/product/[a-z0-9\-]+/[0-9a-z]{8}[._][0-9a-z]{3}', t2 or "")))
        cats = list(dict.fromkeys(re.findall(r'href="(?:https://www\.onitsukatiger\.com)?(/kr/ko-kr/[a-z0-9\-/]+)"', t2 or "")))
        o[p] = {"st": st2, "u": str(u2)[-120:], "n_prod": len(links), "prod": links[:10], "cats": cats[:40], "pager": sn(t2, r"pages-item|toolbar-amount|p=\d", 3, 200, 20)}
    for sm in ("/kr/ko-kr/sitemap.xml", "/sitemap_kr_ko.xml", "/media/sitemap/kr/sitemap.xml", "/media/sitemap_kr.xml"):
        t3, u3, st3 = T(base + sm)
        o["sm" + sm] = {"st": st3, "u": str(u3)[-100:], "head": (t3 or "")[:300]}
    return o


def site_tb():
    o = {}
    t, u, st = T("https://www.thombrowne.com/ko-kr/products.json?limit=250&page=1")
    try:
        ps = json.loads(t).get("products") or []
    except Exception:
        ps = []
    o["st"] = st; o["n"] = len(ps)
    o["s"] = [(p.get("handle"), [(v.get("sku"), v.get("price"), v.get("compare_at_price")) for v in (p.get("variants") or [])[:2]]) for p in ps[:6]]
    return o


def site_saucony_img():
    # 써코니 한국 상품 설명 그림 이름(SAUCONY29S21070-172) — 대표 상품 페이지에서 품번 꼴 찾기
    t, u, st = T("https://saucony.co.kr/product/%EB%82%A8%EC%84%B1-%EB%9D%BC%EC%9D%B4%EB%93%9C-19-whitecrimson/210/")
    return {"st": st, "imgs": sn(t, r"S2\d{4}[-_]\d{2,3}", 8, 160, 80)}


SITES = {"burberry": site_burberry, "hunter": site_hunter,
         "saucony": lambda: site_cafe24("https://saucony.co.kr", "https://saucony.co.kr/product/%EB%82%A8%EC%84%B1-%EB%9D%BC%EC%9D%B4%EB%93%9C-19-whitecrimson/210/"),
         "saucony_img": site_saucony_img,
         "mizuno": lambda: site_cafe24("https://kor.mizuno.com", "https://kor.mizuno.com/product/wave-rider-30/12026/"),
         "oofos": site_oofos, "onitsuka": site_onitsuka, "tb": site_tb}


# ---------- C. 국내 판매처(29CM·a-rt·슈마커 플러스)에서 아직 읽지 않는 브랜드 품번 찾기(암호화) ----------
def erp_raw():
    url, tok = os.environ.get(pf.SKU_ENV_URL, "").strip(), pf._sku_token()
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/json", "User-Agent": pf.UA})
    opener = urllib.request.build_opener(pf._NoRedirect)
    for w in (0, 15, 30, 60):
        time.sleep(w)
        try:
            with opener.open(req, timeout=40) as r:
                return json.loads(r.read()).get("items")
        except Exception:
            pass
    return None


def samples(per=3, cap=70, min_n=5):
    raw = erp_raw() or []
    P = json.load(open("docs/prices.json"))
    have = {pf._sku_norm(it.get("code")) for it in P.get("items") or [] if ((it.get("m") or {}).get("KR") or {}).get("p")}
    by = collections.OrderedDict()
    for it in raw:
        if not isinstance(it, dict) or str(it.get("status") or "").lower() == "planned":
            continue
        rb = str(it.get("brand") or "?")
        b = pf._SKU_AL.get(pf._SKU_KEY(rb))
        c = pf._sku_norm(it.get("code"))
        key = b or ("?" + rb)
        if not c or c in have:
            continue
        by.setdefault(key, []).append(c)
    want = os.environ.get("PROBE_BRANDS", "")
    keys = [k for k in sorted(by, key=lambda k: -len(by[k])) if len(by[k]) >= min_n and (not want or k.lstrip("?") in want.split("|"))][:cap]
    out = {}
    for k in keys:
        cs = by[k]
        step = max(1, len(cs) // per)
        out[k] = {"n": len(cs), "codes": cs[::step][:per]}
    return out


def q_variants(c):
    vs = [c]
    seg = re.split(r"[-._/]", c)[0]
    if seg != c and len(seg) >= 4:
        vs.append(seg)
    return vs


def r29_probe(S):
    res = {}
    for k, e in S.items():
        rows = []
        for c in e["codes"]:
            for q in q_variants(c)[:2]:
                time.sleep(3)
                t, u, st = T(pf.R29_SEARCH.format(urllib.parse.quote(q)))
                try:
                    d = json.loads(t) if t else {}
                except Exception:
                    d = {}
                its = d.get("data") if isinstance(d.get("data"), list) else []
                hit = [(it.get("frontBrandNameEng"), it.get("frontBrandNo"), it.get("itemName"), it.get("itemNo"), it.get("consumerPrice"), it.get("sellPrice"), it.get("isSoldOut"))
                       for it in its[:8] if isinstance(it, dict)]
                rows.append({"c": c, "q": q, "st": st, "n": len(its), "hit": hit, "tok": sum(1 for h in hit if q in str(h[2] or "").upper().replace(" ", "")), "err": None if t else u})
                if any(r_ for r_ in hit):
                    break
        # 첫 일치 상품 판매자 상호명
        sel = None
        for r_ in rows:
            for h in r_["hit"]:
                if r_["q"] in str(h[2] or "").upper().replace(" ", "") and h[3]:
                    time.sleep(3)
                    t, u, st = T(f"{pf.R29_WWW}/products/{h[3]}")
                    sm = re.search(r'<td[^>]*data-stn-id="[^"]*_상호명"[^>]*>\s*([^<]{1,60}?)\s*<', t or "")
                    sel = {"item": h[3], "st": st, "seller": sm.group(1) if sm else None, "ld": sn(t, r'"@type"\s*:\s*"Product"', 1, 500, 10)}
                    break
            if sel:
                break
        res[k] = {"n": e["n"], "rows": rows, "seller": sel}
        print(f"r29 {len(res)}/{len(S)}", flush=True)
    return res


def art_probe(S):
    res = {}
    for k, e in S.items():
        rows = []
        for c in e["codes"]:
            for q in q_variants(c)[:2]:
                ent = {"c": c, "q": q}
                for ch, host, shop in pf.ART_CH:
                    time.sleep(3)
                    t, u, st = T(pf.ART_SEARCH.format(h=host, q=urllib.parse.quote(q), ch=ch))
                    try:
                        d = json.loads(t) if t else {}
                    except Exception:
                        d = {}
                    rs = d.get("SEARCH") if isinstance(d.get("SEARCH"), list) else []
                    ent[shop] = {"st": st, "cnt": d.get("SEARCH_COUNT"), "grp": d.get("GROUP_COUNT_CHNNL_NO"),
                                 "rows": [(x.get("BRAND_EN_NAME"), x.get("STYLE_INFO"), x.get("PRDT_NAME"), x.get("NRMAL_AMT"), x.get("PRDT_DC_PRICE"), x.get("MNFTR_NAME"), x.get("PRDT_NO"))
                                          for x in rs[:6] if isinstance(x, dict)], "err": None if t else u}
                    g = d.get("GROUP_COUNT_CHNNL_NO") if isinstance(d.get("GROUP_COUNT_CHNNL_NO"), dict) else {}
                    if shop == "grandstage" and not pf.num(g.get("10001")):
                        break
                rows.append(ent)
                if any((ent.get(s) or {}).get("rows") for s in ("grandstage", "abcmart")):
                    break
        res[k] = {"n": e["n"], "rows": rows}
        print(f"art {len(res)}/{len(S)}", flush=True)
    return res


def smk_probe(S):
    res = {}
    for k, e in S.items():
        rows = []
        for c in e["codes"]:
            for q in q_variants(c)[:2]:
                time.sleep(3)
                t, u, st = T(pf.SMK_SEARCH.format(q=urllib.parse.quote(q)))
                m = re.search(r'search_rec_cnt"[^>]*>\s*([\d,]+)', t or "")
                cards = [(pc, unescape(br).strip(), unescape(nm).strip()) for pc, br, nm in pf._SMK_CARD.findall(t or "")][:6]
                rows.append({"c": c, "q": q, "st": st, "cnt": m.group(1) if m else None, "cards": cards, "err": None if t else u})
                if cards:
                    break
        pg = None
        for r_ in rows:
            if r_["cards"]:
                time.sleep(3)
                t, u, st = T(pf.SMK_PAGE.format(n=r_["cards"][0][0]))
                pg = {"st": st, "code": sn(t, r"item-summary__code", 2, 200, 10), "brand": sn(t, r'BrandName', 2, 120, 10), "price": sn(t, r'TagPrice|SalePrice', 3, 120, 10)}
                break
        res[k] = {"n": e["n"], "rows": rows, "page": pg}
        print(f"smk {len(res)}/{len(S)}", flush=True)
    return res


# ---------- D. 읽는 브랜드인데 국내 값이 없는 품번 — 실제 읽는 길(_sku_fetch)로 까닭 보기(암호화) ----------
def inreader(brands, per_q=10):
    raw = erp_raw() or []
    P = json.load(open("docs/prices.json"))
    have = {}
    for it in P.get("items") or []:
        kr = ((it.get("m") or {}).get("KR") or {})
        if kr.get("p"):
            have[(it.get("brand"), pf._sku_norm(it.get("code")))] = kr.get("lvl") or "color"
    for h in pf.SKU_KR_HOSTS + ("maisonkitsune.com", "www.ganni.com", "www.converse.co.kr"):
        pf.HOST_GAP[h] = max(pf.HOST_GAP.get(h, 0), pf.KR_GAP)
    out = {}
    for b in brands:
        h = pf.SKU_BRANDS[b]
        qs, bad = collections.OrderedDict(), 0
        for it in raw:
            if not isinstance(it, dict) or str(it.get("status") or "").lower() == "planned":
                continue
            if pf._SKU_AL.get(pf._SKU_KEY(it.get("brand"))) != b:
                continue
            c = pf._sku_norm(it.get("code"))
            c = h["norm"](c) if h.get("norm") else c
            if h.get("rx") and not re.match(h["rx"], c):
                bad += 1; continue
            if h.get("model"):
                c = h["q"](c)
            if (b, c) in have or have.get((b, re.split(r"[-.]", c)[0])) == "model":
                continue
            qs.setdefault(h["q"](c), []).append(c)
        ent = {"bad_shape": bad, "n_q": len(qs), "n_codes": sum(len(v) for v in qs.values()), "res": []}
        idx = None
        if h.get("idx") and "KR" in h["cc"]:
            t0 = time.time()
            try:
                idx = pf._sku_index(b, "KR", set(qs), time.time() + 200)
                ent["idx"] = {"n": len(idx), "partial": bool(getattr(idx, "partial", False)), "sec": round(time.time() - t0)}
            except Exception as e:
                ent["idx"] = {"err": f"{type(e).__name__}: {str(e)[:200]}"}
        for q, codes in list(qs.items())[:per_q]:
            t0 = time.time()
            try:
                got, none = pf._sku_fetch(b, "KR", q, codes, idx)
                r_ = {"q": q, "codes": codes, "none": none, "got": {k: (v if isinstance(v, (set, int)) else [v[0], v[1], v[2], v[4], v[5]]) for k, v in got.items()}}
            except Exception as e:
                r_ = {"q": q, "codes": codes, "exc": f"{type(e).__name__}: {str(e)[:300]}"}
            r_["sec"] = round(time.time() - t0, 1)
            ent["res"].append(r_)
        out[b] = ent
        print(f"inreader {b} 끝", flush=True)
    return out


from html import unescape
res = {}
if TASK in ("all", "erp"):
    try:
        res["erp"] = erp()
    except Exception:
        res["erp"] = {"tb": traceback.format_exc()[-1500:]}
if TASK in ("all", "sites"):
    for k, f in SITES.items():
        t0 = time.time()
        try:
            res[k] = f()
        except Exception:
            res[k] = {"tb": traceback.format_exc()[-1500:]}
        res[k + "_sec"] = round(time.time() - t0, 1)
        print(f"{k}: {res[k + '_sec']}초", flush=True)
if TASK in ("r29", "art", "smk"):
    S = samples()
    res["S_n"] = {k: v["n"] for k, v in S.items()}
    try:
        res[TASK] = {"r29": r29_probe, "art": art_probe, "smk": smk_probe}[TASK](S)
    except Exception:
        res[TASK + "_tb"] = traceback.format_exc()[-1500:]
IR = {"ira": ["메종키츠네", "가니", "컨버스", "팔로마울"], "irb": ["뉴발란스", "아디다스", "언더아머", "호카", "반스", "노스페이스"]}
if TASK in IR:
    try:
        res[TASK] = inreader(IR[TASK])
    except Exception:
        res[TASK + "_tb"] = traceback.format_exc()[-2500:]
enc_out(res)
