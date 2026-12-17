# 임시 시험(병합 안 함 · PR 전에 지움): 39차 — 29CM 판매자·국내 공식몰 구조 진단(결과는 암호화)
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
# 브랜드 이름은 해시로만(ERP 목록 구성 — 공개 로그·코드에 안 남김)
R29H = ("60a36c88c94eff4c", "81c9525a97adf3d1", "41b088a349572a33", "5c47de407575e11b", "40cb218a7a84cb88")
MALL = {"40cb218a7a84cb88": "https://www.hydro-flask.co.kr", "778dc32ae38a41e8": "https://kangolkorea.com",
        "474f8309e9821eed": "https://pyrenex-fashion.kr", "5dc5916efd517ede": "https://www.fjallraven.co.kr"}
KOLONH = "037b92eb9f72b44c"
LIM = int(os.environ.get("P39_LIM", "40"))
GAPH = set()


def gap(host):
    if host not in GAPH:
        pf.HOST_GAP[host] = max(pf.HOST_GAP.get(host, 0), pf.KR_GAP); GAPH.add(host)


def brands():
    E = erp()
    if E.get("err"):
        return None, E["err"]
    B = {}
    for b, e in (E.get("brands") or {}).items():
        B[H(b)] = e
        B[b] = e
    return B, None


def r29_items(q):
    try:
        d = pf._json(pf.get(pf.R29_SEARCH.format(urllib.parse.quote(q))))
    except Exception as e:
        return None, f"{type(e).__name__}: {str(e)[:100]}"
    its = d.get("data") if isinstance(d.get("data"), list) else []
    return its, None


def r29_page(no):
    t, fu, st = T(f"{pf.R29_WWW}/products/{no}")
    if not t:
        return {"err": fu}
    rows = re.findall(r'<td[^>]*data-stn-id="([^"]*)"[^>]*>\s*([^<]{0,160}?)\s*<', t)
    ld = [n for n in pf._ld_nodes(t) if pf._types(n) & {"product", "productgroup"}]
    offs = []
    for n in ld[:1]:
        s_ = [n.get("offers")]
        while s_:
            x = s_.pop()
            if isinstance(x, list): s_.extend(x); continue
            if isinstance(x, dict):
                offs.append((x.get("priceCurrency"), x.get("price"), [(p.get("priceType"), p.get("price")) for p in (x.get("priceSpecification") if isinstance(x.get("priceSpecification"), list) else [x.get("priceSpecification")]) if isinstance(p, dict)]))
                if x.get("offers"): s_.append(x.get("offers"))
    txt = re.sub(r"<[^>]+>", " ", t)
    return {"st": st, "rows": [[a.rsplit("_", 1)[-1][:24], unescape(b)[:90]] for a, b in rows][:30],
            "ld": [str(n.get("name"))[:120] for n in ld[:1]], "offs": offs[:3],
            "direct": sn(txt, r"직수입|병행수입|구매대행|해외\s*배송", 3, 120, 60), "as": sn(txt, r"A/S\s*책임자|품질보증", 2, 140, 10)}


