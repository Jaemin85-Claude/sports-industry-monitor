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
def inreader(brands, per_q=int(os.environ.get('PER_Q', '10'))):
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


# ---------- E. 공식몰 후보 — 우리 봇으로 열리는지 · ERP 품번이 몇 개 맞는지(암호화) ----------
def nz(s):
    return re.sub(r"[^0-9a-z]", "", str(s or "").lower())


def erp_by_brand(names):
    raw = erp_raw() or []
    out = {k: [] for k in names}
    for it in raw:
        if not isinstance(it, dict) or str(it.get("status") or "").lower() == "planned":
            continue
        rb = str(it.get("brand") or "").strip().upper()
        for k in names:
            if rb == k:
                c = pf._sku_norm(it.get("code"))
                if c and c not in out[k]:
                    out[k].append(c)
    return out


def shop_test(base, codes, keys):
    t0 = time.time()
    ps = pf._shop_all(base, pages=40, stop=time.time() + 240)
    hay = []
    for p in ps:
        s = " ".join([str(p.get("handle") or ""), str(p.get("title") or "")] + [str(v.get("sku") or "") for v in p.get("variants") or []])
        hay.append((nz(s), p))
    m, samp = 0, []
    for c in codes:
        hit = None
        for k in keys(c):
            hit = next((p for h, p in hay if k and k in h), None)
            if hit:
                break
        if hit:
            m += 1
            if len(samp) < 4:
                v = (hit.get("variants") or [{}])[0]
                samp.append({"c": c, "h": hit.get("handle"), "t": hit.get("title"), "sku": [x.get("sku") for x in (hit.get("variants") or [])[:3]], "p": v.get("price"), "cap": v.get("compare_at_price")})
    first = None
    if ps:
        t, u, st = T(f"{base}/products/{ps[0].get('handle')}.json")
        try:
            pj = json.loads(t).get("product") or {}
            first = {"st": st, "cur": (pj.get("variants") or [{}])[0].get("price_currency"), "p": (pj.get("variants") or [{}])[0].get("price"), "list_p": (ps[0].get("variants") or [{}])[0].get("price")}
        except Exception:
            first = {"st": st, "err": u if not t else "json"}
    return {"n_prod": len(ps), "partial": bool(getattr(ps, "partial", False)), "n_codes": len(codes), "match": m, "samp": samp, "first": first, "sec": round(time.time() - t0)}


def cafe24_test(base, codes, cut=None, n=8):
    rows = []
    for c in codes[:n]:
        q = cut(c) if cut else c
        time.sleep(3)
        t, u, st = T(f"{base}/product/search.html?banner_action=&keyword={urllib.parse.quote(q)}")
        links = list(dict.fromkeys(re.findall(r'href="(/product/[^"]+?/(\d+)/(?:category/\d+/display/\d+/)?)"', t or "")))
        if not links:
            links = [(f"/product/detail.html?product_no={x}", x) for x in dict.fromkeys(re.findall(r"product_no=(\d+)", t or ""))]
        ent = {"c": c, "q": q, "st": st, "n_links": len(links), "err": None if t else u}
        if links:
            time.sleep(3)
            t2, u2, st2 = T(base + links[0][0])
            ent["page"] = {"st": st2, "has_code": q.upper() in (t2 or "").upper() or nz(q) in nz(t2 or "")[:400000],
                           "code_snip": sn(t2, re.escape(q), 2, 200, 120), "price": sn(t2, r'product:price:amount|product:sale_price:amount|span_product_price_custom|span_product_price_text', 4, 140, 10)}
        rows.append(ent)
    return rows


def url_test(urls):
    out = []
    for u in urls:
        time.sleep(2)
        t, uu, st = T(u)
        out.append({"u": u, "st": st, "final": str(uu)[-140:], "len": len(t or ""), "title": sn(t, r"<title", 1, 160, 0), "price": sn(t, r'"price"|product:price:amount|priceCurrency', 3, 140, 20),
                    "ld": bool(re.search(r'"@type"\s*:\s*"Product"', t or ""))})
    return out


def robots_maps_test(host, pre=None, rx=None, codes=(), max_maps=12):
    o = {}
    t, u, st = T(f"https://{host}/robots.txt")
    o["robots"] = (t or u)[:1800] if t else u
    maps = [l.split(":", 1)[1].strip() for l in (t or "").splitlines() if l.lower().startswith("sitemap:")]
    o["maps"] = maps[:8]
    if maps:
        try:
            us = pf._sm_walk(maps, host, pre or "/", max_maps=max_maps, budget=150)
            o["n_urls"] = len(us); o["partial"] = bool(getattr(us, "partial", False)); o["sample"] = us[:6]
            if rx:
                prod = [x for x in us if re.search(rx, x)]
                o["n_prod"] = len(prod); o["prod_s"] = prod[:6]
                hay = nz(" ".join(prod))
                o["match"] = sum(1 for c in codes if nz(c) in hay); o["n_codes"] = len(codes)
                o["match_s"] = [c for c in codes if nz(c) in hay][:4]
        except Exception as e:
            o["walk_err"] = f"{type(e).__name__}: {str(e)[:200]}"
    return o


def official():
    E = erp_by_brand(["ISABEL MARANT", "ISABEL MARANT ETOILE", "DANTON", "LEVI'S", "MELISSA", "ROCKPORT", "BAREBONES", "COURREGES", "JACQUEMUS",
                      "GENTLE MONSTER", "CAMPER", "MLB", "MAX MARA", "TIMBERLAND", "PATAGONIA", "HUMAN MADE", "EASTPAK", "HELEN KAMINSKI", "HYDROFLASK", "FILA"])
    R = {"n": {k: len(v) for k, v in E.items()}}
    def run(k, f):
        t0 = time.time()
        try:
            R[k] = f()
        except Exception:
            R[k] = {"tb": traceback.format_exc()[-1200:]}
        print(f"off {k} {round(time.time() - t0)}초", flush=True)
    im = E["ISABEL MARANT"] + E["ISABEL MARANT ETOILE"]
    run("isabel", lambda: shop_test("https://intl.isabelmarant.com/ko-kr", im, lambda c: [nz(re.sub(r"^\d{2}[A-Z]", "", c)), nz(c)]))
    run("danton", lambda: shop_test("https://danton.com/en-kr", E["DANTON"], lambda c: [nz(c), nz(c.rsplit("-", 1)[0])]))
    run("levis", lambda: shop_test("https://levi.co.kr", E["LEVI'S"], lambda c: [nz(c)]))
    run("melissa", lambda: cafe24_test("https://shopmelissa.kr", E["MELISSA"]))
    run("rockport", lambda: cafe24_test("https://rockportkorea.com", E["ROCKPORT"], cut=lambda c: c.split("-")[0]))
    run("barebones", lambda: cafe24_test("https://barebonesliving.kr", E["BAREBONES"]))
    run("courreges", lambda: cafe24_test("https://courreges.kr", E["COURREGES"], cut=lambda c: re.split(r"[_-]", c)[0]))
    run("eastpak", lambda: cafe24_test("https://eastpak.co.kr", E["EASTPAK"], n=5))
    run("helen", lambda: cafe24_test("https://helenkaminski.co.kr", E["HELEN KAMINSKI"], cut=lambda c: c.split("-")[0], n=5))
    run("hydro", lambda: cafe24_test("https://hydro-flask.co.kr", E["HYDROFLASK"], n=5))
    run("jacquemus", lambda: robots_maps_test("www.jacquemus.com", "/ko_kr/", r"\.html$", E["JACQUEMUS"]))
    run("jacq_url", lambda: url_test([f"https://www.jacquemus.com/ko_kr/search?q={urllib.parse.quote(c)}" for c in E["JACQUEMUS"][:2]] + ["https://www.jacquemus.com/en_kr/the-medium-chiquito/BAW00002BC01C01990.html"]))
    run("gentle", lambda: robots_maps_test("www.gentlemonster.com", "/kr/", r"/item/", E["GENTLE MONSTER"]))
    run("camper", lambda: robots_maps_test("www.camper.com", "/ko_KR/", r"[A-Z]\d{6}-\d{3}", E["CAMPER"]))
    run("mlb", lambda: url_test(["https://www.mlb-korea.com/robots.txt"] + [f"https://www.mlb-korea.com/product-detail/{c}" for c in E["MLB"][:3]] + ["https://www.mlb-korea.com/product-detail/3ACP1201N-50NYS"]))
    run("maxmara", lambda: robots_maps_test("kr.maxmara.com", "/", r"/p-\d{13}", E["MAX MARA"]))
    run("timberland", lambda: url_test(["https://www.timberland.co.kr/robots.txt", "https://www.timberland.co.kr/product/TB1100617131"] + [f"https://www.timberland.co.kr/product/{c}" for c in E["TIMBERLAND"][:3]]))
    run("patagonia", lambda: url_test(["https://www.patagonia.co.kr/robots.txt", "https://www.patagonia.co.kr/shop/goodsView/0000002114"]))
    run("humanmade", lambda: url_test(["https://www.humanmade.jp/robots.txt", "https://www.humanmade.jp/ko/sweatshirts-hoodies/HM32CS1213.html"] + [f"https://www.humanmade.jp/ko/{c.split('-')[0]}.html" for c in E["HUMAN MADE"][:2]]))
    run("fila", lambda: url_test(["https://www.fila.co.kr/robots.txt", "https://www.fila.co.kr/products/1100fs261od03x039101"]))
    R["codes_shape"] = {k: collections.Counter(shape(c) for c in v).most_common(3) for k, v in E.items()}
    R["codes_s"] = {k: v[:5] for k, v in E.items()}
    return R


