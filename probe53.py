# 임시 시험(병합 안 함 · PR 전에 지움): 53차 — 새 국내 판매처 길 확인(결과는 암호화)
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


from html import unescape
import hashlib, hmac, urllib.request
H = lambda b: hashlib.sha256(b.encode()).hexdigest()[:16]
KEY = lambda s: re.sub(r"[^0-9A-Z]", "", str(s or "").upper())
D = lambda s: base64.b64decode(s).decode()
T_END = time.time() + 22 * 60


def T(u):
    try:
        r = pf.get(u)
        return r.text, str(r.url), r.status_code
    except Exception as e:
        return None, f"{type(e).__name__}: {str(e)[:200]}", None


def sn(t, rx, n=6, w=260, back=80):
    return [re.sub(r"\s+", " ", t[max(0, m.start() - back): m.start() + w]) for m in list(re.finditer(rx, t or "", re.I))[:n]]


def gap(host):
    pf.HOST_GAP[host] = max(pf.HOST_GAP.get(host, 0), pf.KR_GAP)


def erp_unc():
    """ERP 판매 중 품번 중 prices.json으로 아직 안 맞춰진 것 — 브랜드 해시별(모든 품번)"""
    url, tok = os.environ.get(pf.SKU_ENV_URL, "").strip(), pf._sku_token()
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/json", "User-Agent": pf.UA})
    opener = urllib.request.build_opener(pf._NoRedirect)
    raw = None
    for w in (0, 15, 30, 60):
        time.sleep(w)
        try:
            with opener.open(req, timeout=40) as r:
                raw = json.loads(r.read()).get("items"); break
        except Exception:
            pass
    if not isinstance(raw, list):
        return None
    P = json.load(open("docs/prices.json"))
    sku_c, sku_m, rep = set(), set(), collections.defaultdict(list)
    for it in P.get("items") or []:
        kr = ((it.get("m") or {}).get("KR") or {})
        b, c = it.get("brand"), pf._sku_norm(it.get("code"))
        if kr.get("p"):
            if it.get("kind") == "sku":
                sku_c.add((b, c))
                if kr.get("lvl") == "model":
                    sku_m.add((b, c))
            else:
                rep[b].append(c)
    out = collections.defaultdict(list)
    for it in raw:
        if not isinstance(it, dict) or str(it.get("status") or "").lower() == "planned":
            continue
        rb = str(it.get("brand") or "?").strip()
        b = pf._SKU_AL.get(pf._SKU_KEY(rb)) or rb.upper()
        c = pf._sku_norm(it.get("code"))
        if not c or (b, c) in sku_c or (b, re.split(r"[-.]", c)[0]) in sku_m or any(r and c.startswith(r) for r in rep.get(b, ())):
            continue
        out[H(b)].append(c)
    return out


LINKS = r'href="((?:https?://[^"/]+)?/(?:product/[^"?#]+?/\d+/?|product/detail\.html\?product_no=\d+|shop_view/\?idx=\d+|[^"?#]*\?idx=\d+|goods/goods_view\.php\?goodsNo=\d+|shop/shopdetail\.html\?branduid=\d+|products/[^"?#]+|app/product/[^"]+|product/[^"]+)[^"]*)"'
PLAT = [("cafe24", r"cafe24|ec-base"), ("godo", r"godomall|gd_"), ("makeshop", r"makeshop|shopdetail\.html"), ("shopify", r"cdn\.shopify|Shopify\."), ("imweb", r"imweb"), ("sixshop", r"sixshop"), ("next", r"__NEXT_DATA__")]
SEARCH = ["/product/search.html?keyword={q}", "/goods/goods_search.php?keyword={q}", "/shop/shopbrand.html?search=&prize1={q}", "/search?q={q}", "/search?keyword={q}", "/products.json?limit=250"]