def p39a(B):
    out = {"r29": {}, "keys": None}
    seen_pg = set()
    for h in R29H + ("팀버랜드",):
        e = B.get(h) or {}
        unc = e.get("unc") or []
        o = {"sell": e.get("sell"), "cov": e.get("cov"), "n_unc": len(unc), "shapes": e.get("shapes"), "r": [], "pages": {}}
        npg = 0
        for c in unc[:LIM]:
            qs = [c]
            m = re.split(r"[-./ ]", c)[0]
            if len(m) >= 4 and m != c:
                qs.append(m)
            rr = {"c": c, "q": []}
            for q in qs:
                its, err = r29_items(q)
                if err:
                    rr["q"].append({"q": q, "err": err}); continue
                if out["keys"] is None and its:
                    out["keys"] = sorted(its[0].keys())[:60]
                tk, mk = KEY(c), KEY(m)
                hit = [it for it in its if isinstance(it, dict) and (tk in KEY(it.get("itemName")) or (len(mk) >= 4 and mk in KEY(it.get("itemName"))))]
                rr["q"].append({"q": q, "n": len(its), "hit": [{"no": it.get("itemNo"), "b": it.get("frontBrandNameEng"), "bno": it.get("frontBrandNo"),
                                                                 "cp": it.get("consumerPrice"), "sp": it.get("lastSalePrice"), "nm": str(it.get("itemName"))[:90]} for it in hit[:6]]})
                for it in hit[:2]:
                    no = str(it.get("itemNo") or "")
                    if re.fullmatch(r"\d{1,12}", no) and no not in seen_pg and npg < 6:
                        seen_pg.add(no); npg += 1
                        o["pages"][no] = r29_page(no)
                if hit:
                    break
            o["r"].append(rr)
        out["r29"][h[:6] if len(h) == 16 else h] = o
        print(f"p39a {H(h)[:6]} {len(o['r'])}", flush=True)
    # 어그 슈마커 플러스 색상 이름 · 크록스 8자리
    ug = (B.get("어그") or {}).get("unc") or []
    out["ugg"] = []
    for c in ug[:30]:
        m = re.split(r"-", c)[0]
        try:
            t = pf.get(pf.SMK_SEARCH.format(q=urllib.parse.quote(m))).text
        except Exception as e:
            out["ugg"].append({"c": c, "err": f"{type(e).__name__}: {str(e)[:80]}"}); continue
        cards = pf._SMK_CARD.findall(t)
        pgs = []
        for pc, br, nm in cards[:4]:
            try:
                tt = pf.get(pf.SMK_PAGE.format(n=pc)).text
                code, brd, name, hid = pf._smk_head(tt)
                pgs.append([code, brd, hid.get("TagPrice"), hid.get("SalePrice")])
            except Exception as e:
                pgs.append([pc, f"{type(e).__name__}"])
        out["ugg"].append({"c": c, "cards": len(cards), "pages": pgs})
    cr = (B.get("크록스") or {})
    out["crocs"] = {"n_unc": len(cr.get("unc") or []), "shapes": cr.get("shapes"), "r": []}
    for c in (cr.get("unc") or [])[:10]:
        u = "https://www.crocs.co.kr/p/x/" + KEY(c) + ".html"
        t, fu, st = T(u)
        o = {"c": c, "st": st, "final": str(fu)[:120]}
        if t:
            o["has"] = c in t or KEY(c) in KEY(t[:400000])
            o["retail"] = sn(t, r"retailPrice", 3, 120, 60)
            o["pid"] = sn(t, r'productId\\?"\s*:\s*\\?"' + re.escape(c[:8]), 2, 160, 10)
            o["ld"] = [str(n.get("name"))[:80] for n in pf._ld_nodes(t) if "product" in pf._types(n)][:2]
        out["crocs"]["r"].append(o)
    return out


PLAT = (("cafe24", r"cafe24|ec-base|EC_FRONT"), ("godo", r"godomall|/goods/goods_view\.php"), ("shopify", r"cdn\.shopify|Shopify\.shop"),
        ("makeshop", r"makeshop|/shop/shopdetail\.html"), ("imweb", r"imweb"), ("wisa", r"/shop/detail\.php\?pno="), ("next", r"__NEXT_DATA__|/_next/"),
        ("sfcc", r"demandware|dwvar_"), ("magento", r"Magento|mage/"), ("sixshop", r"sixshop"))
SEARCH = ("/product/search.html?keyword={q}", "/goods/goods_search.php?keyword={q}", "/search?q={q}", "/search?keyword={q}",
          "/shop/shopbrand.html?search={q}", "/shop/search_result.html?search_str={q}", "/shop/search.php?search_str={q}", "/products.json?limit=250")
LINKS = r'href="((?:https?://[^"/]+)?/(?:product/[^"?#]+?/\d+/?|goods/goods_view\.php\?goodsNo=\d+|products/[^"?#]+|shop/shopdetail\.html\?branduid=\d+|shop/detail\.php\?pno=[0-9A-F]+)[^"]*)"'


