# 임시 시험(병합 안 함 · PR 전에 지움): 135차 — 아직 못 읽는 브랜드의 새 국내 원화 판매처 후보 접속·품번 대조(우리 봇 · robots.txt 준수 · 결과는 암호화)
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



import hashlib, hmac, urllib.request

SNAPS = [("prev", "e9cdcc13e3d2e64431e864a6f790000bf638c008"), ("now", "a784844c13f3f1ae2af615c38cac215cc1a1add6")]
LAST = "now"


def erp_list():
    url, tok = os.environ.get(pf.SKU_ENV_URL, "").strip(), pf._sku_token()
    if not url or not tok:
        return None, None
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/json", "User-Agent": pf.UA})
    opener = urllib.request.build_opener(pf._NoRedirect)
    for w in (0, 15, 30, 60):
        time.sleep(w)
        try:
            with opener.open(req, timeout=40) as r:
                return json.loads(r.read()).get("items"), tok
        except Exception:
            pass
    return None, tok


def snap(sha):
    u = f"https://raw.githubusercontent.com/{os.environ.get('GITHUB_REPOSITORY')}/{sha}/docs/prices.json"
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": pf.UA}), timeout=60) as r:
        return json.loads(r.read())


def seg(c):
    return re.split(r"[-.]", c)[0]


def count(P, raw, key):
    items = P.get("items") or []
    sku_c, sku_m, rep = {}, {}, collections.defaultdict(list)
    krst = {}
    for it in items:
        kr = ((it.get("m") or {}).get("KR") or {})
        b, c = it.get("brand"), pf._sku_norm(it.get("code"))
        if kr.get("p"):
            if it.get("kind") == "sku":
                sku_c[(b, c)] = kr
                if kr.get("lvl") == "model":
                    sku_m[(b, c)] = kr
            else:
                rep[b].append(c)
        elif it.get("kind") == "sku" and it.get("kr_status"):
            krst[(b, c)] = it["kr_status"]
    kn = P.get("kr_none") or {}
    d_ = kn.get("d") or ""
    tags = set(kn.get("tags") or [])
    kc_ok = hmac.new(key, f"{d_}|check".encode(), hashlib.sha256).hexdigest()[:16] == kn.get("kc")
    tot = collections.Counter()
    by = collections.defaultdict(collections.Counter)
    unc = collections.defaultdict(list)
    srcs = collections.Counter()
    for it in raw:
        if not isinstance(it, dict):
            continue
        rb = str(it.get("brand") or "?")
        b = pf._SKU_AL.get(pf._SKU_KEY(rb)) or ("?" + rb)
        raw_c = str(it.get("code") or "").upper()
        c = pf._sku_norm(raw_c)
        if not c:
            continue
        st = "sell" if str(it.get("status") or "").lower() != "planned" else "plan"
        e = by[b]
        e[st] += 1
        tot[st] += 1
        # ERP 규칙 그대로(목록 품번 그대로 · 대문자)
        r1 = (b, raw_c) in sku_c
        r2 = (b, seg(raw_c)) in sku_m
        r3 = any(r and raw_c.startswith(r) for r in rep.get(b, ()))
        # 빈칸 없앤 품번(우리 _sku_norm)
        r1n = (b, c) in sku_c
        r2n = (b, seg(c)) in sku_m
        r3n = any(r and c.startswith(r) for r in rep.get(b, ()))
        # 우리 정리(norm · model)
        rn = False
        h = pf.SKU_BRANDS.get(b)
        if h and not (r1n or r2n or r3n):
            cn = h["norm"](c) if h.get("norm") else c
            if h.get("model"):
                cn = h["q"](cn)
            rn = (b, cn) in sku_c or (b, seg(cn)) in sku_m
        erp = r1 or r2 or r3
        ours = erp or r1n or r2n or r3n or rn
        none = (kc_ok and hmac.new(key, f"{d_}|{c}".encode(), hashlib.sha256).hexdigest()[:16] in tags) or krst.get((b, c)) == "none"
        k = st + ":"
        if erp:
            tot[k + "erp"] += 1; e[k + "erp"] += 1
            tot[k + ("r1" if r1 else "r2" if r2 else "r3")] += 1
            kr = sku_c.get((b, raw_c)) or sku_m.get((b, seg(raw_c))) or {}
            if st == "sell":
                srcs[(kr.get("shop") or kr.get("src") or ("rep" if r3 and not (r1 or r2) else "official"))] += 1
        elif ours:
            tot[k + "ours_only"] += 1; e[k + "ours_only"] += 1
            if len(unc[b + "|oo"]) < 8:
                unc[b + "|oo"].append(raw_c)
        elif none:
            tot[k + "none"] += 1; e[k + "none"] += 1
        else:
            e[k + "gap"] += 1; tot[k + "gap"] += 1
            if st == "sell" and len(unc[b]) < 40:
                unc[b].append(raw_c)
    return {"kc_ok": kc_ok, "tot": dict(tot), "srcs": dict(srcs), "by": {b: dict(v) for b, v in by.items()}, "unc": dict(unc)}