def page_info(u, codes=()):
    t, fu, st = T(u)
    if not t:
        return {"u": u[-90:], "err": fu}
    ld = [n for n in pf._ld_nodes(t) if pf._types(n) & {"product", "productgroup"}]
    txt = re.sub(r"<[^>]+>", " ", t)
    hits = [c for c in codes if KEY(c) and KEY(c) in KEY(t)]
    return {"u": u[-100:], "st": st, "final": str(fu)[-90:], "len": len(t),
            "ld": [{k: str(n.get(k))[:100] for k in ("name", "sku", "mpn", "productID", "gtin13", "model", "description") if n.get(k)} for n in ld[:2]],
            "offers": [(str(o.get("priceCurrency")), o.get("price")) for n in ld[:1] for o in (n.get("offers") if isinstance(n.get("offers"), list) else [n.get("offers")]) if isinstance(o, dict)][:4],
            "meta": re.findall(r'(?:product:price:amount|og:price:amount|product:sale_price:amount)"\s+content="([^"]+)"', t)[:4],
            "code_fields": sn(txt, r"모델명|모델번호|품번|상품코드|자체상품코드|제품코드|스타일|STYLE|Style\s*No|제품번호|Article|SKU|자체코드", 8, 80, 10),
            "price_fields": sn(txt, r"소비자가|판매가|정가|정상가|할인가", 6, 50, 10),
            "codehits": hits[:5], "code_ctx": [sn(t, re.escape(c), 2, 160, 160) for c in hits[:2]],
            "custom": sn(t, r"product_code|custom_product_code|model_name|prd_model|ma_product_code|prdCode|price_custom|set_goods_fixedPrice", 5, 120, 30)}


def sitemap(base, n=6):
    o = {"maps": [], "urls": []}
    seeds, seen = [base + "/sitemap.xml"], set()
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
    o["pat"] = collections.Counter(re.sub(r"\d+", "9", re.sub(r"^https?://[^/]+", "", u))[:40] for u in o["urls"]).most_common(8)
    return o


def mall(base, unc):
    host = urllib.parse.urlsplit(base).netloc
    gap(host)
    o = {"n_unc": len(unc), "unc_ex": unc[:8]}
    t, fu, st = T(base + "/robots.txt")
    o["robots"] = [st, str(fu)[-60:], [l.strip()[:90] for l in (t or "").splitlines() if re.match(r"(?i)\s*(sitemap|disallow|user-agent)", l)][:25]]
    t, fu, st = T(base + "/")
    links = list(dict.fromkeys(re.findall(LINKS, t or "")))
    o["home"] = {"st": st, "final": str(fu)[:100], "len": len(t or ""), "plat": [p for p, rx in PLAT if t and re.search(rx, t, re.I)],
                 "title": sn(t or "", r"<title", 1, 120, 0), "links": links[:8],
                 "corp": sn(re.sub(r"<[^>]+>", " ", t or ""), r"사업자\s*등록\s*번호|상호|통신판매업", 3, 120, 40)}
    o["sm"] = sitemap(base)
    pu = [u for u in o["sm"]["urls"] if re.search(r"(?i)product|idx=|goods|/p/|shop_view|shopdetail", u)]
    o["sm"]["n_prod"] = len(pu)
    o["sm"]["m_code"] = [c for c in unc if any(KEY(c) in KEY(u) for u in pu)][:10]
    cand = (pu[:2] or [l if l.startswith("http") else base + l for l in links][:2])
    o["pages"] = [page_info(u, unc) for u in cand if time.time() < T_END]
    o["search"] = []
    good = None
    for pat in SEARCH:
        if time.time() > T_END:
            o["cut"] = True; break
        for c in unc[:2]:
            u = base + pat.format(q=urllib.parse.quote(c))
            t, fu, st = T(u)
            ls = list(dict.fromkeys(re.findall(LINKS, t or "")))
            hit = bool(t) and KEY(c) in KEY(t)
            r_ = {"pat": pat[:40], "c": c, "st": st, "final": str(fu)[-70:], "len": len(t or ""), "hit": hit, "links": len(ls), "l0": ls[:3],
                  "empty": sn(t or "", r"검색\s*결과가 없|일치하는 정보가 없|no results|결과가 없습니다|검색된 상품이 없", 1, 60, 10)}
            if t and pat.startswith("/products.json"):
                try:
                    ps = json.loads(t).get("products") or []
                    skus = [str(v.get("sku")) for p in ps for v in p.get("variants") or [] if isinstance(v, dict)]
                    o["shopify"] = {"n": len(ps), "sku_ex": skus[:6], "m": [x for x in unc if any(KEY(x) and KEY(x) in KEY(s) for s in skus)][:10]}
                except Exception as e:
                    o["shopify"] = f"{type(e).__name__}"
                o["search"].append(r_); break
            o["search"].append(r_)
            if hit and ls and good is None:
                good = pat
            if st is None or (st and st >= 400):
                break
    o["good"] = good
    if good:
        o["codes"] = []
        for c in unc[:12]:
            if time.time() > T_END:
                o["cut"] = True; break
            t, fu, st = T(base + good.format(q=urllib.parse.quote(c)))
            ls = list(dict.fromkeys(re.findall(LINKS, t or "")))
            hit = bool(t) and KEY(c) in KEY(t)
            r_ = {"c": c, "st": st, "hit": hit, "links": len(ls)}
            if hit and ls:
                r_["page"] = page_info(ls[0] if ls[0].startswith("http") else base + ls[0], [c])
            o["codes"].append(r_)
    return o