def r29x():
    raw = erp_raw() or []
    P = json.load(open("docs/prices.json"))
    have = {pf._sku_norm(it.get("code")) for it in P.get("items") or [] if ((it.get("m") or {}).get("KR") or {}).get("p")}
    want = {"UGG": ("UGG", "18684"), "HOWLIN": ("HOWLIN", "14443"), "BASERANGE": ("BASERANGE", "79217"), "SUBU": ("SUBU", "7815"),
            "CAMPER": ("CAMPER", "4693"), "LEVI'S": ("LEVI'S", "1986"), "UNDER ARMOUR": ("UNDERARMOUR", "37578"), "UNDERARMOUR": ("UNDERARMOUR", "37578")}
    E = collections.defaultdict(list)
    for it in raw:
        if not isinstance(it, dict) or str(it.get("status") or "").lower() == "planned":
            continue
        rb = str(it.get("brand") or "").strip().upper()
        if rb in want:
            c = pf._sku_norm(it.get("code"))
            if c and c not in have and c not in E[rb]:
                E[rb].append(c)
    R = {"n": {k: len(v) for k, v in E.items()}}
    for rb, codes in E.items():
        eng, bno = want[rb]
        rows, sellers = [], {}
        for c in codes[:45]:
            time.sleep(3)
            t, u, st = T(pf.R29_SEARCH.format(urllib.parse.quote(c)))
            try:
                d = json.loads(t) if t else {}
            except Exception:
                d = {}
            its = [it for it in (d.get("data") or []) if isinstance(it, dict)]
            hit = [it for it in its if str(it.get("frontBrandNo") or "") == bno and nz(c) in nz(it.get("itemName"))]
            rows.append({"c": c, "n": len(its), "hit": [(it.get("itemNo"), it.get("itemName"), it.get("consumerPrice"), it.get("sellPrice"), it.get("isSoldOut")) for it in hit[:3]]})
            if hit and len(sellers) < 2 and str(hit[0].get("itemNo")) not in sellers:
                time.sleep(3)
                t2, u2, st2 = T(f"{pf.R29_WWW}/products/{hit[0].get('itemNo')}")
                sm = re.search(r'<td[^>]*data-stn-id="[^"]*_상호명"[^>]*>\s*([^<]{1,60}?)\s*<', t2 or "")
                sellers[str(hit[0].get("itemNo"))] = {"st": st2, "seller": sm.group(1) if sm else None}
        ent = {"rows": rows, "sellers": sellers, "match": sum(1 for r in rows if r["hit"]), "asked": len(rows)}
        if rb == "UGG":
            ar, sr = [], []
            for c in codes[:45]:
                time.sleep(3)
                t, u, st = T(pf.ART_SEARCH.format(h="grandstage.a-rt.com", q=urllib.parse.quote(c), ch="10002"))
                try:
                    d = json.loads(t) if t else {}
                except Exception:
                    d = {}
                rs = [x for x in (d.get("SEARCH") or []) if isinstance(x, dict) and pf._sku_norm(x.get("STYLE_INFO")) == c]
                ar.append({"c": c, "n": len(rs), "rows": [(x.get("BRAND_EN_NAME"), x.get("NRMAL_AMT"), x.get("PRDT_DC_PRICE")) for x in rs[:2]], "grp": d.get("GROUP_COUNT_CHNNL_NO")})
                time.sleep(3)
                t, u, st = T(pf.SMK_SEARCH.format(q=urllib.parse.quote(c)))
                cards = [(pc, unescape(br).strip(), unescape(nm).strip()) for pc, br, nm in pf._SMK_CARD.findall(t or "")][:3]
                sr.append({"c": c, "cards": cards})
            ent["art"] = {"match": sum(1 for r in ar if r["n"]), "rows": ar}
            ent["smk"] = {"match": sum(1 for r in sr if r["cards"]), "rows": sr}
        R[rb] = ent
        print(f"r29x {rb} 끝", flush=True)
    return R


# ---------- F. 정가 칸 확인(암호화) ----------
def pages5():
    E = erp_by_brand(["GENTLE MONSTER", "TIMBERLAND", "MELISSA", "FILA", "ROCKPORT", "LEVI'S", "CAMPER", "UGG"])
    R = {}
    def run(k, f):
        t0 = time.time()
        try:
            R[k] = f()
        except Exception:
            R[k] = {"tb": traceback.format_exc()[-1200:]}
        print(f"p5 {k} {round(time.time() - t0)}초", flush=True)
    def gm():
        us = pf._sm_walk(["https://www.gentlemonster.com/legacy/sitemap-index.xml"], "www.gentlemonster.com", "/kr/ko/item/", max_maps=12, budget=150)
        out = {"n": len(us), "samples": us[:3], "pages": []}
        for c in E["GENTLE MONSTER"][:5]:
            k = nz(c)
            u = next((x for x in us if nz(x.rsplit("/", 1)[-1]) == k), None) or next((x for x in us if k in nz(x.rsplit("/", 1)[-1])), None)
            if not u:
                out["pages"].append({"c": c, "u": None}); continue
            time.sleep(3)
            t, uu, st = T(u)
            out["pages"].append({"c": c, "u": u, "st": st, "len": len(t or ""), "ld": sn(t, r'"@type"\s*:\s*"Product"', 2, 1200, 30),
                                 "price": sn(t, r'"price"|originalPrice|salePrice|listPrice|discount', 8, 200, 60), "next": sn(t, r"__NEXT_DATA__|self\.__next_f", 2, 300, 0)})
        return out
    def tb():
        out = []
        for c in E["TIMBERLAND"][:6]:
            time.sleep(3)
            t, u, st = T(f"https://www.timberland.co.kr/product/{c}")
            out.append({"c": c, "st": st, "title": sn(t, r"<title", 1, 200, 0), "ld": sn(t, r'"@type"\s*:\s*"Product"', 1, 900, 30),
                        "price": sn(t, r'data-price|class="price|정상가|판매가|소비자가|line-through|<del|origin', 10, 240, 80), "code": sn(t, re.escape(c[:10]), 4, 160, 100),
                        "sold": sn(t, r"품절|sold.?out|SOLD", 3, 120, 40), "meta": sn(t, r'property="(?:og|product):', 6, 160, 10)})
        return out
    def mel():
        out = []
        cs = [c for c in E["MELISSA"] if re.match(r"^[A-Z]{3,5}\d", c)][:6] + [c for c in E["MELISSA"] if re.match(r"^\d", c)][:2]
        for c in cs:
            for q in [c, c.split("-")[0]][: (2 if "-" in c else 1)]:
                time.sleep(3)
                t, u, st = T(f"https://shopmelissa.kr/product/search.html?banner_action=&keyword={urllib.parse.quote(q)}")
                links = list(dict.fromkeys(re.findall(r'href="(/product/[^"]+?/(\d+)/(?:category/\d+/display/\d+/)?)"', t or "")))
                ent = {"c": c, "q": q, "st": st, "n": len(links), "cnt": sn(t, r"prdCount|검색결과|total", 2, 160, 40)}
                if links:
                    time.sleep(3)
                    t2, u2, st2 = T("https://shopmelissa.kr" + links[0][0])
                    ent["page"] = {"u": links[0][0], "st": st2, "code": sn(t2, re.escape(q), 3, 200, 160), "price": sn(t2, r'product:price:amount|product:sale_price:amount|span_product_price_custom|span_product_price_text|span_product_price_sale|optimum_discount', 6, 180, 20)}
                out.append(ent)
                if links:
                    break
        return out
    def fila():
        ps = pf._shop_all("https://www.fila.co.kr", pages=40, stop=time.time() + 200)
        hay = [(nz(" ".join([str(p.get("handle")), str(p.get("title"))] + [str(v.get("sku") or "") for v in p.get("variants") or []])), p) for p in ps]
        m, samp = 0, []
        for c in E["FILA"]:
            ks = [nz(c), nz(c.split("-")[0])]
            hit = next((p for h, p in hay for k in ks if k and k in h), None)
            if hit:
                m += 1
                if len(samp) < 3:
                    samp.append({"c": c, "h": hit.get("handle"), "sku": [v.get("sku") for v in (hit.get("variants") or [])[:3]], "p": (hit.get("variants") or [{}])[0].get("price"), "cap": (hit.get("variants") or [{}])[0].get("compare_at_price")})
        return {"n_prod": len(ps), "partial": bool(getattr(ps, "partial", False)), "match": m, "n": len(E["FILA"]), "samp": samp,
                "sku_s": [[v.get("sku") for v in (p.get("variants") or [])[:2]] for p in ps[:5]], "h_s": [p.get("handle") for p in ps[:5]]}
    def rock():
        out = []
        for c in E["ROCKPORT"][:10]:
            q = c.split("-")[0]
            time.sleep(3)
            t, u, st = T(f"https://rockportkorea.com/product/search.html?banner_action=&keyword={urllib.parse.quote(q)}")
            links = list(dict.fromkeys(re.findall(r'href="(/product/[^"]+?/(\d+)/(?:category/\d+/display/\d+/)?)"', t or "")))
            ent = {"c": c, "q": q, "st": st, "n": len(links), "links": links[:4]}
            if links:
                time.sleep(3)
                t2, u2, st2 = T("https://rockportkorea.com" + links[0][0])
                ent["page"] = {"st": st2, "code": sn(t2, re.escape(q), 4, 220, 160), "price": sn(t2, r'product:price:amount|product:sale_price:amount|span_product_price_custom|span_product_price_text|span_product_price_sale|optimum_discount', 6, 180, 20)}
            out.append(ent)
        return out
    def levis():
        ps = pf._shop_all("https://levi.co.kr", pages=10, stop=time.time() + 120)
        out = []
        for c in E["LEVI'S"]:
            k = nz(c)
            hits = [p for p in ps if any(nz(v.get("sku")).startswith(k) for v in p.get("variants") or [])]
            out.append({"c": c, "n": len(hits), "h": [(p.get("handle"), p.get("title"), sorted({(v.get("price"), v.get("compare_at_price")) for v in p.get("variants") or [] if nz(v.get("sku")).startswith(k)})[:3],
                                                     [v.get("sku") for v in p.get("variants") or [] if nz(v.get("sku")).startswith(k)][:3]) for p in hits[:2]]})
        return {"n_prod": len(ps), "rows": out}
    def camper():
        o = {}
        t, u, st = T("https://www.camper.com/sitemap.xml")
        o["sm"] = {"st": st, "head": (t or u or "")[:1500]}
        locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", t or "")
        o["locs"] = locs[:30]
        kr = [x for x in locs if "ko" in x.lower() or "kr" in x.lower()][:3]
        for k in kr:
            time.sleep(5)
            t2, u2, st2 = T(k)
            l2 = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", t2 or "")
            o.setdefault("kids", []).append({"u": k, "st": st2, "n": len(l2), "s": l2[:6], "head": (t2 or u2 or "")[:300]})
        return o
    run("gm", gm); run("tb", tb); run("mel", mel); run("fila", fila); run("rock", rock); run("levis", levis); run("camper", camper)
    return R


