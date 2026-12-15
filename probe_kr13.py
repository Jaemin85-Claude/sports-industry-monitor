# 임시 시험(병합 안 함 · PR 전에 지움): 국내 공식몰 SKU 읽기 진단 — 사이트맵·상품 페이지에서 ERP 품번 맞추기 · 마켓 robots.txt(결과는 암호화)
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


# ---------- 26차: 국내 공식몰 사이트맵·상품 페이지에서 ERP 품번 맞추기 + 마켓 robots.txt(결과는 암호화) ----------
H = lambda b: hashlib.sha256(b.encode()).hexdigest()[:16]
SITES = {"c1": "https://www.shakawear.co.kr", "c3": "https://www.altra.co.kr", "c4": "https://www.lowakorea.com", "g1": "https://www.fjallraven.co.kr",
         "g2": "https://www.gfore.kr", "g3": "https://pyrenex-fashion.kr", "c5": "https://www.deuterkorea.co.kr", "c6": "https://www.superga.co.kr", "c2": "https://www.bearpaw.co.kr"}
MAPH = {"60a36c88c94eff4c": "c1", "0035afe0c743149b": "c2", "5bb6a94c4b171856": "c3", "6e093f538a5bf5c3": "c4", "c862e543c7749998": "c5", "207606b153dce4a8": "c6", "7dd96a6ec440018c": "c7", "5dc5916efd517ede": "g1", "92b37107d8245a95": "g2", "474f8309e9821eed": "g3", "037b92eb9f72b44c": "k1"}


def locs(u):
    t, uu, st = T(u)
    return st, [unescape(x) for x in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", t or "")], (t or "")[:300]


def forms_of(c):
    c = c.upper()
    seg = re.split(r"[-./_ ]", c)[0]
    return {"full": c, "nodash": re.sub(r"[-./_ ]", "", c), "seg": seg}


def smap(base, codes):
    out = {}
    t, u, st = T(base + "/robots.txt")
    maps = re.findall(r"(?im)^sitemap:\s*(\S+)", t or "")
    out["robots"] = {"st": st, "maps": maps[:6], "head": (t or u or "")[:400]}
    cand = maps + [base + "/sitemap.xml"]
    seen, urls = [], []
    for m in list(dict.fromkeys(cand))[:4]:
        time.sleep(2)
        st2, l2, h2 = locs(m)
        seen.append({"u": m, "st": st2, "n": len(l2), "ex": l2[:4], "head": h2[:160]})
        for x in l2:
            if x.endswith(".xml") and len(seen) < 10:
                time.sleep(2)
                st3, l3, h3 = locs(x)
                seen.append({"u": x, "st": st3, "n": len(l3), "ex": l3[:3]})
                urls += l3
            else:
                urls.append(x)
        if urls:
            break
    out["maps"] = seen
    out["n_urls"] = len(urls)
    up = [urllib.parse.unquote(x).upper() for x in urls]
    blob = "\n".join(up)
    out["match"] = [{"c": c, **{k: (v in blob) for k, v in forms_of(c).items()}} for c in codes[:40]]
    prods = [x for x in urls if re.search(r"/product/|/products/|/goods/|/p/", x)]
    out["n_prod"] = len(prods)
    out["prod_ex"] = [urllib.parse.unquote(x)[-120:] for x in prods[:6]]
    pick = []
    for c in codes[:40]:
        f = forms_of(c)
        hit = [x for x, ux in zip(urls, up) if f["nodash"] in re.sub(r"[-./_ ]", "", ux) or f["seg"] in ux]
        if hit:
            pick.append((c, hit[0]))
    out["pages"] = []
    for c, x in (pick[:3] or [(None, p) for p in prods[:2]]):
        time.sleep(3)
        t4, u4, st4 = T(x)
        ld = [n for n in pf._ld_nodes(t4 or "") if pf._types(n) & {"product", "productgroup"}]
        pg = {"c": c, "u": urllib.parse.unquote(x)[-140:], "st": st4, "len": len(t4 or ""), "title": sn(t4, r"<title", 1, 160, 0),
              "ld": [{k: str(n.get(k))[:140] for k in ("name", "sku", "mpn", "description", "productID", "model") if n.get(k)} for n in ld[:2]],
              "where": sn(t4, re.escape(forms_of(c)["seg"]) if c else r"$^", 4, 200, 120),
              "fields": sn(t4, r"상품코드|모델명|품번|자체상품코드|스타일|제품코드|Style|SKU|style_code|productCode", 6, 200, 60),
              "price": sn(t4, r"정가|소비자가|판매가|product:price|\"price\"", 5, 160, 60)}
        try:
            pg["c24"] = pf.cafe24_full(t4 or "")
        except Exception as e:
            pg["c24_err"] = str(e)[:120]
        out["pages"].append(pg)
    return out


def superga(codes):
    out = []
    for c in codes[:3]:
        f = forms_of(c)
        time.sleep(3)
        t, u, st = T(f"https://www.superga.co.kr/product/search.html?keyword={urllib.parse.quote(f['seg'])}")
        names = [unescape(x) for x in re.findall(r'alt="([^"]{3,120})"', t or "")]
        links = list(dict.fromkeys(re.findall(r'href="(/product/[^"?#]+?/\d+/)', t or "")))
        exact = [l for l in links if f["nodash"].lower() in urllib.parse.unquote(l).lower()]
        ent = {"c": c, "st": st, "n": len(links), "exact": exact[:3], "names": [n for n in names if f["seg"].lower() in n.lower()][:8]}
        if exact:
            time.sleep(3)
            t2, u2, st2 = T("https://www.superga.co.kr" + exact[0])
            ld = [n for n in pf._ld_nodes(t2 or "") if pf._types(n) & {"product", "productgroup"}]
            ent["ld"] = [str(n.get("name"))[:100] for n in ld[:3]]
            try:
                ent["c24"] = pf.cafe24_full(t2 or "")
            except Exception as e:
                ent["c24_err"] = str(e)[:120]
        out.append(ent)
    return out


def market():
    out = {}
    for h in ("https://kream.co.kr", "https://www.kurly.com", "https://www.musinsa.com", "https://www.29cm.co.kr"):
        time.sleep(2)
        try:
            import requests
            r = requests.get(h + "/robots.txt", headers=pf.HDR, timeout=20, allow_redirects=False)
            out[h] = {"st": r.status_code, "body": r.text[:1800]}
        except Exception as e:
            out[h] = {"err": f"{type(e).__name__}: {str(e)[:120]}"}
    return out


def p26():
    E = erp()
    B = E.get("brands") or {}
    R = {"market": market()}
    for b, e in B.items():
        k = MAPH.get(H(b))
        if not k or k not in SITES:
            continue
        codes = e.get("unc") or []
        o = {"sell": e.get("sell"), "n_unc": len(codes)}
        try:
            o["smap"] = smap(SITES[k], codes)
            if k == "c6":
                o["superga"] = superga(codes)
        except Exception:
            o["tb"] = traceback.format_exc()[-1500:]
        R[k] = o
        print(f"p26 {k}", flush=True)
    return R


res = {}
if TASK == "p26":
    try:
        res["p26"] = p26()
    except Exception:
        res["p26_tb"] = traceback.format_exc()[-2500:]
enc_out(res)