def r29(codes):
    out = []
    for c in codes[:12]:
        if time.time() > T_END:
            break
        try:
            d = pf._json(pf.get(pf.R29_SEARCH.format(urllib.parse.quote(c))))
            its = d.get("data") if isinstance(d.get("data"), list) else []
        except Exception as e:
            out.append({"c": c, "err": f"{type(e).__name__}: {str(e)[:80]}"}); continue
        hs = []
        for x in its[:30]:
            if not isinstance(x, dict):
                continue
            nm = str(x.get("itemName") or x.get("name") or "")
            if KEY(c) in KEY(nm) or KEY(c) in KEY(json.dumps(x, ensure_ascii=False)):
                hs.append({"no": x.get("itemNo"), "b": x.get("frontBrandNameEng") or x.get("brandNameEng"), "bno": x.get("frontBrandNo") or x.get("brandNo"), "nm": nm[:100],
                           "cp": x.get("consumerPrice"), "sp": x.get("sellPrice")})
        r_ = {"c": c, "n": len(its), "hits": hs[:3]}
        if hs and hs[0].get("no"):
            t, fu, st = T(f"{pf.R29_WWW}/products/{hs[0]['no']}")
            rows = re.findall(r'<td[^>]*data-stn-id="([^"]*)"[^>]*>\s*([^<]{0,160}?)\s*<', t or "")
            r_["seller"] = [[a.rsplit("_", 1)[-1][:24], unescape(b)[:90]] for a, b in rows if re.search(r"(?i)seller|company|maker|import|manuf|origin|판매|제조|수입", a + b)][:8]
            r_["direct"] = sn(re.sub(r"<[^>]+>", " ", t or ""), r"직수입|병행수입|구매대행|해외\s*배송", 2, 100, 40)
        out.append(r_)
    return out




def first_json(t, key):
    dec = json.JSONDecoder()
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t or "", re.S)
    if m:
        try:
            return json.loads(m.group(1))
        except ValueError:
            return None
    return None


def walk(o, pred, path="", out=None, lim=40):
    out = [] if out is None else out
    if len(out) >= lim:
        return out
    if isinstance(o, dict):
        for k, v in o.items():
            p = f"{path}.{k}"
            if pred(k, v):
                out.append([p[-80:], str(v)[:160]])
            walk(v, pred, p, out, lim)
    elif isinstance(o, list):
        for i, v in enumerate(o[:60]):
            walk(v, pred, f"{path}[{i}]", out, lim)
    return out