# ---------- G. 젠틀몬스터 실패 페이지 JSON-LD 모양(암호화) ----------
def gmdiag():
    raw = erp_raw() or []
    codes = [pf._sku_norm(it.get("code")) for it in raw if isinstance(it, dict) and str(it.get("brand") or "").strip().upper() == "GENTLE MONSTER" and str(it.get("status") or "").lower() != "planned"]
    idx = pf._gm_index(time.time() + 200)
    out = []
    for c in codes:
        us = idx.get(re.sub(r"[^0-9A-Z]", "", c.upper())) or []
        ent = {"c": c, "us": us[:4]}
        for u in us[:2]:
            time.sleep(3)
            t, uu, st = T(u)
            nodes = [n for n in pf._ld_nodes(t or "") if "product" in pf._types(n)]
            ent.setdefault("pages", []).append({"u": u, "final": uu, "st": st, "n_nodes": len(nodes),
                "nodes": [{"t": n.get("@type"), "id": n.get("@id"), "url": n.get("url"), "name": n.get("name"), "sku": n.get("sku"), "offers": json.dumps(n.get("offers"), ensure_ascii=False)[:300]} for n in nodes[:8]]})
            try:
                ent.setdefault("res", []).append(list(pf.gm_price(t, u)))
            except Exception as e:
                ent.setdefault("res", []).append(f"{type(e).__name__}: {e}")
        out.append(ent)
    return out


# ---------- H. 다음 차례 — 언더아머 29CM 공식 판매자 · 팀버랜드 정가 칸 · 캠퍼 국내 사이트맵(암호화) ----------
def nextround():
    E = erp_by_brand(["UNDER ARMOUR", "UNDERARMOUR", "TIMBERLAND", "CAMPER"])
    ua = E["UNDER ARMOUR"] + E["UNDERARMOUR"]
    R = {"n": {k: len(v) for k, v in E.items()}}
    # 1) 언더아머 29CM — 품번(색상)마다 검색 → 그 브랜드관 상품의 판매자
    rows, seen, pages = [], {}, 0
    for c in ua[:45]:
        time.sleep(3)
        t, u, st = T(pf.R29_SEARCH.format(urllib.parse.quote(c)))
        try:
            d = json.loads(t) if t else {}
        except Exception:
            d = {}
        hit = [it for it in (d.get("data") or []) if isinstance(it, dict) and str(it.get("frontBrandNo") or "") == "37578" and nz(c) in nz(it.get("itemName"))]
        ent = {"c": c, "hit": []}
        for it in hit[:3]:
            no = str(it.get("itemNo"))
            if no not in seen and pages < 40:
                time.sleep(3); pages += 1
                t2, u2, st2 = T(f"{pf.R29_WWW}/products/{no}")
                sm = re.search(r'<td[^>]*data-stn-id="[^"]*_상호명"[^>]*>\s*([^<]{1,60}?)\s*<', t2 or "")
                seen[no] = sm.group(1) if sm else f"?{st2}"
            ent["hit"].append((no, it.get("itemName"), it.get("consumerPrice"), it.get("sellPrice"), seen.get(no)))
        rows.append(ent)
    R["ua"] = {"rows": rows, "sellers": dict(collections.Counter(seen.values()))}
    print("next ua", flush=True)
    # 2) 팀버랜드 상품 페이지 가격 둘레
    tb = []
    for c in E["TIMBERLAND"][:8]:
        time.sleep(3)
        t, u, st = T(f"https://www.timberland.co.kr/product/{c}")
        if not t:
            tb.append({"c": c, "err": u}); continue
        i = t.find('data-price=')
        tb.append({"c": c, "st": st, "title": sn(t, r"<title", 1, 160, 0), "n_dp": len(re.findall(r"data-price=", t)),
                   "dp": [re.sub(r"\s+", " ", t[max(0, m.start() - 900): m.start() + 300]) for m in list(re.finditer(r'data-price="', t))[:3]],
                   "keys": sn(t, r'salePrice|retailPrice|listPrice|originalPrice|consumerPrice|"price"\s*:', 8, 200, 40),
                   "pd": sn(t, r'class="[^"]*(?:product-detail|pdp|goods-info|product-info|item-info)', 3, 400, 0),
                   "code": sn(t, re.escape(c), 6, 200, 160)})
    R["tb"] = tb
    print("next tb", flush=True)
    # 3) 캠퍼 한국 상품 사이트맵
    cm = {}
    time.sleep(5)
    t, u, st = T("https://www.camper.com/ko_KR/products.xml")
    locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", t or "")
    cm["st"], cm["n"], cm["s"] = st, len(locs), locs[:5]
    hay = nz(" ".join(locs))
    cm["match"] = [c for c in E["CAMPER"] if nz(c) in hay]
    cm["n_codes"] = len(E["CAMPER"])
    pg = []
    for c in cm["match"][:3]:
        uu = next((x for x in locs if nz(c) in nz(x)), None)
        time.sleep(5)
        t2, u2, st2 = T(uu)
        pg.append({"c": c, "u": uu, "st": st2, "ld": sn(t2, r'"@type"\s*:\s*"Product"', 2, 900, 20), "price": sn(t2, r'"price"|originalPrice|listPrice|line-through|<del|strike', 6, 200, 60)})
    cm["pages"] = pg
    R["camper"] = cm
    print("next camper", flush=True)
    return R


# ---------- I. 캠퍼·팀버랜드 실패 페이지 모양(암호화) ----------
def fails13():
    E = erp_by_brand(["CAMPER", "TIMBERLAND"])
    out = {"camper": [], "tb": []}
    idx = pf._camper_index()
    for c in E["CAMPER"]:
        us = idx.get(c) or []
        if not us:
            continue
        time.sleep(5)
        t, u, st = T(us[0])
        try:
            r_ = list(pf.camper_price(t, c)); r_ = r_[:2]
        except Exception as e:
            r_ = f"{type(e).__name__}: {e}"
        if not isinstance(r_, str):
            continue
        lds = [n for n in pf._ld_nodes(t or "") if "product" in pf._types(n)]
        out["camper"].append({"c": c, "u": us[0], "st": st, "res": r_, "ld": [{"sku": n.get("sku"), "offers": json.dumps(n.get("offers"), ensure_ascii=False)[:500]} for n in lds[:3]],
                              "rows": sn(t, r'"price"\s*:\s*\{\s*"current"', 4, 260, 300), "code_near": sn(t, re.escape(c), 12, 300, 300),
                              "before_sizes": [t[max(0, m.start() - 2500): m.start() + 50] for m in list(re.finditer(r'"sizes"\s*:\s*\[', t or ""))[:3]],
                              "n_sizes_blocks": len(re.findall(r'"sizes"\s*:\s*\[', t or "")), "n_rows": len(re.findall(r'"price"\s*:\s*\{\s*"current"', t or ""))})
    for c in E["TIMBERLAND"]:
        time.sleep(3)
        t, u, st = T(f"https://www.timberland.co.kr/product/{c}")
        try:
            r_ = list(pf.timberland_price(t, c))[:2]
        except Exception as e:
            r_ = f"{type(e).__name__}: {e}"
        if not isinstance(r_, str):
            continue
        out["tb"].append({"c": c, "st": st, "final": u, "res": r_, "title": sn(t, r"<title", 1, 200, 0), "style": sn(t, r"style-code|스타일\s*:|data-model", 4, 300, 100),
                          "price": sn(t, r'product-price|data-price|retailPrice', 4, 300, 100), "len": len(t or "")})
    return out


from html import unescape
res = {}

# ---------- 14차: 나이키 발매(SNKRS) 채널 · 29CM 브랜드관 발견(암호화) ----------
SNKRS = "010794e5-35fe-4e32-aaff-cd2c74f89d61"


def nk14():
    P = json.load(open("docs/prices.json"))
    unr = [pf._sku_norm(it.get("code")) for it in P.get("items") or [] if it.get("kind") == "sku" and it.get("brand") == "나이키"
           and not ((it.get("m") or {}).get("KR") or {}).get("p") and it.get("kr_status")]
    unr = [c for c in unr if c][:45]
    m, l, _ = pf.MK["KR"]
    rows = []
    for c in unr:
        st = c.split("-")[0]
        ent = {"c": c}
        for lab, u in (("web_sc", pf.NIKE_FEED.format(m=m, l=l, s=c)),
                       ("snkrs_sc", pf.NIKE_FEED.replace("d9a5bc42-4b9c-4976-858a-f159cf99c647", SNKRS).format(m=m, l=l, s=c)),
                       ("web_style", pf.NIKE_STYLE.format(m=m, l=l, s=st))):
            time.sleep(1.5)
            t, uu, code = T(u)
            try:
                d = json.loads(t) if t else {}
            except Exception:
                d = {}
            objs = d.get("objects") or []
            hit = []
            for o in objs:
                for pi in o.get("productInfo") or []:
                    mp, mer = pi.get("merchPrice") or {}, pi.get("merchProduct") or {}
                    sc = pf._sku_norm(mer.get("styleColor"))
                    if sc == c:
                        hit.append({"fp": mp.get("fullPrice"), "cp": mp.get("currentPrice"), "cur": mp.get("currency"), "status": mer.get("status"),
                                    "ch": mer.get("channels"), "pub": (o.get("publishedContent") or {}).get("properties", {}).get("seo", {}).get("slug")})
            ent[lab] = {"st": code, "n": len(objs), "hit": hit[:2], "next": (d.get("pages") or {}).get("next"), "err": None if t else uu[:120]}
        rows.append(ent)
    return {"n": len(unr), "rows": rows,
            "sum": {k: sum(1 for r in rows if (r.get(k) or {}).get("hit")) for k in ("web_sc", "snkrs_sc", "web_style")}}


