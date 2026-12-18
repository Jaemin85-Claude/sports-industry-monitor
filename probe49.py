# 임시 시험(병합 안 함 · PR 전에 지움): 49차 — 메종키츠네 사진 이름과 상품 품번이 다른 상품 표본 · 리바이스 영문 PC9 고친 색인(결과는 암호화)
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



def kit_sample(n=230):
    o = {}
    idx = pf._mk_index()
    gap(pf.MK_HOST)
    coded = [(u, nm) for u, nm, bl in idx.ents if not bl]
    o["n_coded"] = len(coded)
    step = max(1, len(coded) // n)
    smp = coded[::step][:n]
    mism, read, errs = [], 0, 0
    for u, nm in smp:
        if time.time() > T_END - 240:
            o["cut"] = True; break
        t, fu, st = T(u)
        if not t:
            errs += 1; continue
        m = re.search(r'"parent_sku":"([^"]+)"', t)
        ps = (m.group(1) if m else "").upper()
        read += 1
        imst = {x.upper() for x in re.findall(r"([a-z0-9]{6,20})-[a-z0-9]{2,5}(?=[_.-])", nm)}
        if ps and pf._seg1(ps) not in imst:
            mism.append({"u": u[-70:], "ps": ps, "img": sorted(imst)[:4], "slug_has": pf._seg1(ps).lower() in nm})
    o.update({"read": read, "errs": errs, "n_mism": len(mism), "mism": mism[:40]})
    return o, idx


def kit_debug(unc, idx):
    out = []
    styles = sorted({pf._seg1(c) for c in unc})
    for s in styles:
        if s not in idx:
            continue
        cs = [c for c in unc if pf._seg1(c) == s]
        ents = list(idx.get(s) or [])
        ents += [(u, None) for u, nm, _ in idx.ents if s.lower() in nm]
        pages = []
        for u, col in ents[:8]:
            t, fu, st = T(u)
            r_ = {"u": u[-60:], "col": col, "st": st, "final_ok": bool(fu) and fu.endswith(".html")}
            if t:
                try:
                    ps, Tp, cur, nm_ = pf.mk_page(t)
                    r_.update({"ps": ps, "T": Tp, "cur": cur, "nm": nm_, "slug": pf._mk_slug(nm_), "base": pf._mk_base(u)})
                except Exception as e:
                    m = re.search(r'"parent_sku":"([^"]+)"', t)
                    r_.update({"err": str(e)[:80], "ps": m.group(1) if m else None})
            pages.append(r_)
        out.append({"s": s, "codes": cs, "n_ents": len(ents), "pages": pages})
    return out


def levis(unc):
    o = {"n_unc": len(unc), "unc": unc}
    gap("levi.co.kr")
    idx = pf._shop_kr_index("리바이스")
    o["idx"] = {"partial": bool(idx.partial), "cut": bool(getattr(idx, "cut", False)), "n_nosku": len(idx.nosku), "nosku_ex": idx.nosku[:15], "keys": len(idx)}
    ps = pf._shop_all("https://levi.co.kr", pages=12, lim=250)
    nos = set(idx.nosku)
    o["nosku_skus"] = [[str(p.get("handle"))[-50:], [str(v.get("sku")) for v in (p.get("variants") or [])[:3] if isinstance(v, dict)]] for p in ps if str(p.get("handle") or "").lower() in nos][:25]
    o["nosku_shape"] = collections.Counter(re.sub(r"[A-Z]", "A", re.sub(r"\d", "9", pf._sku_norm(v.get("sku")))) for p in ps if str(p.get("handle") or "").lower() in nos for v in (p.get("variants") or []) if isinstance(v, dict)).most_common(8)
    o["res"] = {}
    for s in sorted({pf._seg1(c) for c in unc}):
        cs = [c for c in unc if pf._seg1(c) == s]
        try:
            got, nn = pf._sku_fetch("리바이스", "KR", s, cs, idx)
            o["res"][s] = {"codes": cs, "got": {k: (sorted(v) if isinstance(v, set) else [v[0], str(v[2])[:40], str(v[4])[-50:], v[5]]) for k, v in got.items()}, "none": nn,
                           "in_idx": s in idx, "colors": sorted({x[0] for e in (idx.get(s) or []) for x in e["vs"]})[:30]}
        except Exception as e:
            o["res"][s] = {"codes": cs, "err": f"{type(e).__name__}: {str(e)[:150]}"}
    return o


def main():
    U = erp_unc()
    if U is None:
        enc_out({"err": "목록 못 받음"}); return
    out = {"ts": time.strftime("%H:%M:%S")}
    if TASK in ("p49a", "all"):
        try:
            smp, idx = kit_sample()
            out["kit_sample"] = smp
            out["kit_debug"] = kit_debug(U.get(H("메종키츠네"), []), idx)
        except Exception:
            out["kit"] = {"err": traceback.format_exc()[-800:]}
    if TASK in ("p49b", "all"):
        try:
            out["levis"] = levis(U.get(H("리바이스"), []))
        except Exception:
            out["levis"] = {"err": traceback.format_exc()[-800:]}
    enc_out(out)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