def kurly(unc, kw):
    o = {"n_unc": len(unc), "unc_ex": unc[:10]}
    for h in ("www.kurly.com", "api.kurly.com"):
        gap(h)
        t, fu, st = T(f"https://{h}/robots.txt")
        o[f"robots_{h}"] = [st, str(fu)[-60:], [l.strip()[:100] for l in (t or "").splitlines() if re.match(r"(?i)\s*(sitemap|disallow|allow|user-agent)", l)][:40]]
    goods = []
    t, fu, st = T("https://www.kurly.com/search?sword=" + urllib.parse.quote(kw))
    nd = first_json(t, "")
    o["search_page"] = {"st": st, "final": str(fu)[-80:], "len": len(t or ""), "next": bool(nd), "goods": list(dict.fromkeys(re.findall(r"/goods/(\d{4,})", t or "")))[:20]}
    goods += o["search_page"]["goods"]
    api = f"https://api.kurly.com/search/v4/sites/market/normal-search?keyword={urllib.parse.quote(kw)}&page=1&per_page=96&sorted_type=4"
    t, fu, st = T(api)
    o["api"] = {"st": st, "final": str(fu)[-80:], "len": len(t or "")}
    try:
        d = json.loads(t or "")
        lst = walk(d, lambda k, v: k in ("no", "productNo", "name", "productName", "salesPrice", "discountedPrice", "retailPrice", "brandName", "sellerName", "partnerName"), lim=60)
        o["api"]["fields"] = lst[:40]
        o["api"]["keys"] = sorted({k for x in [d] for k in (x.keys() if isinstance(x, dict) else [])})[:20]
        goods += [re.sub(r"\D", "", v) for p, v in lst if p.endswith(".no") or p.endswith(".productNo")]
        o["api"]["codehits"] = [c for c in unc if KEY(c) and KEY(c) in KEY(t)][:20]
    except Exception as e:
        o["api"]["err"] = f"{type(e).__name__}"
    goods = list(dict.fromkeys(g for g in goods if g))
    o["n_goods"] = len(goods)
    o["pages"] = []
    for g in goods[:8]:
        if time.time() > T_END:
            break
        t, fu, st = T(f"https://www.kurly.com/goods/{g}")
        nd = first_json(t, "")
        r_ = {"g": g, "st": st, "final": str(fu)[-60:], "len": len(t or ""), "next": bool(nd)}
        if nd:
            r_["f"] = walk(nd, lambda k, v: isinstance(v, (str, int, float)) and re.search(r"(?i)name|price|model|code|seller|partner|notice|brand|origin|import|manufact|title|description", k) and not re.search(r"(?i)image|url|thumb", k), lim=70)
            r_["notice"] = walk(nd, lambda k, v: isinstance(v, str) and re.search(r"모델|품번|수입|제조|판매자|상품번호|품명", v), lim=25)
        r_["codehits"] = [c for c in unc if KEY(c) and KEY(c) in KEY(t or "")][:10]
        r_["ld"] = [{k: str(n.get(k))[:100] for k in ("name", "sku", "mpn", "brand", "offers") if n.get(k)} for n in pf._ld_nodes(t or "") if pf._types(n) & {"product"}][:1]
        o["pages"].append(r_)
    return o