def page_info(u):
    t, fu, st = T(u)
    if not t:
        return {"u": u[-90:], "err": fu}
    ld = [n for n in pf._ld_nodes(t) if pf._types(n) & {"product", "productgroup"}]
    txt = re.sub(r"<[^>]+>", " ", t)
    return {"u": u[-90:], "st": st, "final": str(fu)[-90:], "ld": [{k: str(n.get(k))[:100] for k in ("name", "sku", "mpn", "productID") if n.get(k)} for n in ld[:2]],
            "offers": [(str(o.get("priceCurrency")), o.get("price")) for n in ld[:1] for o in (n.get("offers") if isinstance(n.get("offers"), list) else [n.get("offers")]) if isinstance(o, dict)][:4],
            "meta": re.findall(r'(?:product:price:amount|og:price:amount|product:sale_price:amount)"\s+content="([^"]+)"', t)[:4],
            "code_fields": sn(txt, r"모델명|품번|상품코드|자체상품코드|스타일|STYLE|Style\s*No|제품번호|모델번호", 6, 70, 10),
            "price_fields": sn(txt, r"소비자가|판매가|정가|정상가", 5, 50, 10), "direct": sn(txt, r"직수입|병행|공식\s*수입|수입원|수입자", 3, 90, 20)}


def mall(base, unc, t_end):
    host = urllib.parse.urlsplit(base).netloc
    gap(host)
    o = {"n_unc": len(unc)}
    t, fu, st = T(base + "/robots.txt")
    o["robots"] = [st, str(fu)[-60:], [l.strip()[:90] for l in (t or "").splitlines() if re.match(r"(?i)\s*(sitemap|disallow|user-agent)", l)][:25]]
    t, fu, st = T(base + "/")
    o["home"] = {"st": st, "final": str(fu)[:100], "len": len(t or ""), "plat": [p for p, rx in PLAT if t and re.search(rx, t, re.I)],
                 "title": sn(t or "", r"<title", 1, 120, 0), "links": list(dict.fromkeys(re.findall(LINKS, t or "")))[:6],
                 "corp": sn(re.sub(r"<[^>]+>", " ", t or ""), r"사업자\s*등록\s*번호|상호|통신판매업", 3, 120, 40)}
    cs = unc[:3]
    o["search"] = []
    good = None
    for pat in SEARCH:
        if time.time() > t_end:
            o["cut"] = True; break
        for c in cs[:2]:
            u = base + pat.format(q=urllib.parse.quote(c))
            t, fu, st = T(u)
            ls = list(dict.fromkeys(re.findall(LINKS, t or "")))
            hit = bool(t) and (c.upper() in t.upper() or KEY(c) in KEY(t))
            o["search"].append({"pat": pat[:40], "c": c, "st": st, "final": str(fu)[-70:], "len": len(t or ""), "hit": hit, "links": len(ls), "l0": ls[:3],
                                "empty": sn(t or "", r"검색결과가 없|일치하는 정보가 없|no results|결과가 없습니다", 1, 60, 10)})
            if t and pat.startswith("/products.json"):
                try:
                    d = json.loads(t)
                    ps = d.get("products") or []
                    skus = [str(v.get("sku")) for p in ps for v in p.get("variants") or [] if isinstance(v, dict)]
                    o["shopify"] = {"n": len(ps), "sku_ex": skus[:6], "m": sum(1 for x in unc if any(KEY(x) and KEY(x) in KEY(s) for s in skus))}
                except Exception as e:
                    o["shopify"] = f"{type(e).__name__}"
                break
            if hit and ls and good is None:
                good = pat
            if st is None or (st and st >= 400):
                break
    o["good"] = good
    if good:
        o["codes"] = []
        for c in unc[:LIM]:
            if time.time() > t_end:
                o["cut"] = True; break
            t, fu, st = T(base + good.format(q=urllib.parse.quote(c)))
            ls = list(dict.fromkeys(re.findall(LINKS, t or "")))
            hit = bool(t) and (c.upper() in t.upper() or KEY(c) in KEY(t))
            r = {"c": c, "st": st, "hit": hit, "links": len(ls)}
            if hit and ls:
                lk = ls[0] if ls[0].startswith("http") else base + ls[0]
                r["page"] = page_info(lk)
            o["codes"].append(r)
    return o


