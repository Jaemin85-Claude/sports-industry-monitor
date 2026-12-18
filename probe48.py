# 임시 시험(병합 안 함 · PR 전에 지움): 48차 — 메종키츠네 품번 없는 사진 상품 · 리바이스 국내 목록 · 국내 공식몰 몇 곳(결과는 암호화)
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
T_END = time.time() + 15 * 60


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


def kitsune(unc):
    o = {"n_unc": len(unc)}
    idx = pf._mk_index()
    o["n_ents"], o["partial"], o["n_keys"] = len(idx.ents), bool(getattr(idx, "partial", False)), len(idx)
    blanks = [u for u, nm, bl in idx.ents if bl]
    o["n_blank"] = len(blanks)
    styles = sorted({pf._seg1(c) for c in unc})
    o["n_styles"] = len(styles)
    cat = {}
    for s in styles:
        if s in idx:
            cat[s] = "img"
        elif any(s.lower() in nm for _, nm, _ in idx.ents):
            cat[s] = "name"
        else:
            cat[s] = "none"
    o["cat0"] = dict(collections.Counter(cat.values()))
    gap(pf.MK_HOST)
    bp, errs = {}, []
    for u in blanks:
        if time.time() > T_END - 240:
            o["blank_cut"] = True; break
        t, fu, st = T(u)
        if not t:
            errs.append(fu[:80]); continue
        m = re.search(r'"parent_sku":"([^"]+)"', t)
        ps = (m.group(1) if m else "").upper()
        bp[u] = ps
    o["blank_read"], o["blank_err"] = len(bp), errs[:5]
    bst = collections.Counter(pf._seg1(p) for p in bp.values() if p)
    o["blank_styles"] = len(bst)
    o["blank_in_unc"] = sorted(s for s in styles if s in bst)
    o["blank_ex"] = [[u[-60:], p] for u, p in list(bp.items())[:8]]
    o["blank_shape"] = collections.Counter(re.sub(r"[A-Z]", "A", re.sub(r"\d", "9", p)) for p in bp.values()).most_common(6)
    # 사진 이름으로 찾은 스타일인데 빈칸 — 지금 읽는 법의 답
    o["tries"] = []
    for s in [s for s in styles if cat[s] != "none"][:15]:
        if time.time() > T_END - 60:
            break
        cs = [c for c in unc if pf._seg1(c) == s]
        try:
            got, nn = pf._sku_fetch("메종키츠네", "KR", s, cs, idx)
            o["tries"].append({"s": s, "cat": cat[s], "codes": cs[:4], "got": {k: (sorted(v)[:4] if isinstance(v, set) else str(v)[:80]) for k, v in got.items()}, "none": nn})
        except Exception as e:
            o["tries"].append({"s": s, "cat": cat[s], "err": f"{type(e).__name__}: {str(e)[:150]}"})
    o["none_styles"] = [s for s in styles if cat[s] == "none" and s not in bst][:40]
    return o


def levis(unc):
    o = {"n_unc": len(unc), "unc": unc}
    gap("levi.co.kr")
    ps = pf._shop_all("https://levi.co.kr", pages=12, lim=250)
    o["n_prod"], o["partial"] = len(ps), bool(getattr(ps, "partial", False))
    for c in unc:
        k = c.replace("-", "")
        m = []
        for p in ps:
            h, ti = str(p.get("handle") or ""), str(p.get("title") or "")
            skus = [str(v.get("sku") or "") for v in p.get("variants") or [] if isinstance(v, dict)]
            if k in re.sub(r"[^0-9A-Z]", "", (h + " " + ti).upper()) or any(k in KEY(s) for s in skus) or c[:5] in re.sub(r"[^0-9]", "", h + ti):
                m.append({"h": h[-60:], "t": ti[:60], "sku_ex": skus[:3], "p": [v.get("price") for v in (p.get("variants") or [])[:2] if isinstance(v, dict)],
                          "ca": [v.get("compare_at_price") for v in (p.get("variants") or [])[:2] if isinstance(v, dict)]})
        o.setdefault("m", {})[c] = m[:4]
    try:
        idx = pf._shop_kr_index("리바이스")
        o["idx"] = {"partial": bool(idx.partial), "cut": bool(getattr(idx, "cut", False)), "n_nosku": len(idx.nosku), "nosku_ex": idx.nosku[:10], "keys": len(idx)}
    except Exception as e:
        o["idx"] = f"{type(e).__name__}: {str(e)[:150]}"
    return o


MALLS = {"6950b31f20100d92": "aHR0cHM6Ly93d3cuYWx0cmEuY28ua3I=", "bda55e14f93d1a29": "aHR0cHM6Ly93d3cuZ2ZvcmUua3I=",
         "9f36f7aa22b8ac09": "aHR0cHM6Ly93d3cuYmVhcnBhdy5jby5rcg==", "382249df0558fe44": "aHR0cHM6Ly93d3cucHhnLmNvLmty",
         "13f3ea2022dd0540": "aHR0cHM6Ly93d3cubG93YWtvcmVhLmNvbQ==", "cca6d95125744d10": "aHR0cHM6Ly93d3cuZGV1dGVya29yZWEuY28ua3I=",
         "43c8283eeb216aa3": "aHR0cHM6Ly93d3cuc3VwZXJnYS5jby5rcg==", "de24d81b3522361c": "aHR0cHM6Ly9tdWxhd2Vhci5jb20="}
R29B = ("9f36f7aa22b8ac09", "43c8283eeb216aa3", "fb5ef5058ea488c1", "b5087df512dc656b", "6950b31f20100d92", "bda55e14f93d1a29", "382249df0558fe44", "13f3ea2022dd0540", "cca6d95125744d10")


def main():
    U = erp_unc()
    if U is None:
        enc_out({"err": "목록 못 받음"}); return
    out = {"ts": time.strftime("%H:%M:%S")}
    task = TASK
    if task in ("p48a", "all"):
        try:
            out["kitsune"] = kitsune(U.get(H("메종키츠네"), []))
        except Exception:
            out["kitsune"] = {"err": traceback.format_exc()[-800:]}
        try:
            out["levis"] = levis(U.get(H("리바이스"), []))
        except Exception:
            out["levis"] = {"err": traceback.format_exc()[-800:]}
    if task in ("p48b", "all"):
        out["malls"] = {}
        for hb, b64 in MALLS.items():
            if time.time() > T_END:
                break
            try:
                out["malls"][hb] = mall(D(b64), U.get(hb, []))
            except Exception:
                out["malls"][hb] = {"err": traceback.format_exc()[-500:]}
        out["r29"] = {}
        for hb in R29B:
            if time.time() > T_END:
                break
            out["r29"][hb] = r29(U.get(hb, []))
    enc_out(out)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