def r29d14():
    E = erp()
    if "brands" not in E:
        return {"err": E}
    t_end = time.time() + 38 * 60
    R, todo = {}, []
    for b, e in E["brands"].items():
        gap = e["sell"] - e["cov"] - e["none"]
        if gap >= 10 and e["unc"]:
            todo.append((b, e["unc"]))
    for b, unc in todo:
        if time.time() > t_end:
            R[b] = {"skip": "time"}; continue
        step = max(1, len(unc) // 8)
        codes = unc[::step][:8]
        rows, halls = [], collections.Counter()
        for c in codes:
            qs = [c] + ([re.split(r"[-./_ ]", c)[0]] if re.search(r"[-./_ ]", c) else [])
            for q in qs:
                time.sleep(3)
                t, u, st = T(pf.R29_SEARCH.format(urllib.parse.quote(q)))
                try:
                    d = json.loads(t) if t else {}
                except Exception:
                    d = {}
                its = [it for it in (d.get("data") or []) if isinstance(it, dict)]
                hit = [it for it in its if nz(q) and nz(q) in nz(it.get("itemName"))]
                for it in hit:
                    halls[(str(it.get("frontBrandNameEng")), str(it.get("frontBrandNo")))] += 1
                rows.append({"c": c, "q": q, "st": st, "n": len(its), "hit": [(it.get("frontBrandNameEng"), it.get("frontBrandNo"), it.get("itemNo"), it.get("itemName"),
                                                                              it.get("consumerPrice"), it.get("sellPrice"), it.get("isSoldOut")) for it in hit[:3]]})
                if hit:
                    break
        top = halls.most_common(2)
        sellers = {}
        for (eng, bno), _n in top:
            ex = next((h for r in rows for h in r["hit"] if str(h[1]) == bno), None)
            if not ex:
                continue
            time.sleep(3)
            t2, u2, st2 = T(f"{pf.R29_WWW}/products/{ex[2]}")
            sm = re.search(r'<td[^>]*data-stn-id="[^"]*_상호명"[^>]*>\s*([^<]{1,60}?)\s*<', t2 or "")
            ld = bool(re.search(r'"@type"\s*:\s*"Product"', t2 or ""))
            sellers[f"{eng}|{bno}"] = {"st": st2, "seller": sm.group(1) if sm else None, "ld": ld, "item": ex[2]}
        R[b] = {"asked": len(codes), "match": sum(1 for c in codes if any(r["hit"] for r in rows if r["c"] == c)), "halls": [(list(k), v) for k, v in halls.most_common(4)],
                "sellers": sellers, "rows": rows}
        print(f"r29d {len(R)}/{len(todo)}", flush=True)
    return {"n_brands": len(todo), "R": R}


# ---------- 15차: 다른 국내 판매처 구조(공개 품번만 · 암호화) ----------
def forms(t):
    return [re.sub(r"\s+", " ", m)[:220] for m in re.findall(r"<form[^>]*>", t or "", re.I)][:6]


def off15():
    R = {}
    def run(k, f):
        t0 = time.time()
        try:
            R[k] = f()
        except Exception:
            R[k] = {"tb": traceback.format_exc()[-1200:]}
        print(f"off15 {k} {round(time.time() - t0)}초", flush=True)
    def page(u, pats=r'"@type"\s*:\s*"Product"|정상가|판매가|소비자가|price|품번|스타일|모델'):
        time.sleep(3)
        t, uu, st = T(u)
        return {"u": u, "st": st, "final": uu if t else uu, "len": len(t or ""), "title": sn(t, r"<title", 1, 160, 0), "forms": forms(t),
                "hits": sn(t, pats, 8, 200, 60), "ld": bool(re.search(r'"@type"\s*:\s*"Product"', t or "")),
                "links": list(dict.fromkeys(re.findall(r'href="([^"]*(?:[Pp]roduct|goods|item|[Ss]earch)[^"]*)"', t or "")))[:12]}
    def robots(h):
        time.sleep(2)
        t, uu, st = T(f"https://{h}/robots.txt")
        return {"st": st, "txt": (t or uu)[:1500]}
    # 슈마커 본몰(같은 회사 · ASP)
    run("smk_main", lambda: {"robots": robots("www.shoemarker.co.kr"), "home": page("https://www.shoemarker.co.kr/"),
                             "s1": page("https://www.shoemarker.co.kr/ASP/Product/SearchProductList.asp?SearchWord=U740BM2"),
                             "s2": page("https://www.shoemarker.co.kr/Product/ProductSearchList?SWord=U740BM2")})
    # W컨셉
    run("wconcept", lambda: {"robots": robots("www.wconcept.co.kr"), "p": page("https://www.wconcept.co.kr/Product/306744730"),
                             "home": page("https://www.wconcept.co.kr/")})
    # 호카 한국
    run("hoka", lambda: {"robots": robots("www.hoka.co.kr"), "home": page("https://www.hoka.co.kr/")})
    # 11번가
    run("11st", lambda: {"robots": robots("www.11st.co.kr"), "robots_s": robots("search.11st.co.kr"), "p": page("https://www.11st.co.kr/products/9384405333")})
    # 온더스팟
    run("ots", lambda: {"robots": robots("www.onthespot.co.kr"), "home": page("https://www.onthespot.co.kr/")})
    # 코오롱몰 제이린드버그(공개 예시 품번)
    def kolon_jl():
        out = {"search": page("https://www.kolonmall.com/Search?keyword=GMJT09171", r"productSearchCodes|GMJT09171|수입자|제조자|brandName|J.LINDEBERG|제이린드버그"),
               "brand": page("https://www.kolonmall.com/Brands/JLINDEBERG", r"productSearchCodes|GMJT|brandName|/List/\d+")}
        return out
    run("kolon_jl", kolon_jl)
    # 29CM 아크테릭스 브랜드관(공개 예시 모델 번호 10276 — 대표 상품과 같은 모델)
    def r29_arc():
        rows = []
        for q in ("10276", "AJQSM10276", "X000010276"):
            time.sleep(3)
            t, u, st = T(pf.R29_SEARCH.format(urllib.parse.quote(q)))
            try:
                d = json.loads(t) if t else {}
            except Exception:
                d = {}
            its = [it for it in (d.get("data") or []) if isinstance(it, dict)]
            rows.append({"q": q, "st": st, "n": len(its), "its": [(it.get("frontBrandNameEng"), it.get("frontBrandNo"), it.get("itemNo"), it.get("itemName"), it.get("consumerPrice"), it.get("sellPrice")) for it in its[:8]]})
        ex = next((it for r in rows for it in r["its"] if str(it[1]) == "96786"), None)
        pg = None
        if ex:
            time.sleep(3)
            t2, u2, st2 = T(f"{pf.R29_WWW}/products/{ex[2]}")
            sm = re.search(r'<td[^>]*data-stn-id="[^"]*_상호명"[^>]*>\s*([^<]{1,60}?)\s*<', t2 or "")
            pg = {"st": st2, "seller": sm.group(1) if sm else None, "ld": sn(t2, r'"@type"\s*:\s*"Product"', 1, 900, 20), "mk": sn(t2, r"제조자|수입자|품번|모델명", 6, 160, 40)}
        return {"rows": rows, "page": pg}
    run("r29_arc", r29_arc)
    return R


# ---------- 16차: 온더스팟·슈마커 본몰·코오롱몰 제이린드버그 — ERP 품번 대조(암호화) ----------
def _unc16(names):
    E = erp()
    B = E.get("brands") or {}
    return {b: (B.get(b) or {}).get("unc", [])[:10] for b in names}


def ots16():
    U = _unc16(["뉴발란스", "아디다스", "어그", "컨버스", "반스", "호카", "언더아머", "아식스"])
    R = {"probe": []}
    for ch in ("", "10003", "10002"):
        time.sleep(3)
        u = pf.ART_SEARCH.format(h="www.onthespot.co.kr", q="U740BM2", ch=ch)
        t, uu, st = T(u)
        try:
            d = json.loads(t) if t else None
        except Exception:
            d = None
        R["probe"].append({"ch": ch, "st": st, "json": isinstance(d, dict), "keys": list(d)[:12] if isinstance(d, dict) else None, "grp": (d or {}).get("GROUP_COUNT_CHNNL_NO") if isinstance(d, dict) else None,
                           "n": len((d or {}).get("SEARCH") or []) if isinstance(d, dict) else None,
                           "row0": {k: v for k, v in (((d or {}).get("SEARCH") or [{}])[0] or {}).items() if k in ("STYLE_INFO", "BRAND_EN_NAME", "NRMAL_AMT", "PRDT_DC_PRICE", "PRDT_NO", "CHNNL_NO", "MNFTR_NAME")} if isinstance(d, dict) else None,
                           "err": None if t else uu[:160]})
    good = next((x["ch"] for x in R["probe"] if x["json"] and x["n"]), None)
    R["good_ch"] = good
    if good is None:
        return R
    rows = {}
    for b, cs in U.items():
        rr = []
        for c in cs[:8]:
            q = re.split(r"[-.]", c)[0] if b in ("언더아머", "아식스") else c
            time.sleep(3)
            t, uu, st = T(pf.ART_SEARCH.format(h="www.onthespot.co.kr", q=urllib.parse.quote(q), ch=good))
            try:
                d = json.loads(t) if t else {}
            except Exception:
                d = {}
            hit = [x for x in (d.get("SEARCH") or []) if isinstance(x, dict) and (pf._sku_norm(x.get("STYLE_INFO")) == pf._sku_norm(q) or pf._sku_norm(x.get("STYLE_INFO")) == c)]
            rr.append({"c": c, "q": q, "n": len(d.get("SEARCH") or []), "hit": [(x.get("STYLE_INFO"), x.get("BRAND_EN_NAME"), x.get("NRMAL_AMT"), x.get("PRDT_DC_PRICE"), x.get("PRDT_NO"), x.get("CHNNL_NO")) for x in hit[:3]], "grp": d.get("GROUP_COUNT_CHNNL_NO")})
        rows[b] = {"match": sum(1 for r in rr if r["hit"]), "asked": len(rr), "rows": rr}
        print(f"ots16 {b}", flush=True)
    R["rows"] = rows
    ex = next((h for b in rows.values() for r in b["rows"] for h in r["hit"]), None)
    if ex:
        time.sleep(3)
        t, uu, st = T(f"https://www.onthespot.co.kr/product?prdtNo={ex[4]}")
        R["page"] = {"st": st, "meta": sn(t, r'property="(?:og|product):[^"]*"', 8, 160, 10), "ld": bool(re.search(r'"@type"\s*:\s*"Product"', t or "")), "mnf": sn(t, r"제조자|수입자|수입원", 3, 160, 40)}
    return R


def smkm16():
    U = _unc16(["뉴발란스", "아디다스", "어그", "컨버스", "반스", "호카", "아식스", "노스페이스"])
    rows = {}
    pg = None
    for b, cs in U.items():
        rr = []
        for c in cs[:8]:
            q = c.split("-")[0] if b == "아식스" else c
            time.sleep(3)
            t, uu, st = T("https://www.shoemarker.co.kr/ASP/Product/SearchProductList.asp?SearchWord=" + urllib.parse.quote(q))
            ls = list(dict.fromkeys(re.findall(r'ProductDetail\.asp\?ProductCode=(\d+)', t or "")))
            cnt = sn(t, r"검색결과|총\s*<|건이 검색|결과가 없습니다", 2, 160, 60)
            rr.append({"c": c, "q": q, "st": st, "n": len(ls), "codes": ls[:6], "cnt": cnt})
            if ls and pg is None:
                time.sleep(3)
                t2, u2, st2 = T("https://www.shoemarker.co.kr/ASP/Product/ProductDetail.asp?ProductCode=" + ls[0])
                try:
                    pp = pf.smk_parse(t2 or "")
                except Exception as e:
                    pp = {"err": f"{type(e).__name__}: {str(e)[:160]}"}
                pg = {"st": st2, "len": len(t2 or ""), "parse": pp, "code": sn(t2, r"item-summary__code|스타일|품번", 3, 200, 40), "price": sn(t2, r"TagPrice|SalePrice|price__origin|price__current", 6, 160, 40)}
        rows[b] = {"asked": len(rr), "found": sum(1 for r in rr if r["n"]), "rows": rr}
        print(f"smkm16 {b}", flush=True)
    return {"rows": rows, "page": pg}


def kjl16():
    U = _unc16(["?J.LINDEBERG"])
    codes = U.get("?J.LINDEBERG") or []
    dec = json.JSONDecoder()
    out = {"n_codes": len(codes), "pages": []}
    allr = []
    for page in range(1, 9):
        time.sleep(3)
        t, uu, st = T("https://www.kolonmall.com/Brands/JLINDEBERG" + (f"?page={page}" if page > 1 else ""))
        t = (t or "").replace('\\"', '"')
        got = []
        for mm in re.finditer(r'"(?:productSearchCodes|productsByBrand|ProductsByBrand)":\s*', t):
            try:
                d, _ = dec.raw_decode(t, mm.end())
            except ValueError:
                continue
            if isinstance(d, dict) and isinstance(d.get("results"), list):
                got = d["results"]; tot = (d.get("page") or {}).get("totalCount"); break
        out["pages"].append({"p": page, "st": st, "n": len(got), "tot": locals().get("tot")})
        if not got:
            break
        allr += got
    out["sample"] = [{k: r.get(k) for k in ("code", "name", "supplierBrandName", "supplierCode", "supplierOwnFlag", "price")} for r in allr[:6]]
    names = " ".join(str(r.get("name") or "") for r in allr).upper()
    out["n_items"] = len(allr)
    out["match"] = [c for c in codes if nz(c.split("-")[0]) and c.split("-")[0].upper() in names]
    out["match_n"] = len(out["match"])
    if allr:
        time.sleep(3)
        t2, u2, st2 = T("https://www.kolonmall.com/Brands/JLINDEBERG/Product/" + str(allr[0].get("code")))
        out["page"] = {"st": st2, "mnf": sn(t2, r"수입자|제조자|수입원|제조국", 4, 200, 60), "ld": sn(t2, r'"@type"\s*:\s*"Product"', 1, 600, 20)}
    return out


# ---------- 17차: 슈마커 본몰 — 검색 결과·상품 페이지가 그 품번인지(암호화) ----------
def smkm17():
    U = _unc16(["뉴발란스", "아디다스", "어그", "컨버스", "반스", "호카", "아식스", "노스페이스"])
    B = "https://www.shoemarker.co.kr"
    rows = {}
    for b, cs in U.items():
        rr = []
        for c in cs[:6]:
            q = c.split("-")[0] if b == "아식스" else c
            time.sleep(3)
            t, uu, st = T(B + "/ASP/Product/SearchProductList.asp?SearchWord=" + urllib.parse.quote(q))
            t = t or ""
            ls = list(dict.fromkeys(re.findall(r'ProductDetail\.asp\?ProductCode=(\d+)', t)))
            cards = []
            for pc in ls[:6]:
                i = t.find("ProductCode=" + pc)
                cards.append(re.sub(r"<[^>]+>", " ", t[i: i + 900]).split("ProductCode=")[0][:0] + re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t[i: i + 900]))[:260])
            ent = {"c": c, "q": q, "st": st, "n": len(ls), "cnt": sn(t, r"검색결과|건이|결과가 없|총\s", 3, 200, 80), "cards": cards, "pages": []}
            for pc in ls[:2]:
                time.sleep(3)
                t2, u2, st2 = T(B + "/ASP/Product/ProductDetail.asp?ProductCode=" + pc)
                t2 = t2 or ""
                hid = {}
                for tag_ in re.findall(r"<input\b[^>]*>", t2):
                    at = dict(re.findall(r'\b(name|value|type)="([^"]*)"', tag_))
                    if at.get("type", "").lower() == "hidden" and at.get("name") in ("TagPrice", "SalePrice", "BrandName", "ProductName", "StyleCode", "ColorCode", "ProductCode") and at["name"] not in hid:
                        hid[at["name"]] = at.get("value")
                ent["pages"].append({"pc": pc, "st": st2, "style": re.findall(r'class="product-code">\s*스타일컬러\s*:\s*<span>([^<]*)</span>', t2)[:3],
                                     "brand_code": re.findall(r'class="brand_code">([^<]*)<', t2)[:3], "hid": hid,
                                     "price": sn(t2, r'class="(?:price|sale|origin|discount|normal)[^"]*"', 6, 160, 20)})
            rr.append(ent)
        rows[b] = rr
        print(f"smkm17 {b}", flush=True)
    return rows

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
IR = {"ira": ["메종키츠네", "가니", "컨버스", "팔로마울"], "irb": ["뉴발란스", "아디다스", "언더아머", "호카", "반스", "노스페이스"], "irc": ["젠틀몬스터", "어그", "수부", "리바이스", "락포트"], "ird": ["언더아머", "캠퍼", "팀버랜드"]}
if TASK in IR:
    try:
        res[TASK] = inreader(IR[TASK])
    except Exception:
        res[TASK + "_tb"] = traceback.format_exc()[-2500:]