def tb(unc):
    o = {"n_unc": len(unc), "unc": unc}
    gap("www.thombrowne.com")
    try:
        ps = pf._shop_all("https://www.thombrowne.com/ko-kr", pages=20, lim=250)
        o["n"] = len(ps); o["partial"] = bool(getattr(ps, "partial", False))
        rows = []
        for p in ps:
            hd = str(p.get("handle") or "")
            skus = [str(v.get("sku")) for v in (p.get("variants") or []) if isinstance(v, dict)]
            for c in unc:
                if KEY(c) and (KEY(c) in KEY(hd) or any(KEY(c) in KEY(s) for s in skus) or KEY(c.rsplit("-", 1)[0]) in KEY(hd)):
                    vs = [(v.get("price"), v.get("compare_at_price"), v.get("available")) for v in (p.get("variants") or [])[:3] if isinstance(v, dict)]
                    rows.append({"c": c, "h": hd[-70:], "sku": skus[:2], "v": vs})
        o["hits"] = rows[:30]
        o["handle_ex"] = [str(p.get("handle"))[-50:] for p in ps[:5]]
        o["sku_ex"] = [str(v.get("sku")) for p in ps[:3] for v in (p.get("variants") or [])[:2] if isinstance(v, dict)]
    except Exception as e:
        o["err"] = f"{type(e).__name__}: {str(e)[:150]}"
    return o


def dd(unc):
    o = {"n_unc": len(unc), "unc": unc}
    gap("www.kolonmall.com")
    t, fu, st = T(pf.KOLON + "/Brands/DRAGON_DIFFUSION")
    o["kolon"] = {"st": st, "len": len(t or ""), "final": str(fu)[-60:]}
    if t:
        t2 = t.replace('\\"', '"')
        dec = json.JSONDecoder(); res = None
        for mm in re.finditer(r'"productSearchCodes":\s*', t2):
            try:
                d, _ = dec.raw_decode(t2, mm.end())
            except ValueError:
                continue
            if isinstance(d, dict) and isinstance(d.get("results"), list):
                res = d; break
        if res:
            o["kolon"]["total"] = (res.get("page") or {}).get("totalCount")
            o["kolon"]["items"] = [[r.get("code"), str(r.get("name"))[:80], (r.get("price") or {}).get("wishPrice"), r.get("supplierBrandName")] for r in res["results"][:60] if isinstance(r, dict)]
    gap("www.dragondiffusion.com")
    for base in ("https://www.dragondiffusion.com", "https://dragondiffusion.com"):
        t, fu, st = T(base + "/robots.txt")
        o.setdefault("glob", {})[base] = {"robots": [st, [l.strip()[:90] for l in (t or "").splitlines() if re.match(r"(?i)\s*(sitemap|disallow|user-agent)", l)][:12]]}
        if t and st == 200:
            sm = sitemap(base, 5)
            o["glob"][base]["sm"] = {k: sm[k] for k in ("maps", "n", "pat")}
            o["glob"][base]["hits"] = [[c, [u[-90:] for u in sm["urls"] if KEY(c)[:4] and KEY(c)[:4] in KEY(u)][:3]] for c in unc]
            break
    return o


def main():
    U = erp_unc()
    if U is None:
        enc_out({"err": "목록 못 받음"}); return
    res = {}
    for k, f in (("kurly", lambda: kurly(U.get(H(D("U1BPUlRZIEFORCBSSUNI")), []), D("7Iqk7Y+s7Yuw7JWk66as7LmY"))),
                 ("tb", lambda: tb(U.get(H("톰브라운"), []) or U.get(H("THOM BROWNE"), []))),
                 ("dd", lambda: dd(U.get(H("드래곤디퓨전"), []) or U.get(H("DRAGON DIFFUSION"), []))),
                 ("shaka", lambda: mall("https://www.shakawear.co.kr", U.get(H(D("U0hBS0EgV0VBUg==")), []))),
                 ("kapka", lambda: {"r29": r29(U.get(H(D("S0FQS0E=")), []))})):
        if time.time() > T_END:
            res[k] = "cut"; continue
        try:
            res[k] = f()
        except Exception:
            res[k] = {"err": traceback.format_exc()[-1200:]}
    res["hash_keys"] = sorted(U)[:5]
    enc_out(res)


if __name__ == "__main__":
    main()