import io, contextlib, datetime
SKIP = {"메종키츠네", "가니", "이자벨마랑", "MLB", "캠퍼", "멜리사", "젠틀몬스터", "온러닝"}


def seg_m(c):
    return re.split(r"[-.]", c)[0]


import html as _h

BH = lambda s: hashlib.sha256(re.sub(r"[^0-9A-Z]", "", s.upper()).encode()).hexdigest()[:12]
# 브랜드 이름은 해시로만(목록 구성이 공개 코드에 드러나지 않게)
TGT = {}


def shape(c):
    return re.sub(r"[0-9]", "9", re.sub(r"[A-Z]", "A", c))


def T(u, n=600):
    try:
        r = pf.get(u)
        return {"st": getattr(r, "status_code", None), "url": getattr(r, "url", u)[:160], "len": len(r.text or ""), "t": r.text}
    except Exception as e:
        return {"err": str(e)[:200]}


def title(t):
    m = re.search(r"<title[^>]*>([^<]{0,200})", t or "", re.I)
    return _h.unescape(m.group(1)).strip() if m else None


def has_codes(t, codes):
    up = re.sub(r"[^0-9A-Z]", "", (t or "").upper())
    return [c for c in codes if re.sub(r"[^0-9A-Z]", "", c) and re.sub(r"[^0-9A-Z]", "", c) in up]


def ddm(codes):
    o = {}
    base = "https://droledemonsieur.com"
    try:
        ps = pf._shop_all(base, pages=8, lim=250)
        o["n_products"] = len(ps); o["partial"] = bool(getattr(ps, "partial", False))
        skus = [str(v.get("sku") or "").upper() for p in ps for v in p.get("variants") or [] if isinstance(v, dict)]
        o["sku_shapes"] = collections.Counter(shape(s) for s in skus if s).most_common(8)
        o["sku_sample"] = [s for s in skus if s][:15]
        o["handle_sample"] = [p.get("handle") for p in ps[:10]]
        blob = " ".join(skus + [str(p.get("handle") or "").upper() for p in ps])
        o["found"] = has_codes(blob, codes)
        if ps:
            h0 = ps[0]["handle"]
            for pre in ("", "/en-kr", "/ko-kr", "/kr", "/en-KR"):
                x = T(f"{base}{pre}/products/{h0}.json")
                if "t" in x:
                    try:
                        d = json.loads(x["t"]).get("product") or {}
                        v = (d.get("variants") or [{}])[0]
                        o[f"cur{pre or '/'}"] = [x["st"], x["url"], v.get("price"), v.get("price_currency")]
                    except Exception:
                        o[f"cur{pre or '/'}"] = [x.get("st"), x.get("url"), "not json"]
                else:
                    o[f"cur{pre or '/'}"] = x
    except Exception:
        o["err"] = traceback.format_exc()[-500:]
    return o


def popmart(codes):
    o = {}
    x = T("https://www.popmart.com/kr")
    o["home"] = {k: v for k, v in x.items() if k != "t"}
    t = x.get("t") or ""
    o["title"] = title(t)
    ls = list(dict.fromkeys(re.findall(r'href="(/kr/products/[^"#?]+)"', t)))
    o["n_links"] = len(ls); o["links"] = ls[:5]
    o["next_data"] = "__NEXT_DATA__" in t
    for l in ls[:2]:
        y = T("https://www.popmart.com" + l)
        tt = y.get("t") or ""
        nodes = [n for n in pf._ld_nodes(tt) if "product" in pf._types(n)]
        o.setdefault("pages", []).append({"st": y.get("st"), "err": y.get("err"), "len": y.get("len"), "title": title(tt),
                                          "ld": [{k: n.get(k) for k in ("sku", "gtin13", "gtin", "mpn", "productID", "name")} for n in nodes][:2],
                                          "krw": bool(re.search(r"₩|KRW", tt)), "keys": sorted(set(re.findall(r'"(sku|spuCode|skuCode|barcode|productCode|code)"\s*:', tt)))[:10],
                                          "code_vals": re.findall(r'"(?:skuCode|spuCode|barcode|productCode)"\s*:\s*"([^"]{2,40})"', tt)[:8]})
    o["found_home"] = has_codes(t, codes)
    return o