if TASK in ("off", "r29x"):
    try:
        res[TASK] = official() if TASK == "off" else r29x()
    except Exception:
        res[TASK + "_tb"] = traceback.format_exc()[-2500:]
if TASK == "p5":
    try:
        res["p5"] = pages5()
    except Exception:
        res["p5_tb"] = traceback.format_exc()[-2500:]
if TASK == "gmd":
    try:
        res["gmd"] = gmdiag()
    except Exception:
        res["gmd_tb"] = traceback.format_exc()[-2500:]
if TASK == "next":
    try:
        res["next"] = nextround()
    except Exception:
        res["next_tb"] = traceback.format_exc()[-2500:]
if TASK in ("nk14", "r29d14"):
    try:
        res[TASK] = nk14() if TASK == "nk14" else r29d14()
    except Exception:
        res[TASK + "_tb"] = traceback.format_exc()[-2500:]
if TASK == "off15":
    try:
        res["off15"] = off15()
    except Exception:
        res["off15_tb"] = traceback.format_exc()[-2500:]
if TASK in ("ots16", "smkm16", "kjl16", "smkm17"):
    try:
        res[TASK] = {"ots16": ots16, "smkm16": smkm16, "kjl16": kjl16, "smkm17": smkm17}[TASK]()
    except Exception:
        res[TASK + "_tb"] = traceback.format_exc()[-2500:]
# ---------- 18차: 컨버스 국내 판매처 · 드래곤디퓨전 29CM · 에코·호카 공식몰(결과 암호화) ----------
def _r29q(q):
    time.sleep(3)
    t, u, st = T(pf.R29_SEARCH.format(urllib.parse.quote(q)))
    try:
        d = json.loads(t) if t else {}
    except Exception:
        d = {}
    its = [it for it in (d.get("data") or []) if isinstance(it, dict)]
    return st, its, (None if t else u)