def kolon(unc, t_end):
    gap("www.kolonmall.com")
    o = {"n_unc": len(unc)}
    for path in ("/Brands/REQINS", "/Search?keyword=REQINS"):
        t, fu, st = T(pf.KOLON + path)
        o[path] = {"st": st, "final": str(fu)[-80:], "lists": list(dict.fromkeys(re.findall(r'/Brands/[A-Z_]+/List/\d+', t or "")))[:6]}
        if not t:
            continue
        tt = t.replace('\\"', '"')
        dec = json.JSONDecoder()
        for mm in re.finditer(r'"productSearchCodes":\s*', tt):
            try:
                d, _ = dec.raw_decode(tt, mm.end())
            except ValueError:
                continue
            if isinstance(d, dict) and isinstance(d.get("results"), list):
                res = d["results"]
                o[path]["total"] = (d.get("page") or {}).get("totalCount")
                o[path]["sbn"] = collections.Counter(str((r or {}).get("supplierBrandName")) for r in res).most_common(4)
                o[path]["names"] = [[str(r.get("code")), str(r.get("name"))[:90], str(r.get("color"))[:20], (r.get("price") or {}).get("price"), (r.get("price") or {}).get("wishPrice")] for r in res[:12]]
                nm = " ".join(str(r.get("name")) for r in res).upper()
                o[path]["m_full"] = sum(1 for c in unc if KEY(c) and KEY(c) in KEY(nm))
                o[path]["m_model"] = sum(1 for c in unc if len(KEY(re.split(r'[-. ]', c)[0])) >= 5 and KEY(re.split(r'[-. ]', c)[0]) in KEY(nm))
                break
    for l_ in (o.get("/Brands/REQINS") or {}).get("lists", [])[:2]:
        if time.time() > t_end:
            break
        t, fu, st = T(pf.KOLON + l_)
        tt = (t or "").replace('\\"', '"')
        dec = json.JSONDecoder()
        for mm in re.finditer(r'"productSearchCodes":\s*', tt):
            try:
                d, _ = dec.raw_decode(tt, mm.end())
            except ValueError:
                continue
            if isinstance(d, dict) and isinstance(d.get("results"), list):
                res = d["results"]
                nm = " ".join(str(r.get("name")) for r in res).upper()
                o[l_] = {"st": st, "total": (d.get("page") or {}).get("totalCount"), "n": len(res),
                         "sbn": collections.Counter(str((r or {}).get("supplierBrandName")) for r in res).most_common(4),
                         "names": [[str(r.get("code")), str(r.get("name"))[:90], str(r.get("color"))[:20], (r.get("price") or {}).get("price"), (r.get("price") or {}).get("wishPrice")] for r in res[:15]],
                         "m_full": sum(1 for c in unc if KEY(c) and KEY(c) in KEY(nm)),
                         "m_model": sum(1 for c in unc if len(KEY(re.split(r'[-. ]', c)[0])) >= 5 and KEY(re.split(r'[-. ]', c)[0]) in KEY(nm))}
                break
    for c in unc[:6]:
        if time.time() > t_end:
            break
        t, fu, st = T(pf.KOLON + "/Search?keyword=" + urllib.parse.quote(c))
        tt = (t or "").replace('\\"', '"')
        o.setdefault("q", []).append({"c": c, "st": st, "hit": bool(t) and KEY(c) in KEY(tt), "n": len(re.findall(r'"supplierBrandName"', tt))})
    o["unc_ex"] = unc[:8]
    return o


def p39b(B, which):
    t_end = time.time() + 46 * 60
    out = {}
    for h, base in MALL.items():
        if which == "p39b" and h in ("474f8309e9821eed", "5dc5916efd517ede"):
            continue
        if which == "p39c" and h not in ("474f8309e9821eed", "5dc5916efd517ede"):
            continue
        e = B.get(h) or {}
        try:
            out[h[:6]] = {"shapes": e.get("shapes"), **mall(base, e.get("unc") or [], t_end)}
        except Exception:
            out[h[:6]] = {"tb": traceback.format_exc()[-800:]}
        print(f"{which} {h[:6]} done", flush=True)
    if which == "p39c":
        e = B.get(KOLONH) or {}
        try:
            out["kolon"] = {"shapes": e.get("shapes"), **kolon(e.get("unc") or [], t_end)}
        except Exception:
            out["kolon"] = {"tb": traceback.format_exc()[-800:]}
    return out


res = {}
try:
    B, err = brands()
    if err:
        res["err"] = err
    else:
        for h_ in set(pf.SKU_KR_HOSTS) | set(pf.R29_HOSTS) | {pf.SMK_HOST, "www.crocs.co.kr"}:
            gap(h_)
        res[TASK] = p39a(B) if TASK == "p39a" else p39b(B, TASK) if TASK in ("p39b", "p39c") else {"err": "task?"}
except Exception:
    res[TASK + "_tb"] = traceback.format_exc()[-2500:]
enc_out(res)