def godo_search(base, codes, n=8):
    rows = []
    for c in codes[:n]:
        x = T(f"{base}/goods/goods_search.php?keyword={urllib.parse.quote(c)}")
        t = x.get("t") or ""
        ls = list(dict.fromkeys(re.findall(r'goods_view\.php\?goodsNo=(\d+)', t)))
        e = {"c": c, "st": x.get("st"), "err": x.get("err"), "n": len(ls), "in": bool(has_codes(t, [c]))}
        if ls:
            y = T(f"{base}/goods/goods_view.php?goodsNo={ls[0]}")
            tt = y.get("t") or ""
            e["title"] = title(tt)
            e["code_field"] = [re.sub(r"\s+", " ", _h.unescape(re.sub(r"<[^>]+>", " ", m)))[:80] for m in re.findall(r"(상품코드|모델명|품번|자체상품코드)(.{0,200})", tt)[:3] for m in [m[0] + m[1]]]
            e["in_page"] = bool(has_codes(tt, [c]))
            e["fixed"] = re.findall(r"set_goods_fixedPrice[^0-9]{0,40}([\d.]+)", tt)[:2]
            e["price"] = re.findall(r"set_goods_price[^0-9]{0,40}([\d.]+)", tt)[:2]
        rows.append(e)
    return rows


def c24_search(base, codes, n=8):
    rows = []
    for c in codes[:n]:
        x = T(f"{base}/product/search.html?keyword={urllib.parse.quote(c)}")
        t = x.get("t") or ""
        ls = list(dict.fromkeys(re.findall(r'href="(/product/[^"?#]+?/\d+/)', t)))
        e = {"c": c, "st": x.get("st"), "err": x.get("err"), "n": len(ls), "in": bool(has_codes(t, [c]))}
        if ls:
            y = T(base + ls[0])
            tt = y.get("t") or ""
            e["title"] = title(tt); e["in_page"] = bool(has_codes(tt, [c]))
            try:
                e["full"] = str(pf.cafe24_full(tt))[:120]
            except Exception as ex:
                e["full"] = "EXC " + str(ex)[:100]
        rows.append(e)
    return rows


def skechers(codes):
    rows = []
    h = T("https://www.skecherskorea.co.kr/")
    out = {"home": {k: v for k, v in h.items() if k != "t"}, "title": title(h.get("t"))}
    for c in codes[:8]:
        x = T(f"https://www.skecherskorea.co.kr/product/{urllib.parse.quote(c)}")
        t = x.get("t") or ""
        rows.append({"c": c, "st": x.get("st"), "err": x.get("err"), "url": x.get("url"), "title": title(t), "in": bool(has_codes(t, [c])),
                     "prices": re.findall(r"([\d,]{5,9})\s*원", t)[:4]})
    out["rows"] = rows
    hs = re.findall(r'href="(/product/[^"#?]+)"', h.get("t") or "")
    out["home_links"] = list(dict.fromkeys(hs))[:6]
    return out


def simple(u, codes):
    x = T(u)
    t = x.get("t") or ""
    return {"x": {k: v for k, v in x.items() if k != "t"}, "title": title(t), "found": has_codes(t, codes),
            "links": list(dict.fromkeys(re.findall(r'href="([^"#]{1,120})"', t)))[:25]}


def emu(codes):
    o = simple("https://www.saveheels.com/shop/shopbrand.html?xcode=024&mcode=015&type=Y", codes)
    t = T("https://www.saveheels.com/shop/shopbrand.html?xcode=024&mcode=015&type=Y").get("t") or ""
    ls = list(dict.fromkeys(re.findall(r'(/shop/shopdetail\.html\?branduid=\d+[^"]*)', t)))[:2]
    o["pages"] = []
    for l in ls:
        tt = T("https://www.saveheels.com" + _h.unescape(l)).get("t") or ""
        o["pages"].append({"title": title(tt), "code_field": [re.sub(r"\s+", " ", _h.unescape(re.sub(r"<[^>]+>", " ", m)))[:90] for m in re.findall(r"(?:모델명|품번|상품코드|제품코드)[\s\S]{0,160}", tt)[:3]],
                           "found": has_codes(tt, codes)})
    return o