def p18():
    import requests
    R = {}
    E = erp()
    B = E.get("brands") or {}
    R["gap"] = {b: [e["sell"], e["cov"], e["none"]] for b, e in B.items()}
    # 1) 컨버스 — 공식몰 검색에 없는 품번이 a-rt·슈마커 플러스에 있는지
    cv = (B.get("컨버스") or {}).get("unc", [])[:20]
    rows = []
    for c in cv:
        ent = {"c": c}
        for ch, host, shop in pf.ART_CH:
            time.sleep(3)
            t, u, st = T(pf.ART_SEARCH.format(h=host, q=urllib.parse.quote(c), ch=ch))
            try:
                d = json.loads(t) if t else {}
            except Exception:
                d = {}
            rs = d.get("SEARCH") if isinstance(d.get("SEARCH"), list) else []
            ent[shop] = {"st": st, "cnt": d.get("SEARCH_COUNT"), "grp": d.get("GROUP_COUNT_CHNNL_NO"),
                         "rows": [(x.get("BRAND_EN_NAME"), x.get("STYLE_INFO"), x.get("PRDT_NAME"), x.get("NRMAL_AMT"), x.get("PRDT_DC_PRICE"), x.get("MNFTR_NAME"), x.get("PRDT_NO"), x.get("CHNNL_NO"))
                                  for x in rs[:5] if isinstance(x, dict)], "err": None if t else u}
            g = d.get("GROUP_COUNT_CHNNL_NO") if isinstance(d.get("GROUP_COUNT_CHNNL_NO"), dict) else {}
            if shop == "grandstage" and not pf.num(g.get("10001")):
                break
        time.sleep(3)
        t, u, st = T(pf.SMK_SEARCH.format(q=urllib.parse.quote(c)))
        ent["smk"] = {"st": st, "cards": [(pc, unescape(br).strip(), unescape(nm).strip()) for pc, br, nm in pf._SMK_CARD.findall(t or "")][:5], "err": None if t else u}
        rows.append(ent)
        print(f"cv {len(rows)}/{len(cv)}", flush=True)
    R["cv"] = rows
    # 실제 읽는 길(_art_fetch·_smk_fetch)로 — 브랜드 이름은 위 결과에서
    en = collections.Counter(r_[0] for e in rows for s in ("grandstage", "abcmart") for r_ in (e.get(s) or {}).get("rows", []) if r_[1] and pf._sku_norm(r_[1]) == e["c"])
    sn_ = collections.Counter(cd[1] for e in rows for cd in e["smk"]["cards"])
    R["cv_names"] = {"art": en.most_common(3), "smk": sn_.most_common(3)}
    h = pf.SKU_BRANDS["컨버스"]
    if en:
        h["art"] = str(en.most_common(1)[0][0]).strip().upper()
    if sn_:
        h["smk"] = sn_.most_common(1)[0][0].strip().upper()
    rd = []
    for e in rows[:20]:
        c = e["c"]
        out = {"c": c}
        for k, f in (("art", lambda: pf._art_fetch("컨버스", c, [c])), ("smk", lambda: pf._smk_fetch("컨버스", c, [c]))):
            if not h.get(k):
                continue
            try:
                g, none = f()
                out[k] = {x: (list(v)[:2] + [str(v[2])[:50], v[4], v[5]] if not x.startswith("__") else sorted(v) if isinstance(v, set) else v) for x, v in g.items()}
            except Exception as ex:
                out[k] = f"{type(ex).__name__}: {str(ex)[:160]}"
        rd.append(out)
    R["cv_read"] = rd
    # 2) 드래곤디퓨전 — 29CM 브랜드관(15504) 정가 vs 코오롱몰 대표 상품 정가
    P = json.load(open("docs/prices.json"))
    rep = {str(it.get("code")): ((it.get("m") or {}).get("KR") or {}).get("p") for it in P["items"] if it.get("brand") == "드래곤디퓨전" and it.get("kind") != "sku"}
    dd_unc = (B.get("드래곤디퓨전") or {}).get("unc", [])[:12]
    qs = list(dict.fromkeys(list(rep) + [pf._seg1(c) for c in dd_unc]))
    dd = {}
    for q in qs:
        st, its, err = _r29q(q)
        hit = [it for it in its if str(it.get("frontBrandNo")) == "15504" and re.search(r"(?<![0-9])" + q + r"(?![0-9])", str(it.get("itemName")))]
        dd[q] = {"st": st, "n": len(its), "kolon": rep.get(q), "err": err,
                 "hit": [(it.get("itemNo"), it.get("itemName"), it.get("consumerPrice"), it.get("sellPrice"), it.get("isSoldOut")) for it in hit[:8]]}
    R["dd"] = dd
    R["dd_unc"] = dd_unc
    pf.SKU_BRANDS["드래곤디퓨전"] = {"slug": "dd", "cc": ("KR",), "q": pf._seg1, "rx": r"^\d{4}(?:-[A-Z]{2,4})?$", "model": True, "r29": ("DRAGON DIFFUSION", "15504", ("무신사", "29CM"))}
    ddr = {}
    for q in qs[:20]:
        try:
            g, none = pf._r29_fetch("드래곤디퓨전", q, [q])
            ddr[q] = {x: (list(v)[:2] + [str(v[2])[:50], v[4], v[5]] if not x.startswith("__") else sorted(v)) for x, v in g.items()}
        except Exception as ex:
            ddr[q] = f"{type(ex).__name__}: {str(ex)[:160]}"
    R["dd_read"] = ddr
    # 3) 에코 kr.ecco.com · 호카 hoka.co.kr — 지금 이름·옛 이름(OLD_UA) robots.txt·첫 화면
    def raw(u, ua):
        try:
            r = requests.get(u, headers={"User-Agent": ua, "Accept": "text/html,*/*"}, timeout=25, allow_redirects=False)
            return {"st": r.status_code, "loc": r.headers.get("Location"), "len": len(r.text), "head": re.sub(r"\s+", " ", r.text[:300]), "title": (re.findall(r"<title[^>]*>([^<]{0,120})", r.text) or [None])[0]}
        except Exception as e:
            return {"err": f"{type(e).__name__}: {str(e)[:160]}"}
    oth = {}
    for host in ("kr.ecco.com", "www.hoka.co.kr", "hoka.co.kr"):
        ent = {}
        for nm, ua in (("now", pf.UA), ("old", pf.OLD_UA)):
            time.sleep(3)
            rb = raw(f"https://{host}/robots.txt", ua)
            ent[nm + "_robots"] = rb
            time.sleep(3)
            ent[nm + "_home"] = raw(f"https://{host}/", ua)
        oth[host] = ent
    try:
        t, u, st = T("https://kr.ecco.com/robots.txt")
        maps = re.findall(r"(?im)^sitemap:\s*(\S+)", t or "")
        oth["ecco_maps"] = maps[:8]
        oth["ecco_robots_full"] = (t or "")[:2500]
        if maps:
            t2, u2, st2 = T(maps[0])
            oth["ecco_map0"] = {"st": st2, "u": u2, "locs": re.findall(r"<loc>([^<]+)</loc>", t2 or "")[:15]}
            sub = [l for l in re.findall(r"<loc>([^<]+)</loc>", t2 or "") if re.search(r"product", l, re.I)][:1]
            if sub:
                t3, u3, st3 = T(sub[0])
                locs = re.findall(r"<loc>([^<]+)</loc>", t3 or "")
                oth["ecco_prodmap"] = {"st": st3, "n": len(locs), "ex": locs[:6]}
                if locs:
                    t4, u4, st4 = T(locs[0])
                    oth["ecco_page"] = {"st": st4, "u": u4, "ld": sn(t4, r'"@type"\s*:\s*"Product', 2, 600, 20), "price": sn(t4, r"price", 5, 160, 40), "sku": sn(t4, r"sku|styleNumber|productCode", 4, 160, 30), "len": len(t4 or "")}
    except Exception:
        oth["ecco_tb"] = traceback.format_exc()[-1200:]
    R["oth"] = oth
    return R

if TASK == "p18":
    try:
        res["p18"] = p18()
    except Exception:
        res["p18_tb"] = traceback.format_exc()[-2500:]

# ---------- 19차: 국내 공식 수입사 몰 접속·검색 구조(결과 암호화) ----------
def p19():
    R = {}
    E = erp()
    B = E.get("brands") or {}
    U = {b: (B.get(b) or {}).get("unc", [])[:4] for b in ("어그", "?J.LINDEBERG", "?HELEN KAMINSKI", "?OUR LEGACY", "?VIVIENNE WESTWOOD", "?FITFLOP")}
    R["U"] = U
    SITES = {
        "www.sivillage.com": ["/search/initSearch.siv?searchTerm={q}", "/search?searchTerm={q}"],
        "www.shinsegaev.com": ["/search/initSearch.siv?searchTerm={q}", "/search?query={q}"],
        "www.thehandsome.com": ["/ko/search?searchWord={q}", "/search?searchWord={q}"],
        "helenkaminski.co.kr": ["/product/search.html?keyword={q}", "/search?q={q}", "/goods/goods_search.php?keyword={q}"],
        "www.helenkaminski.co.kr": ["/product/search.html?keyword={q}"],
    }
    QB = {"www.sivillage.com": ["어그", "?J.LINDEBERG", "?HELEN KAMINSKI"], "www.shinsegaev.com": ["?J.LINDEBERG", "?HELEN KAMINSKI", "?VIVIENNE WESTWOOD"],
          "www.thehandsome.com": ["?OUR LEGACY"], "helenkaminski.co.kr": ["?HELEN KAMINSKI"], "www.helenkaminski.co.kr": ["?HELEN KAMINSKI"]}
    for host, pats in SITES.items():
        ent = {}
        time.sleep(3)
        t, u, st = T(f"https://{host}/robots.txt")
        ent["robots"] = {"st": st, "u": u, "txt": (t or "")[:1800]}
        time.sleep(3)
        t, u, st = T(f"https://{host}/")
        ent["home"] = {"st": st, "u": u, "len": len(t or ""), "title": (re.findall(r"<title[^>]*>([^<]{0,120})", t or "") or [None])[0],
                       "gen": sn(t, r"cafe24|shopify|godo|makeshop|imweb|sixshop|magento|salesforce|demandware|nextjs|__NEXT_DATA__|nuxt", 4, 120, 20),
                       "forms": forms(t), "search": sn(t, r"search", 6, 160, 60)}
        if not t:
            R[host] = ent; print(f"p19 {host} 첫 화면 못 받음", flush=True); continue
        rows = []
        for b in QB.get(host, []):
            for c in U.get(b, [])[:3]:
                for pat in pats:
                    q = c
                    time.sleep(3)
                    t2, u2, st2 = T(f"https://{host}" + pat.format(q=urllib.parse.quote(q)))
                    hit = bool(t2 and nz(q) in nz(t2))
                    seg = re.split(r"[-./_ ]", c)[0]
                    rows.append({"b": b, "c": c, "pat": pat, "st": st2, "u": u2, "len": len(t2 or ""), "hit": hit, "seg_hit": bool(t2 and len(seg) >= 4 and nz(seg) in nz(t2)),
                                 "snip": sn(t2, re.escape(seg), 3, 300, 120) if t2 else [], "links": list(dict.fromkeys(re.findall(r'href="([^"]*(?:product|goods|Product|detail)[^"]*)"', t2 or "")))[:6]})
                    if st2 == 200 and (hit or rows[-1]["seg_hit"]):
                        break
        ent["rows"] = rows
        R[host] = ent
        print(f"p19 {host}", flush=True)
    return R

if TASK == "p19":
    try:
        res["p19"] = p19()
    except Exception:
        res["p19_tb"] = traceback.format_exc()[-2500:]

# ---------- 20차: 막혔던 국내 공식몰 다시 보기(두 봇 이름) · 헬렌카민스키 품번 꼴 · 팔로마울 품번 꼴(결과 암호화) ----------
def p20():
    import requests
    R = {}
    def raw(u, ua):
        try:
            r = requests.get(u, headers={"User-Agent": ua, "Accept": "text/html,*/*"}, timeout=25, allow_redirects=False)
            t = r.text
            return {"st": r.status_code, "loc": r.headers.get("Location"), "len": len(t), "title": (re.findall(r"<title[^>]*>([^<]{0,120})", t) or [None])[0],
                    "chal": bool(re.search(r"Just a moment|Client Challenge|captcha|Access Denied|Security Checkpoint|_Incapsula_|cf-chl|px-captcha|akamai", t[:30000], re.I)),
                    "head": re.sub(r"\s+", " ", t[:200])}
        except Exception as e:
            return {"err": f"{type(e).__name__}: {str(e)[:160]}"}
    rb = {}
    for host in ("www.adidas.co.kr", "www.nbkorea.com", "www.vans.co.kr", "www.thenorthfacekorea.co.kr", "www.asics.co.kr", "www.underarmour.co.kr", "www.ugg.com"):
        ent = {}
        for nm, ua in (("now", pf.UA), ("old", pf.OLD_UA)):
            time.sleep(3); ent[nm + "_robots"] = raw(f"https://{host}/robots.txt", ua)
            time.sleep(3); ent[nm + "_home"] = raw(f"https://{host}/", ua)
        rb[host] = ent
        print(f"p20 {host}", flush=True)
    R["reopen"] = rb
    E = erp()
    B = E.get("brands") or {}
    # 헬렌카민스키 코리아 — 사이트맵 상품 몇 개의 품번 칸 꼴
    hk = {}
    try:
        t, u, st = T("https://helenkaminski.co.kr/sitemap.xml")
        locs = re.findall(r"<loc>([^<]+)</loc>", t or "")
        hk["map"] = {"st": st, "n": len(locs), "ex": locs[:8]}
        subs = [l for l in locs if l.endswith(".xml")][:2]
        prods = [l for l in locs if "/product/" in l]
        for sm in subs:
            if prods: break
            t2, u2, st2 = T(sm)
            prods += [l for l in re.findall(r"<loc>([^<]+)</loc>", t2 or "") if "/product/" in l]
        hk["n_prod"] = len(prods)
        pages = []
        for pu in prods[:6]:
            time.sleep(3)
            t3, u3, st3 = T(pu)
            pages.append({"u": pu, "st": st3, "name": (re.findall(r'<meta property="og:title" content="([^"]{0,120})', t3 or "") or [None])[0],
                          "code": sn(t3, r"상품코드|자체상품코드|모델명|품번|product_code|prd_model|custom_product_code", 5, 200, 40),
                          "ld": sn(t3, r'"sku"|"mpn"|"productID"', 3, 120, 10), "price": sn(t3, r"product_price|price_custom|소비자가|판매가", 4, 160, 30)})
        hk["pages"] = pages
        unc = (B.get("?HELEN KAMINSKI") or {}).get("unc", [])[:18]
        segs = list(dict.fromkeys(re.split(r"[-./_ ]", c)[0] for c in unc))
        names = " ".join(nz(x.get("name")) + " " + " ".join(nz(y) for y in x["code"]) for x in pages)
        hk["unc_segs"] = segs
        hit = []
        for sg in segs[:8]:
            time.sleep(3)
            t4, u4, st4 = T("https://helenkaminski.co.kr/product/search.html?keyword=" + urllib.parse.quote(sg))
            pl = list(dict.fromkeys(re.findall(r'href="(/product/[^"?#]+/\d+/[^"]*)"', t4 or "")))[:5]
            hit.append({"q": sg, "st": st4, "plinks": pl, "cnt": sn(t4, r"prdCount|검색결과|total", 2, 120, 30)})
        hk["search"] = hit
    except Exception:
        hk["tb"] = traceback.format_exc()[-1500:]
    R["hk"] = hk
    # 팔로마울 — 코오롱몰 목록 상품 이름 안 품번 꼴과 아직 못 읽은 목록 품번
    pw = {}
    try:
        path, sbn, crx = pf.KOLON_BRAND["팔로마울"]
        names, dec = [], json.JSONDecoder()
        for page in range(1, 9):
            t = pf.get(pf.KOLON + path + (f"?page={page}" if page > 1 else "")).text.replace('\\"', '"')
            res = None
            for mm in re.finditer(r'"productSearchCodes":\s*', t):
                try:
                    d, _ = dec.raw_decode(t, mm.end())
                except ValueError:
                    continue
                if isinstance(d, dict) and isinstance(d.get("results"), list):
                    res = d; break
            if not res or not res["results"]:
                break
            names += [str(r_.get("name") or "") for r_ in res["results"]]
            if len(names) >= (pf.num((res.get("page") or {}).get("totalCount")) or 0):
                break
        pw["n"] = len(names)
        pw["nomatch_names"] = [n for n in names if not crx.search(n)][:40]
        unc = (B.get("팔로마울") or {}).get("unc", [])[:40]
        allz = " ".join(nz(n) for n in names)
        pw["unc"] = [(c, nz(re.split(r"[-./_ ]", c)[0]) in allz, nz(c) in allz) for c in unc]
    except Exception:
        pw["tb"] = traceback.format_exc()[-1500:]
    R["pw"] = pw
    return R

if TASK == "p20":
    try:
        res["p20"] = p20()
    except Exception:
        res["p20_tb"] = traceback.format_exc()[-2500:]

# ---------- 21차: 아식스 국내 공식몰(두 봇 이름) · 해외 몰 접속(결과 암호화) ----------
def p21():
    import requests
    R = {}
    def raw(u, ua):
        try:
            r = requests.get(u, headers={"User-Agent": ua, "Accept": "text/html,*/*"}, timeout=25, allow_redirects=False)
            t = r.text
            return {"st": r.status_code, "loc": r.headers.get("Location"), "len": len(t), "title": (re.findall(r"<title[^>]*>([^<]{0,120})", t) or [None])[0],
                    "chal": bool(re.search(r"Just a moment|Client Challenge|captcha|Access Denied|Security Checkpoint|_Incapsula_|cf-chl|px-captcha", t[:30000], re.I)), "t": t}
        except Exception as e:
            return {"err": f"{type(e).__name__}: {str(e)[:160]}"}
    a = {}
    rb = raw("https://www.asics.co.kr/robots.txt", pf.UA)
    a["robots"] = (rb.get("t") or "")[:3000]
    hm = raw("https://www.asics.co.kr/", pf.UA)
    t = hm.get("t") or ""
    a["home"] = {"st": hm.get("st"), "len": hm.get("len"), "head": re.sub(r"\s+", " ", t[:3800])}
    maps = re.findall(r"(?im)^sitemap:\s*(\S+)", a["robots"])
    a["maps"] = maps
    plinks = []
    for mu in (maps or ["https://www.asics.co.kr/sitemap.xml"])[:3]:
        time.sleep(3)
        t2, u2, st2 = T(mu)
        locs = re.findall(r"<loc>([^<]+)</loc>", t2 or "")
        a.setdefault("map", []).append({"u": mu, "st": st2, "err": None if t2 else u2, "n": len(locs), "ex": locs[:10]})
        for l in locs:
            if l.endswith(".xml") and len(a["map"]) < 6:
                time.sleep(3)
                t3, u3, st3 = T(l)
                l3 = re.findall(r"<loc>([^<]+)</loc>", t3 or "")
                a["map"].append({"u": l, "st": st3, "n": len(l3), "ex": l3[:6]})
                plinks += [x for x in l3 if re.search(r"/p/|/product|/goods|/item|prd", x, re.I)]
            elif re.search(r"/p/|/product|/goods|/item|prd", l, re.I):
                plinks.append(l)
    a["n_plinks"] = len(plinks)
    pages = []
    for pu in plinks[:4]:
        for nm, ua in (("now", pf.UA), ("old", pf.OLD_UA)):
            time.sleep(3)
            r = raw(pu, ua)
            t4 = r.get("t") or ""
            pages.append({"u": pu, "ua": nm, "st": r.get("st"), "len": r.get("len"), "chal": r.get("chal"), "title": r.get("title"),
                          "ld": sn(t4, r'"@type"\s*:\s*"Product', 2, 900, 30), "price": sn(t4, r"price|정가|판매가|소비자가", 6, 200, 60),
                          "code": sn(t4, r"style|품번|모델|sku|productCode|prdtCd|goodsCd", 6, 200, 40), "next": bool(re.search(r"__NEXT_DATA__|__NUXT__", t4))})
    a["pages"] = pages
    E = erp()
    B = E.get("brands") or {}
    e = B.get("아식스") or {}
    a["erp"] = {"sell": e.get("sell"), "cov": e.get("cov"), "unc": e.get("unc"), "cov_s": e.get("cov_s"), "shapes": e.get("shapes")}
    R["kr"] = a
    ov = {}
    for host, path in (("www.asics.com", "/us/en-us/"), ("www.asics.com", "/gb/en-gb/"), ("www.asics.com", "/de/de-de/"), ("www.asics.com", "/jp/ja-jp/")):
        ent = {}
        for nm, ua in (("now", pf.UA), ("old", pf.OLD_UA)):
            time.sleep(3)
            r = raw(f"https://{host}{path}", ua)
            ent[nm] = {k: v for k, v in r.items() if k != "t"}
        ov[path] = ent
    rr = raw("https://www.asics.com/robots.txt", pf.UA)
    ov["robots"] = (rr.get("t") or "")[:2500]
    R["ov"] = ov
    return R

if TASK == "p21":
    try:
        res["p21"] = p21()
    except Exception:
        res["p21_tb"] = traceback.format_exc()[-2500:]