def barbour2(codes):
    base = "https://www.barbour.kr"
    o = {}
    h = T(base + "/")
    t = h.get("t") or ""
    cats = list(dict.fromkeys(re.findall(r'goods_list\.php\?cateCd=(\d+)', t)))
    o["cats"] = cats[:20]
    gl = list(dict.fromkeys(re.findall(r'goods_view\.php\?goodsNo=(\d+)', t)))
    o["home_goods"] = len(gl)
    pages = []
    for c in cats[:2]:
        x = T(f"{base}/goods/goods_list.php?cateCd={c}")
        tt = x.get("t") or ""
        g2 = list(dict.fromkeys(re.findall(r'goods_view\.php\?goodsNo=(\d+)', tt)))
        pages.append({"cate": c, "st": x.get("st"), "err": x.get("err"), "n": len(g2), "pag": re.findall(r'page=(\d+)', tt)[-3:],
                      "glob": sorted(set(re.findall(r"\b[LM][A-Z]{2}\d{4}[A-Z]{2}\d{2}\b", tt)))[:10]})
        gl += g2
    o["lists"] = pages
    gl = list(dict.fromkeys(gl))
    o["prod"] = []
    for g in gl[:4]:
        y = T(f"{base}/goods/goods_view.php?goodsNo={g}")
        tt = y.get("t") or ""
        txt = re.sub(r"\s+", " ", _h.unescape(re.sub(r"<[^>]+>", " ", tt)))
        fld = [txt[m.start():m.start() + 70] for m in re.finditer(r"상품코드|모델명|품번|자체상품코드|스타일", txt)][:5]
        o["prod"].append({"g": g, "st": y.get("st"), "err": y.get("err"), "title": title(tt), "fld": fld,
                          "glob": sorted(set(re.findall(r"\b[LM][A-Z]{2}\d{4}[A-Z]{2}\d{2}\b", tt)))[:8],
                          "glob_loose": sorted(set(re.findall(r"\b[LM][A-Z]{2}\d{4}\b", tt)))[:8],
                          "fixed": re.findall(r"set_goods_fixedPrice[^0-9]{0,40}([\d.]+)", tt)[:2], "price": re.findall(r"set_goods_price[^0-9]{0,40}([\d.]+)", tt)[:2],
                          "ld": [{k: n.get(k) for k in ("sku", "mpn", "productID")} for n in pf._ld_nodes(tt) if "product" in pf._types(n)][:2]})
    sm = T(base + "/robots.txt")
    o["robots"] = (sm.get("t") or "")[:600]
    o["found_in_lists"] = has_codes(" ".join(str(x) for x in pages), [re.sub(r"-", "", c) for c in codes])
    return o


def main():
    t0 = time.time()
    raw, tok = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    want = {BH(x): k for x, k in (("DROLE DE MONSIEUR", "ddm"), ("POP MART", "popmart"), ("BARBOUR", "barbour"), ("SKECHERS", "skechers"), ("CHAMPION", "champion"),
                                    ("EASTPAK", "eastpak"), ("KAPKA", "kapka"), ("EMU", "emu"), ("ROMND", "romand"), ("ROM&ND", "romand"), ("FITFLOP", "fitflop"), ("BENSIMON", "bensimon"))}
    codes = collections.defaultdict(list)
    rawname = {}
    for it in raw:
        if not isinstance(it, dict) or str(it.get("status") or "").lower() == "planned":
            continue
        k = want.get(BH(str(it.get("brand") or "")))
        if k:
            c = pf._sku_norm(str(it.get("code") or "").upper())
            if c and c not in codes[k]:
                codes[k].append(c)
            rawname[k] = str(it.get("brand"))
    o = {"n": {k: len(v) for k, v in codes.items()}, "shapes": {k: collections.Counter(shape(c) for c in v).most_common(6) for k, v in codes.items()},
         "codes": dict(codes), "raw": rawname, "res": {}}
    jobs = [("barbour2", lambda: barbour2(codes["barbour"]))]
    for k, f in jobs:
        try:
            o["res"][k] = f()
        except Exception:
            o["res"][k] = {"err": traceback.format_exc()[-600:]}
    o["secs"] = int(time.time() - t0)
    enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