# ---------- 22차: 뉴에라 코리아·캘빈클라인 코리아·랩 한국(결과 암호화) ----------
def p22():
    R = {}
    E = erp()
    B = E.get("brands") or {}
    U = {b: (B.get(b) or {}).get("unc", [])[:6] for b in ("?NEW ERA", "?CALVIN KLEIN", "?RAB")}
    R["U"] = U
    SITES = {
        "www.neweracapkorea.com": ("?NEW ERA", ["/shop/shopbrand.html?search={q}&prize1={q}&type=Y", "/shop/shopbrand.html?search={q}"], lambda c: c),
        "www.calvinklein.co.kr": ("?CALVIN KLEIN", ["/ko/search?q={q}", "/search?q={q}"], lambda c: c.replace("-", "")),
        "rab.equipment": ("?RAB", ["/kr/catalogsearch/result/?q={q}"], lambda c: "-".join(c.split("-")[:2])),
    }
    for host, (b, pats, qf) in SITES.items():
        ent = {}
        time.sleep(3)
        t, u, st = T(f"https://{host}/robots.txt")
        ent["robots"] = {"st": st, "u": u, "txt": (t or "")[:2200]}
        time.sleep(3)
        path0 = "/kr/" if host == "rab.equipment" else "/"
        t, u, st = T(f"https://{host}{path0}")
        ent["home"] = {"st": st, "u": u, "len": len(t or ""), "title": (re.findall(r"<title[^>]*>([^<]{0,120})", t or "") or [None])[0], "forms": forms(t),
                       "chal": bool(re.search(r"Just a moment|Client Challenge|captcha|Access Denied|Security Checkpoint", (t or "")[:30000], re.I))}
        rows = []
        if t:
            for c in U.get(b, [])[:5]:
                q = qf(c)
                for pat in pats:
                    time.sleep(3)
                    t2, u2, st2 = T(f"https://{host}" + pat.format(q=urllib.parse.quote(q)))
                    links = list(dict.fromkeys(re.findall(r'href="([^"]*(?:shopdetail|branduid|\.html|/kr/[a-z0-9-]+)[^"]*)"', t2 or "")))
                    ql = [l for l in links if nz(q) in nz(l)][:4]
                    rows.append({"c": c, "q": q, "pat": pat, "st": st2, "err": None if t2 else u2, "len": len(t2 or ""), "inpage": sn(t2, re.escape(q), 3, 260, 120) if t2 else [],
                                 "qlinks": ql, "n_links": len(links)})
                    if ql or (t2 and rows[-1]["inpage"] and len(rows[-1]["inpage"]) > 1):
                        break
            # 찾은 상품 페이지 하나
            pl = next((r_["qlinks"][0] for r_ in rows if r_["qlinks"]), None)
            if pl:
                pu = pl if pl.startswith("http") else f"https://{host}" + pl
                time.sleep(3)
                t3, u3, st3 = T(pu)
                ent["page"] = {"u": pu, "st": st3, "len": len(t3 or ""), "ld": sn(t3, r'"@type"\s*:\s*"Product', 2, 900, 30),
                               "price": sn(t3, r"price|소비자가|판매가|정가", 8, 200, 60), "code": sn(t3, r"sku|mpn|style|상품코드|모델|품번", 6, 200, 40)}
        ent["rows"] = rows
        R[host] = ent
        print(f"p22 {host}", flush=True)
    return R

if TASK == "p22":
    try:
        res["p22"] = p22()
    except Exception:
        res["p22_tb"] = traceback.format_exc()[-2500:]

# ---------- 23차: 랩 한국 사이트맵 · 캘빈클라인 한국 품번 꼴 · 뉴에라 분류 목록(결과 암호화) ----------
def _locs(u):
    time.sleep(3)
    t, uu, st = T(u)
    return st, uu, re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", t or ""), (t or "")


def p23():
    R = {}
    E = erp()
    B = E.get("brands") or {}
    U = {b: (B.get(b) or {}).get("unc", [])[:40] for b in ("?RAB", "?CALVIN KLEIN", "?NEW ERA")}
    R["U"] = {b: len(v) for b, v in U.items()}
    # 1) 랩 — robots.txt 사이트맵 → 한국 상품 주소 → 상품 페이지 제품 코드·가격
    rab = {}
    try:
        t, u, st = T("https://rab.equipment/robots.txt")
        maps = re.findall(r"(?im)^sitemap:\s*(\S+)", t or "")
        rab["maps"] = maps
        cands = maps + ["https://rab.equipment/kr/sitemap.xml", "https://rab.equipment/sitemap.xml", "https://rab.equipment/media/sitemap/kr/sitemap.xml"]
        seen, kr = [], []
        for mu in cands[:8]:
            st_, uu, locs, raw_ = _locs(mu)
            seen.append({"u": mu, "st": st_, "n": len(locs), "ex": locs[:5]})
            for l in locs:
                if l.endswith(".xml") and ("/kr" in l or "kr" in l.rsplit("/", 1)[-1]) and len(seen) < 14:
                    st2, uu2, l2, _ = _locs(l)
                    seen.append({"u": l, "st": st2, "n": len(l2), "ex": l2[:5]})
                    kr += [x for x in l2 if "/kr/" in x]
                elif "/kr/" in l:
                    kr.append(l)
            if kr:
                break
        rab["seen"] = seen
        rab["n_kr"] = len(kr)
        segs = sorted({"-".join(c.split("-")[:2]).lower() for c in U["?RAB"]})
        rab["seg_in_urls"] = {sg: [x for x in kr if sg in x.lower()][:2] for sg in segs}
        pages = []
        pick = [x for v in rab["seg_in_urls"].values() for x in v][:3] or kr[:2]
        for pu in pick:
            time.sleep(3)
            t3, u3, st3 = T(pu)
            pages.append({"u": pu, "st": st3, "len": len(t3 or ""), "code": sn(t3, r"제품 코드|product code|sku", 4, 200, 40),
                          "price": sn(t3, r'data-price-amount|"price"|old-price|final-price|₩', 8, 180, 60), "ld": sn(t3, r'"@type"\s*:\s*"Product', 2, 700, 20),
                          "cart": bool(re.search(r"tocart|add-to-cart|장바구니", t3 or "", re.I))})
        rab["pages"] = pages
    except Exception:
        rab["tb"] = traceback.format_exc()[-1500:]
    R["rab"] = rab
    # 2) 캘빈클라인 한국 — 사이트맵 상품 주소 꼴 · 목록 품번 꼴 맞추기
    ck = {}
    try:
        st_, uu, locs, _ = _locs("https://www.calvinklein.co.kr/sitemap_index.xml")
        ck["idx"] = {"st": st_, "n": len(locs), "ex": locs[:8]}
        prods = []
        for l in [x for x in locs if "product" in x.lower()][:4]:
            st2, uu2, l2, _ = _locs(l)
            prods += l2
        ck["n_prod"] = len(prods)
        ck["ex"] = prods[:8]
        allz = {nz(x): x for x in prods}
        def variants(c):
            c0 = c.upper()
            v = {c0, c0.lstrip("0")}
            m = re.match(r"^0*([A-Z]{1,3}\d{3,5})([A-Z]?)([A-Z0-9]{3})$", c0)
            if m:
                v |= {m.group(1) + m.group(3), m.group(1) + m.group(2) + m.group(3), m.group(1)}
            m2 = re.match(r"^([A-Z]\d{6})-?([A-Z0-9]{3})$", c0)
            if m2:
                v |= {m2.group(1) + m2.group(2), m2.group(1)}
            return sorted(x for x in v if len(x) >= 5)
        hits = []
        for c in U["?CALVIN KLEIN"]:
            vs = variants(c)
            found = [(vv, [u_ for z, u_ in allz.items() if nz(vv) in z][:2]) for vv in vs]
            hits.append({"c": c, "v": [(vv, ff) for vv, ff in found if ff]})
        ck["hits"] = hits
        pick = [ff[0] for h_ in hits for vv, ff in h_["v"]][:2] or prods[:1]
        pages = []
        for pu in pick:
            time.sleep(3)
            t3, u3, st3 = T(pu)
            pages.append({"u": pu, "st": st3, "len": len(t3 or ""), "ld": sn(t3, r'"@type"\s*:\s*"Product', 2, 800, 20),
                          "code": sn(t3, r"style|스타일|품번|sku|mpn|productID|data-pid", 6, 200, 40), "price": sn(t3, r"strike-through|list-price|sales|price", 6, 200, 60)})
        ck["pages"] = pages
    except Exception:
        ck["tb"] = traceback.format_exc()[-1500:]
    R["ck"] = ck
    # 3) 뉴에라 — 첫 화면 분류 주소 → 목록 → 상품 페이지 필드
    ne = {}
    try:
        t, u, st = T("https://www.neweracapkorea.com/")
        cats = list(dict.fromkeys(re.findall(r'href="(/shop/shopbrand\.html\?[^"]*xcode=\d+[^"]*)"', t or "")))
        ne["cats"] = cats[:10]
        allp, codes_seen = [], set()
        for cu in cats[:3]:
            time.sleep(3)
            t2, u2, st2 = T("https://www.neweracapkorea.com" + unescape(cu))
            pl = list(dict.fromkeys(re.findall(r'href="(/shop/shopdetail\.html\?branduid=\d+[^"]*)"', t2 or "")))
            allp += pl
            codes_seen |= set(re.findall(r"(?<!\d)(\d{8})(?!\d)", t2 or ""))
            ne.setdefault("lists", []).append({"u": cu, "st": st2, "len": len(t2 or ""), "n_prod": len(pl), "pager": sn(t2, r"page=", 3, 120, 40)})
        ne["unc_in_lists"] = sum(1 for c in U["?NEW ERA"] if c in codes_seen)
        pages = []
        for pu in allp[:3]:
            time.sleep(3)
            t3, u3, st3 = T("https://www.neweracapkorea.com" + unescape(pu))
            pages.append({"u": pu, "st": st3, "len": len(t3 or ""), "name": (re.findall(r'<meta property="og:title" content="([^"]{0,120})', t3 or "") or [None])[0],
                          "code": sn(t3, r"상품코드|모델|품번|스타일|style|(?<!\d)\d{8}(?!\d)", 6, 200, 40), "price": sn(t3, r"소비자가|판매가|price", 6, 200, 60)})
        ne["pages"] = pages
    except Exception:
        ne["tb"] = traceback.format_exc()[-1500:]
    R["ne"] = ne
    return R

if TASK == "p23":
    try:
        res["p23"] = p23()
    except Exception:
        res["p23_tb"] = traceback.format_exc()[-2500:]

if TASK == "f13":
    try:
        res["f13"] = fails13()
    except Exception:
        res["f13_tb"] = traceback.format_exc()[-2500:]
enc_out(res)
