# 임시 시험(병합 안 함 · PR 전에 지움): 83차 — price_fetch v1.70(어그 아동 29CM 브랜드관 · 파타고니아·라코스테 29CM 공식 판매자)을 실제 SKU 단계로 + 뉴에라·바버 국내 몰 찾는 길(결과는 암호화)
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


import datetime
ART_BRANDS = {"언더아머", "어그", "반스"}


def art_diag(raw, key, P):
    """a-rt·29CM·슈마커 플러스 검색 응답을 그대로 줄여 받음(품번마다 — 결과는 암호화)"""
    r = count(P, raw, key)
    out = {}
    for b in ART_BRANDS:
        h = pf.SKU_BRANDS[b]
        for c in (r.get("unc") or {}).get(b, []):
            qs = [pf._sku_norm(c)]
            m = pf._smk_mdl(c)
            if m and m not in qs:
                qs.append(m)
            rec = {}
            for q in qs:
                for ch, host, shop in pf.ART_CH:
                    u = pf.ART_SEARCH.format(h=host, q=urllib.parse.quote(q), ch=ch)
                    try:
                        d = json.loads(pf.get(u).text)
                        rows = d.get("SEARCH") if isinstance(d.get("SEARCH"), list) else []
                        rec[f"art:{shop}:{q}"] = {"n": d.get("SEARCH_COUNT"), "grp": d.get("GROUP_COUNT_CHNNL_NO"),
                                                  "rows": [{k: x.get(k) for k in ("STYLE_INFO", "BRAND_EN_NAME", "NRMAL_AMT", "PRDT_DC_PRICE", "CHNNL_NO", "PRDT_NO", "PRDT_NAME")} for x in rows[:12] if isinstance(x, dict)]}
                    except Exception as e:
                        rec[f"art:{shop}:{q}"] = {"err": f"{type(e).__name__}: {str(e)[:160]}"}
                if h.get("r29"):
                    try:
                        d = json.loads(pf.get(pf.R29_SEARCH.format(urllib.parse.quote(q))).text)
                        prods = (d.get("data") or []) if isinstance(d, dict) and isinstance(d.get("data"), list) else []
                        rec[f"r29:{q}"] = {"n": len(prods), "rows": [{k: x.get(k) for k in ("itemName", "frontBrandNameEng", "frontBrandNo", "consumerPrice", "sellPrice", "itemNo")} for x in prods[:10] if isinstance(x, dict)]}
                    except Exception as e:
                        rec[f"r29:{q}"] = {"err": f"{type(e).__name__}: {str(e)[:160]}"}
                if h.get("smk"):
                    try:
                        t = pf.get(pf.SMK_SEARCH.format(q=urllib.parse.quote(q))).text
                        cards = pf._SMK_CARD.findall(t)
                        rec[f"smk:{q}"] = {"n": len(cards), "rows": [list(x) for x in cards[:10]]}
                    except Exception as e:
                        rec[f"smk:{q}"] = {"err": f"{type(e).__name__}: {str(e)[:160]}"}
            out[f"{b}|{c}"] = rec
    return out


# ---- 국내 몰 품번 찾기(상품 페이지·사이트맵·쇼피파이 목록) — ERP 품번이 페이지 어디에든 있는지(결과는 암호화) ----
_LAST = {}


def kget(u, follow=True):
    h = urllib.parse.urlsplit(u).netloc
    w = 3.0 - (time.time() - _LAST.get(h, 0))
    if w > 0:
        time.sleep(w)
    _LAST[h] = time.time()
    return pf.get(u, follow=follow)


NK = lambda s: re.sub(r"[^0-9A-Z]", "", str(s or "").upper())


def locs(t):
    return [unescape(x).strip() for x in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", t)]


from html import unescape


def walk_sitemaps(seeds, prx, cap_maps=25, cap_urls=6000, t_end=None):
    out, seen, todo, st = [], set(), list(seeds), {"maps": 0, "err": []}
    while todo and st["maps"] < cap_maps and len(out) < cap_urls and (t_end is None or time.time() < t_end):
        u = todo.pop(0)
        if u in seen:
            continue
        seen.add(u)
        try:
            r = kget(u)
            t = r.text
            if u.endswith(".gz") or (r.content[:2] == b"\x1f\x8b"):
                import gzip
                t = gzip.decompress(r.content).decode("utf-8", "replace")
        except Exception as e:
            st["err"].append(f"{u[:90]} {type(e).__name__}: {str(e)[:120]}")
            continue
        st["maps"] += 1
        ls = locs(t)
        if "<sitemapindex" in t[:3000]:
            todo += [x for x in ls if x not in seen]
        else:
            out += [x for x in ls if re.search(prx, x)] if prx else ls
    st["n_urls"] = len(out)
    return out, st


def robots_sitemaps(base):
    try:
        t = kget(base.rstrip("/") + "/robots.txt").text
        return [x.strip() for x in re.findall(r"(?im)^\s*sitemap:\s*(\S+)", t)], t[:1500]
    except Exception as e:
        return [], f"ERR {type(e).__name__}: {str(e)[:150]}"


def page_info(t):
    sk = re.findall(r'"sku"\s*:\s*"([^"]{2,40})"', t)[:12]
    mpn = re.findall(r'"(?:mpn|productID|model|styleCode|style_code|productCode)"\s*:\s*"([^"]{2,40})"', t)[:8]
    cur = sorted(set(re.findall(r'"priceCurrency"\s*:\s*"([A-Z]{3})"', t)) | set(re.findall(r'product:price:currency"\s+content="([A-Z]{3})', t)))
    ttl = re.search(r"(?is)<title[^>]*>(.*?)</title>", t)
    lab = re.findall(r"(?:품번|모델명|모델 번호|상품코드|자체상품코드|스타일|Style(?: No\.?| number| code)?|Article(?: No\.?| number)?|Model(?: No\.?)?)\s*[:：]?\s*(?:</[^>]+>\s*<[^>]+>\s*)*([A-Za-z0-9][A-Za-z0-9 _./-]{2,30})", t)[:8]
    return {"sku": sk, "mpn": mpn, "cur": cur, "title": (unescape(ttl.group(1)).strip()[:90] if ttl else ""), "lab": lab, "won": bool(re.search(r"[0-9][0-9,]{3,}\s*원|₩\s*[0-9]", t))}


def scan_mall(cfg, codes, t_end):
    """cfg: {name, base, sitemaps?, prx, list_pages?, link_rx?, shopify?, max_pages}"""
    o = {"name": cfg["name"], "base": cfg["base"]}
    ok, why = pf.robots_ok(cfg["base"].rstrip("/") + "/")
    o["robots_home"] = [ok, why]
    sms, rtxt = robots_sitemaps(cfg["base"])
    o["robots_sitemaps"] = sms[:8]
    o["robots_head"] = rtxt[:600] if isinstance(rtxt, str) else ""
    ck = {NK(c): c for c in codes}
    sty = {}
    for c in codes:
        s = NK(re.split(r"[-./ _]", c.strip().upper())[0])
        if len(s) >= 4:
            sty.setdefault(s, []).append(c)
    found_full, found_sty, pages, prod_urls = {}, {}, [], []
    if cfg.get("shopify"):
        allp, st = [], {}
        for pg in range(1, 60):
            if time.time() > t_end:
                st["cut"] = True; break
            u = cfg["shopify"].format(p=pg)
            try:
                d = json.loads(kget(u).text)
            except Exception as e:
                st["err"] = f"{type(e).__name__}: {str(e)[:150]}"; break
            ps = d.get("products") or []
            if not ps:
                break
            allp += ps
        o["shopify"] = {"n": len(allp), **st}
        for p in allp:
            txt = NK(p.get("handle")) + "|" + "|".join(NK(v.get("sku")) for v in p.get("variants") or []) + "|" + NK(p.get("title")) + "|" + NK(" ".join(p.get("tags") or []) if isinstance(p.get("tags"), list) else p.get("tags"))
            for k, c in ck.items():
                if k and k in txt:
                    found_full[c] = p.get("handle")
            for s, cs in sty.items():
                if s in txt:
                    found_sty.setdefault(s, p.get("handle"))
        o["shopify_skus_sample"] = [[p.get("handle"), [v.get("sku") for v in (p.get("variants") or [])[:3]], (p.get("variants") or [{}])[0].get("price"), [im.get("src", "").rsplit("/", 1)[-1][:60] for im in (p.get("images") or [])[:1]]] for p in allp[:6]]
        for p in allp:
            for im in (p.get("images") or [])[:3]:
                ni = NK(im.get("src"))
                for k, c in ck.items():
                    if len(k) >= 5 and k in ni:
                        found_full.setdefault(c, "img:" + str(p.get("handle")))
                for s_ in sty:
                    if s_ in ni:
                        found_sty.setdefault(s_, "img:" + str(p.get("handle")))
        prod_urls += [cfg["base"].rstrip("/") + "/products/" + str(p.get("handle")) for p in allp if p.get("handle")]
    seeds = list(cfg.get("sitemaps") or []) or (sms if cfg.get("prx") else [])
    if cfg.get("prx") and seeds:
        pu_, st = walk_sitemaps(seeds, cfg["prx"], t_end=t_end)
        prod_urls += pu_
        o["sitemap"] = st
    if cfg.get("list_pages"):
        for lp in cfg["list_pages"]:
            if time.time() > t_end:
                break
            try:
                t = kget(lp).text
                prod_urls += [urllib.parse.urljoin(lp, unescape(x)) for x in re.findall(cfg["link_rx"], t)]
                nt_ = NK(t)
                o.setdefault("list_n", []).append([lp[-60:], len(t), len(re.findall(cfg["link_rx"], t))])
                for k, c in ck.items():
                    if len(k) >= 5 and k in nt_:
                        found_full.setdefault(c, "list:" + lp)
                for s_ in sty:
                    if s_ in nt_:
                        found_sty.setdefault(s_, "list:" + lp)
            except Exception as e:
                o.setdefault("list_err", []).append(f"{lp[:80]} {type(e).__name__}: {str(e)[:100]}")
    prod_urls = list(dict.fromkeys(prod_urls))
    o["n_prod_urls"] = len(prod_urls)
    # 주소 안에서 먼저 찾기
    for u in prod_urls:
        nu = NK(urllib.parse.unquote(u))
        for k, c in ck.items():
            if len(k) >= 5 and k in nu:
                found_full.setdefault(c, "url:" + u)
        for s, cs in sty.items():
            if s in nu:
                found_sty.setdefault(s, "url:" + u)
    o["url_sample"] = prod_urls[:5]
    # 상품 페이지 몇 개 읽기(품번 꼴·통화 확인 · 페이지 안 ERP 품번)
    mp = cfg.get("max_pages", 12)
    order = [u for u in prod_urls if any(s in NK(urllib.parse.unquote(u)) for s in sty)] + [u for u in prod_urls]
    order = list(dict.fromkeys(order))[:mp]
    for u in order:
        if time.time() > t_end:
            break
        try:
            r = kget(u)
            t = r.text
            pi = page_info(t)
            pi["u"] = u
            pi["st"] = r.status_code
            nt = NK(t)
            hitc = [c for k, c in ck.items() if len(k) >= 5 and k in nt]
            hits = [s for s in sty if s in nt]
            pi["hit_full"] = hitc[:5]
            pi["hit_sty"] = hits[:5]
            for c in hitc:
                found_full.setdefault(c, "page:" + u)
            for s in hits:
                found_sty.setdefault(s, "page:" + u)
            pages.append(pi)
        except Exception as e:
            pages.append({"u": u, "err": f"{type(e).__name__}: {str(e)[:150]}"})
    o["pages"] = pages
    o["n_codes"] = len(codes)
    o["n_styles"] = len(sty)
    o["found_full"] = found_full
    o["found_sty"] = found_sty
    return o


# ---- 81차 갈래별 시험 ----
def shape_task(raw):
    """읽지 않는 브랜드(SKU_BRANDS 밖)의 판매 중 품번 — 암호화해서만"""
    out = collections.defaultdict(list)
    for it in raw:
        if not isinstance(it, dict) or str(it.get("status") or "").lower() == "planned":
            continue
        rb = str(it.get("brand") or "?").strip()
        if pf._SKU_AL.get(pf._SKU_KEY(rb)):
            continue
        c = str(it.get("code") or "").strip()
        if c:
            out[rb.upper()].append(c)
    return {b: sorted(set(v)) for b, v in out.items()}


def kolon_scan(path, codes, pages=6, prod_pages=4):
    """코오롱몰 목록·검색 화면 상품 자료 → 이름에 ERP 품번·스타일이 있는지 + 상품 페이지 몇 개 전체 글에서"""
    dec = json.JSONDecoder()
    rows, st = [], {}
    for pg in range(1, pages + 1):
        u = pf.KOLON + path + (("&" if "?" in path else "?") + f"page={pg}" if pg > 1 else "")
        try:
            t = kget(u).text.replace('\\"', '"')
        except Exception as e:
            st["err"] = f"{type(e).__name__}: {str(e)[:150]}"; break
        res = None
        for mm in re.finditer(r'"productSearchCodes":\s*', t):
            try:
                d, _ = dec.raw_decode(t, mm.end())
            except ValueError:
                continue
            if isinstance(d, dict) and isinstance(d.get("results"), list):
                res = d; break
        if res is None:
            st["nores"] = pg; break
        st["total"] = (res.get("page") or {}).get("totalCount")
        new = [r for r in res["results"] if isinstance(r, dict)]
        if not new:
            break
        rows += [{"k": r.get("code"), "n": r.get("name"), "sb": r.get("supplierBrandName"), "p": (r.get("price") or {}).get("price"),
                  "w": (r.get("price") or {}).get("wishPrice"), "cur": (r.get("price") or {}).get("currencyIso"), "col": r.get("color")} for r in new]
        if st.get("total") and len(rows) >= int(st["total"]):
            break
    ck = {NK(c): c for c in codes}
    sty = {}
    for c in codes:
        s = NK(re.split(r"[-./ _]", c.strip().upper())[0])
        if len(s) >= 4:
            sty.setdefault(s, []).append(c)
    hit_full, hit_sty = {}, {}
    for r in rows:
        nn = NK(r.get("n"))
        for k, c in ck.items():
            if len(k) >= 5 and k in nn:
                hit_full.setdefault(c, r["k"])
        for s in sty:
            if s in nn:
                hit_sty.setdefault(s, r["k"])
    pages_ = []
    for r in rows[:prod_pages]:
        try:
            t = kget(f"{pf.KOLON}/Product/{r['k']}").text
            nt = NK(t)
            imgs = re.findall(r'https?://[^"\s]+?\.(?:jpg|jpeg|png|gif)', t)
            pages_.append({"k": r["k"], "full": [c for k, c in ck.items() if len(k) >= 5 and k in nt][:6], "sty": [s for s in sty if s in nt][:6],
                           "img_names": [urllib.parse.unquote(x.rsplit("/", 1)[-1])[:80] for x in imgs if "kolon" in x or "detail" in x.lower()][:12],
                           "meta_desc": (re.search(r'<meta[^>]+name="description"[^>]+content="([^"]{0,300})', t) or [None, ""])[1]})
        except Exception as e:
            pages_.append({"k": r["k"], "err": f"{type(e).__name__}: {str(e)[:150]}"})
    return {"st": st, "n_rows": len(rows), "rows_sample": rows[:8], "sb": sorted({str(r.get('sb')) for r in rows})[:10],
            "hit_full": hit_full, "hit_sty": hit_sty, "pages": pages_, "n_codes": len(codes)}


def both_ua(u):
    """같은 주소를 지금 이름·11-23 전 이름으로 한 번씩(이미 막힌 적 있는 사이트 다시 확인 — 우회 아님)"""
    out = {}
    import requests
    if not u.endswith("/robots.txt"):
        ok, why = pf.robots_ok(u)
        if not ok:
            return {"robots": why}
    for nm, ua in (("now", pf.UA), ("old", pf.OLD_UA)):
        try:
            r = requests.get(u, headers={"User-Agent": ua, "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.5"}, timeout=25, allow_redirects=False)
            out[nm] = {"st": r.status_code, "len": len(r.content), "loc": r.headers.get("Location"), "chal": bool(pf.CHALLENGE.search(r.text[:30000])),
                       "title": (re.search(r"(?is)<title[^>]*>(.*?)</title>", r.text) or [None, ""])[1].strip()[:80]}
        except Exception as e:
            out[nm] = {"err": f"{type(e).__name__}: {str(e)[:150]}"}
        time.sleep(3)
    return out


def patagonia_scan(codes, t_end):
    o = {}
    sty = {}
    for c in codes:
        m = re.match(r"\s*(\d{5})", c)
        if m:
            sty.setdefault(m.group(1), []).append(c)
    o["n_codes"], o["n_sty"] = len(codes), len(sty)
    try:
        t = kget("https://www.patagonia.co.kr/").text
    except Exception as e:
        return {"err": f"home {type(e).__name__}: {str(e)[:150]}"}
    cats = list(dict.fromkeys(re.findall(r'href="(/shop/goodsList/\d+)[^"]*"', t)))
    o["n_cats"] = len(cats)
    seen, cards = set(), []
    for cpath in cats[:40]:
        if time.time() > t_end:
            o["cut"] = True; break
        try:
            tt = kget("https://www.patagonia.co.kr" + cpath).text
        except Exception as e:
            o.setdefault("cat_err", []).append(f"{cpath} {type(e).__name__}: {str(e)[:80]}"); continue
        for gid in re.findall(r"/shop/goodsView/(\d+)", tt):
            if gid not in seen:
                seen.add(gid)
        for m in re.finditer(r"\((?:[A-Z]{3,5})\)\s*\((\d{5}[A-Z]\d)\)", tt):
            cards.append(m.group(1))
        o.setdefault("tc", []).append(re.findall(r'totalCount["\s:=]+(\d+)', tt)[:1])
    o["n_goods"] = len(seen)
    o["card_styles"] = sorted(set(x[:5] for x in cards))[:400]
    o["hit_sty"] = sorted(s for s in sty if s in set(x[:5] for x in cards))
    # 상품 페이지 3개 — Style No. 꼴·가격
    pg = []
    for gid in list(seen)[:3]:
        try:
            tt = kget(f"https://www.patagonia.co.kr/shop/goodsView/{gid}").text
            pg.append({"gid": gid, "style": re.findall(r"Style No\.?\s*[#:]?\s*([0-9]{5}[A-Z0-9]{0,2})", tt)[:3],
                       "won": re.findall(r"([0-9]{1,3}(?:,[0-9]{3})+)\s*원", tt)[:4], "title": (re.search(r"(?is)<title[^>]*>(.*?)</title>", tt) or [None, ""])[1][:80]})
        except Exception as e:
            pg.append({"gid": gid, "err": f"{type(e).__name__}: {str(e)[:120]}"})
    o["pages"] = pg
    return o


def cafe24_search(base, codes, n=6):
    out = []
    for c in codes[:n]:
        u = base.rstrip("/") + "/product/search.html?keyword=" + urllib.parse.quote(c)
        try:
            t = kget(u).text
            prods = list(dict.fromkeys(re.findall(r'href="(/product/[^"]+?/\d+/)', t)))[:6]
            out.append({"c": c, "n": len(prods), "p": prods, "none_msg": bool(re.search(r"검색결과가 없|일치하는 정보가 없|결과가 없습니다", t))})
        except Exception as e:
            out.append({"c": c, "err": f"{type(e).__name__}: {str(e)[:150]}"})
    return out


def skechers_scan(codes):
    o = {"robots": both_ua("https://www.skecherskorea.co.kr/robots.txt")}
    res = []
    for c in codes[:6]:
        u = "https://www.skecherskorea.co.kr/product/" + urllib.parse.quote(c.replace(" ", ""))
        try:
            r = kget(u)
            t = r.text
            res.append({"c": c, "st": r.status_code, "model": re.findall(r'data-model="([^"]{2,40})"', t)[:3], "retail": re.findall(r"retailPrice[\"':\s]+([0-9.]+)", t)[:3],
                        "title": (re.search(r"(?is)<title[^>]*>(.*?)</title>", t) or [None, ""])[1][:80]})
        except Exception as e:
            res.append({"c": c, "err": f"{type(e).__name__}: {str(e)[:150]}"})
    o["pages"] = res
    try:
        t = kget("https://www.skecherskorea.co.kr/").text
        o["home_codes"] = sorted(set(re.findall(r"/product/([A-Z0-9]{8,16})", t)))[:15]
    except Exception as e:
        o["home_err"] = f"{type(e).__name__}: {str(e)[:150]}"
    return o


def r29_brand(keyword, codes, pages_n=3):
    """29CM 검색(브랜드 이름) — 상품 이름에 ERP 품번·스타일이 있는지, 판매자 상호(상품 페이지 2~3개)"""
    o = {}
    try:
        d = json.loads(pf.get(pf.R29_SEARCH.format(urllib.parse.quote(keyword))).text)
    except Exception as e:
        return {"err": f"{type(e).__name__}: {str(e)[:150]}"}
    its = [x for x in (d.get("data") or []) if isinstance(x, dict)]
    o["n"] = len(its)
    o["brands"] = sorted({f"{x.get('frontBrandNameEng')}#{x.get('frontBrandNo')}" for x in its})[:10]
    ck = {NK(c): c for c in codes}
    sty = {NK(re.split(r"[-./ _]", c.strip().upper())[0]): c for c in codes if len(NK(re.split(r"[-./ _]", c.strip().upper())[0])) >= 4}
    o["names"] = [x.get("itemName") for x in its[:25]]
    o["hit_full"] = [c for k, c in ck.items() if len(k) >= 5 and any(k in NK(x.get("itemName")) for x in its)]
    o["hit_sty"] = [s for s in sty if any(s in NK(x.get("itemName")) for x in its)]
    sel = []
    for x in its[:pages_n]:
        try:
            t = pf.get(f"{pf.R29_WWW}/products/{x['itemNo']}").text
            sm = re.search(r'<td[^>]*data-stn-id="[^"]*_상호명"[^>]*>\s*([^<]{1,60}?)\s*<', t)
            im = re.search(r'<td[^>]*data-stn-id="[^"]*수입[^"]*"[^>]*>\s*([^<]{1,80}?)\s*<', t)
            sel.append({"no": x.get("itemNo"), "seller": sm.group(1) if sm else None, "importer": im.group(1) if im else None, "name": x.get("itemName")})
        except Exception as e:
            sel.append({"no": x.get("itemNo"), "err": f"{type(e).__name__}: {str(e)[:120]}"})
    o["sellers"] = sel
    return o


# ---- 82차: 81차에서 길이 보인 곳 자세히 ----
def hrefs(t, rx):
    return list(dict.fromkeys(unescape(x) for x in re.findall(rx, t)))


def deep_barbour(codes):
    o = {"n_codes": len(codes)}
    o["robots"] = kget("https://www.barbour.kr/robots.txt").text[:1500]
    t = kget("https://www.barbour.kr/").text
    links = hrefs(t, r'href="([^"]*goods_view\.php\?goodsNo=\d+)"')
    cats = hrefs(t, r'href="([^"]*goods_list\.php\?cateCd=\d+)"')
    o["n_links"], o["n_cats"] = len(links), len(cats)
    ck = {NK(c): c for c in codes}
    sty = {NK(c.split("-")[0]): c for c in codes}
    pages = []
    for u in links[:5]:
        u = urllib.parse.urljoin("https://www.barbour.kr/", u)
        try:
            tt = kget(u).text
            pi = page_info(tt)
            pi["u"] = u
            pi["codes_in_page"] = sorted(set(re.findall(r"\b([A-Z]{3}\d{4}[A-Z]{0,2}\d{0,2})\b", tt)))[:12]
            pi["fixed"] = re.findall(r'set_goods_fixedPrice[^0-9]{0,20}([0-9.]+)', tt)[:2]
            pi["hit_full"] = [c for k, c in ck.items() if k in NK(tt)]
            pi["hit_sty"] = [s for s in sty if s in NK(tt)]
            pages.append(pi)
        except Exception as e:
            pages.append({"u": u, "err": f"{type(e).__name__}: {str(e)[:150]}"})
    o["pages"] = pages
    # 목록 화면(분류) 3개 — 이름 안 품번
    names = []
    for cu in cats[:4]:
        try:
            tt = kget(urllib.parse.urljoin("https://www.barbour.kr/", cu)).text
            names += re.findall(r"\b([A-Z]{3}\d{4}[A-Z]{0,2}\d{0,2})\b", tt)
        except Exception as e:
            o.setdefault("cat_err", []).append(f"{type(e).__name__}: {str(e)[:100]}")
    o["list_codes"] = sorted(set(names))[:80]
    o["hit_list_sty"] = sorted(s for s in sty if s in {NK(x)[:7] for x in names})
    return o


def deep_newera(codes):
    o = {"n_codes": len(codes)}
    o["robots"] = kget("https://www.neweracapkorea.com/robots.txt").text[:600]
    t = kget("https://www.neweracapkorea.com/").text
    links = hrefs(t, r'href="([^"]*shopdetail\.html\?branduid=\d+[^"]*)"')
    o["n_links"] = len(links)
    ck = {NK(c): c for c in codes}
    o["home_hits"] = [c for k, c in ck.items() if k in NK(t)]
    pages = []
    for u in links[:6]:
        u = urllib.parse.urljoin("https://www.neweracapkorea.com/", u)
        try:
            tt = kget(u).text
            pi = page_info(tt)
            pi["u"] = u
            pi["num8"] = sorted(set(re.findall(r"(?<!\d)(\d{8})(?!\d)", tt)))[:12]
            pi["hit_full"] = [c for k, c in ck.items() if k in NK(tt)]
            pages.append(pi)
        except Exception as e:
            pages.append({"u": u, "err": f"{type(e).__name__}: {str(e)[:150]}"})
    o["pages"] = pages
    return o


def deep_rab(codes):
    o = {"n_codes": len(codes)}
    t = kget("https://rab.equipment/kr/mens/all-jackets").text
    hs = hrefs(t, r'href="(https://rab\.equipment/kr/[^"#?]+)"')
    o["hrefs_sample"] = hs[:80]
    o["n_hrefs"] = len(hs)
    o["jsonld_types"] = re.findall(r'"@type"\s*:\s*"([A-Za-z]+)"', t)[:20]
    prod = [h for h in hs if h.count("-") >= 2 and not any(x in h for x in ("/mens/", "/womens/", "/kids/", "/collections/", "/customer", "/checkout"))]
    o["prod_guess"] = prod[:20]
    ck = {NK(c): c for c in codes}
    sty = {NK("-".join(c.split("-")[:2])): c for c in codes}
    pages = []
    for u in prod[:5]:
        try:
            tt = kget(u).text
            pi = page_info(tt)
            pi["u"] = u
            pi["pg"] = re.findall(r'"productGroupID"\s*:\s*"([^"]+)"', tt)[:2]
            pi["hit_full"] = [c for k, c in ck.items() if k in NK(tt)]
            pi["hit_sty"] = [s for s in sty if s in NK(tt)]
            pages.append(pi)
        except Exception as e:
            pages.append({"u": u, "err": f"{type(e).__name__}: {str(e)[:150]}"})
    o["pages"] = pages
    return o


def deep_bearpaw(codes):
    o = {"n_codes": len(codes)}
    t = kget("https://bearpaw.co.kr/").text
    cats = [u for u in hrefs(t, r'href="(/category/[^"]+?/\d+/)"')]
    o["cats"] = cats[:30]
    names = set(re.findall(r"\b(K\d{7}[A-Z]{2}-[A-Z])\b", t.upper()))
    for cu in cats[:14]:
        for pg in (1, 2):
            try:
                tt = kget(urllib.parse.urljoin("https://bearpaw.co.kr/", cu) + (f"?page={pg}" if pg > 1 else "")).text
                names |= set(re.findall(r"\b(K\d{7}[A-Z]{2}-[A-Z])\b", tt.upper()))
            except Exception as e:
                o.setdefault("err", []).append(f"{type(e).__name__}: {str(e)[:80]}")
    o["n_kr_codes"] = len(names)
    o["kr_sample"] = sorted(names)[:40]
    hit = {}
    for c in codes:
        m = re.match(r"(\d{4})([A-Z])-(\d{3})$", c.strip().upper())
        if m:
            k = [n for n in names if n.startswith("K" + m.group(1) + m.group(3)) and n.endswith("-" + m.group(2))]
            hit[c] = k
            if not k:
                hit[c + "|style"] = sorted(n for n in names if n.startswith("K" + m.group(1)))[:6]
    o["hit"] = hit
    return o


def r29_codes(brand_hint, codes, q_of=lambda c: c, pages_n=1):
    out = {}
    for c in codes[:12]:
        q = q_of(c)
        try:
            d = json.loads(pf.get(pf.R29_SEARCH.format(urllib.parse.quote(q))).text)
            its = [x for x in (d.get("data") or []) if isinstance(x, dict)]
            rows = [{"nm": x.get("itemName"), "b": f"{x.get('frontBrandNameEng')}#{x.get('frontBrandNo')}", "cp": x.get("consumerPrice"), "no": x.get("itemNo")} for x in its[:10]]
            sel = []
            for x in its[:pages_n]:
                try:
                    tt = pf.get(f"{pf.R29_WWW}/products/{x['itemNo']}").text
                    sm = re.search(r'<td[^>]*data-stn-id="[^"]*_상호명"[^>]*>\s*([^<]{1,60}?)\s*<', tt)
                    sel.append({"no": x.get("itemNo"), "seller": sm.group(1) if sm else None,
                                "strike": re.findall(r'"StrikethroughPrice"[^}]{0,80}"price"\s*:\s*"?([0-9.]+)', tt)[:2],
                                "offer": re.findall(r'"offers"\s*:\s*\{[^}]{0,200}"price"\s*:\s*"?([0-9.]+)', tt)[:2]})
                except Exception as e:
                    sel.append({"err": f"{type(e).__name__}: {str(e)[:100]}"})
            out[c] = {"q": q, "n": len(its), "rows": rows, "sel": sel}
        except Exception as e:
            out[c] = {"err": f"{type(e).__name__}: {str(e)[:150]}"}
    return out


def deep_newera2(codes):
    o = {"n_codes": len(codes)}
    t = kget("https://www.neweracapkorea.com/").text
    o["forms"] = [f[:300] for f in re.findall(r"(?is)<form[^>]*>", t)][:10]
    o["inputs"] = sorted(set(re.findall(r'(?is)<input[^>]*name="([^"]+)"', t)))[:40]
    o["search_js"] = re.findall(r"(?is)(shopbrand\.html\?[^\"'<> ]{0,120})", t)[:10] + re.findall(r"(?is)(search[_a-z]*\.html[^\"'<> ]{0,80})", t)[:10]
    try:
        r = kget("https://www.neweracapkorea.com/sitemap.xml")
        o["sitemap"] = {"st": r.status_code, "len": len(r.text), "head": r.text[:300], "n_loc": len(locs(r.text))}
    except Exception as e:
        o["sitemap"] = f"{type(e).__name__}: {str(e)[:150]}"
    tries = []
    for c in codes[:2]:
        for u in (f"https://www.neweracapkorea.com/shop/shopbrand.html?search={c}&type=X",
                  f"https://www.neweracapkorea.com/shop/shopbrand.html?search={c}",
                  f"https://www.neweracapkorea.com/m/search.html?search={c}"):
            try:
                tt = kget(u).text
                tries.append({"u": u.replace(c, "<c>"), "len": len(tt), "links": len(set(re.findall(r"branduid=(\d+)", tt))), "has_code": NK(c) in NK(tt),
                              "noresult": bool(re.search(r"검색결과가 없|검색된 상품이 없|상품이 없습니다", tt))})
            except Exception as e:
                tries.append({"u": u.replace(c, "<c>"), "err": f"{type(e).__name__}: {str(e)[:120]}"})
    o["tries"] = tries
    # 분류 목록 쪽 상품 수
    cats = sorted(set(re.findall(r'shopbrand\.html\?xcode=(\d+)', t)))
    o["n_xcode"] = len(cats)
    return o


def deep_barbour2(codes):
    o = {"n_codes": len(codes)}
    t = kget("https://www.barbour.kr/").text
    cats = hrefs(t, r'href="([^"]*goods_list\.php\?cateCd=\d+)"')
    o["cats"] = cats[:5]
    for cu in cats[:2]:
        tt = kget(urllib.parse.urljoin("https://www.barbour.kr/", cu)).text
        o.setdefault("cat_pages", []).append({"u": cu, "len": len(tt), "hrefs": sorted(set(re.findall(r'href="([^"]*goods[^"]*)"', tt)))[:15],
                                              "codes": sorted(set(re.findall(r"\b([A-Z]{3}\d{4}[A-Z]{0,2}\d{0,2})\b", tt)))[:20]})
        gv = re.findall(r'goods_view\.php\?goodsNo=(\d+)', tt)
        for g in gv[:2]:
            pt = kget(f"https://www.barbour.kr/goods/goods_view.php?goodsNo={g}").text
            o.setdefault("pages", []).append({"g": g, "codes": sorted(set(re.findall(r"\b([A-Z]{3}\d{4}[A-Z]{0,2}\d{0,2})\b", pt)))[:12],
                                               "labels": re.findall(r"(상품코드|자체상품코드|모델명|품번|모델번호)[^<]{0,10}</[^>]+>\s*<[^>]+>\s*([^<]{1,40})", pt)[:6],
                                               "fixed": re.findall(r"set_goods_fixedPrice[^0-9]{0,20}([0-9.]+)", pt)[:2], "price": re.findall(r"set_goods_price[^0-9]{0,20}([0-9.]+)", pt)[:2],
                                               "hit": [c for c in codes if NK(c) in NK(pt) or NK(c.split("-")[0]) in NK(pt)]})
    return o


SCAN = json.loads(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe81_cfg.json")).read())


def erp_codes_for(raw, names):
    names = {NK(n) for n in names}
    out = []
    for it in raw:
        if isinstance(it, dict) and NK(it.get("brand")) in names and str(it.get("status") or "").lower() != "planned":
            c = str(it.get("code") or "").strip().upper()
            if c:
                out.append(c)
    return sorted(set(out))


def main():
    t0 = time.time()
    raw, tok = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    o = {"task": TASK}
    if TASK == "shape":
        o["shape"] = shape_task(raw)
    elif TASK == "sD":
        t_end = time.time() + int(os.environ.get("BUDGET", "780"))
        cod = lambda *ns: erp_codes_for(raw, ns)
        d = {}
        def run(k, f):
            if time.time() > t_end:
                d[k] = {"skip": "time"}; return
            try:
                d[k] = f()
            except Exception:
                d[k] = {"err": traceback.format_exc()[-800:]}
        run("reach_barbour", lambda: {"robots": both_ua("https://www.barbour.kr/robots.txt"), "home": both_ua("https://www.barbour.kr/")})
        run("reach_newera", lambda: {"robots": both_ua("https://www.neweracapkorea.com/robots.txt")})
        run("reach_ecco", lambda: {"robots": both_ua("https://kr.ecco.com/robots.txt"), "sitemap": both_ua("https://kr.ecco.com/sitemap.xml")})
        run("reach_kangol", lambda: {"robots": both_ua("https://www.kangolkorea.com/robots.txt"), "home": both_ua("https://www.kangolkorea.com/")})
        run("patagonia", lambda: patagonia_scan(cod("PATAGONIA"), min(t_end, time.time() + 200)))
        run("kolon_jlindeberg", lambda: kolon_scan("/Brands/JLINDEBERG/List/133020162578", cod("J.LINDEBERG", "J LINDEBERG", "JLINDEBERG")))
        run("kolon_rab", lambda: kolon_scan("/Brands/rab", cod("RAB")))
        run("kolon_sr_search", lambda: kolon_scan("/Search?keyword=" + urllib.parse.quote("스포티앤리치"), cod("SPORTY AND RICH", "SPORTY & RICH"), pages=3))
        run("kolon_sr_bimba", lambda: kolon_scan("/Brands/BIMBAYLOLA", cod("SPORTY AND RICH", "SPORTY & RICH"), pages=3))
        run("kolon_oakley", lambda: kolon_scan("/Brands/OAKLEYEYEWEAR", cod("OAKLEY"), pages=3, prod_pages=2))
        run("r29_helen", lambda: r29_brand("헬렌카민스키", cod("HELEN KAMINSKI")))
        run("r29_polo", lambda: r29_brand("폴로 랄프로렌", cod("POLO RALPH LAUREN", "POLO")))
        run("r29_lacoste", lambda: r29_brand("라코스테", cod("LACOSTE")))
        run("r29_diesel", lambda: r29_brand("디젤", cod("DIESEL")))
        run("r29_patagonia", lambda: r29_brand("파타고니아", cod("PATAGONIA")))
        run("skechers", lambda: skechers_scan(cod("SKECHERS")))
        run("c24_9house", lambda: cafe24_search("https://9house.co.kr", cod("BAREBONES")))
        run("c24_dickies", lambda: cafe24_search("https://dickieskr.com", cod("DICKIES")))
        o["sD"] = d
    elif TASK == "deep":
        cod = lambda *ns: erp_codes_for(raw, ns)
        d = {}
        def run(k, f):
            try:
                d[k] = f()
            except Exception:
                d[k] = {"err": traceback.format_exc()[-800:]}
        ugg = [str(it.get("code") or "").strip().upper() for it in raw if isinstance(it, dict) and pf._SKU_AL.get(pf._SKU_KEY(str(it.get("brand") or ""))) == "어그"
               and str(it.get("status") or "").lower() != "planned"]
        uggk = sorted({c for c in ugg if re.match(r"^\d{4,7}K-", c)})
        d["ugg_k_count"] = {"all": len(set(ugg)), "k": len(uggk)}
        run("r29_ugg_k", lambda: r29_codes("UGG", uggk, pages_n=1))
        run("r29_patagonia", lambda: r29_codes("PATAGONIA", cod("PATAGONIA"), q_of=lambda c: c.split("-")[0], pages_n=1))
        run("r29_lacoste", lambda: r29_codes("LACOSTE", cod("LACOSTE"), q_of=lambda c: c.split("-")[0], pages_n=1))
        run("barbour", lambda: deep_barbour(cod("BARBOUR")))
        run("newera", lambda: deep_newera(cod("NEW ERA", "NEWERA")))
        run("rab", lambda: deep_rab(cod("RAB")))
        run("bearpaw", lambda: deep_bearpaw(cod("BEARPAW")))
        o["deep"] = d
    elif TASK == "ne":
        cod = lambda *ns: erp_codes_for(raw, ns)
        d = {}
        for k, f in (("newera", lambda: deep_newera2(cod("NEW ERA", "NEWERA"))), ("barbour", lambda: deep_barbour2(cod("BARBOUR")))):
            try:
                d[k] = f()
            except Exception:
                d[k] = {"err": traceback.format_exc()[-800:]}
        o["ne"] = d
    elif TASK in ("ua10", "t170"):
        P = json.load(open("docs/prices.json"))
        key = hashlib.pbkdf2_hmac("sha256", tok.encode(), b"kr-none|v1", pf.KR_NONE_ITER, 32)
        r = count(P, raw, key)
        BR = ("언더아머", "어그", "반스") if TASK == "ua10" else ("파타고니아", "라코스테", "어그")
        unc = {b: v for b, v in (r.get("unc") or {}).items() if b in BR}
        if TASK == "t170":
            uk = sorted({str(it.get("code") or "").strip().upper() for it in raw if isinstance(it, dict) and pf._SKU_AL.get(pf._SKU_KEY(str(it.get("brand") or ""))) == "어그"
                         and str(it.get("status") or "").lower() != "planned" and re.match(r"^\d{4,7}K-", str(it.get("code") or "").strip().upper())})
            unc["어그"] = sorted(set(unc.get("어그", [])) | set(uk))
        rawb = {}
        for it in raw:
            if isinstance(it, dict):
                rb = str(it.get("brand") or "?")
                b = pf._SKU_AL.get(pf._SKU_KEY(rb))
                if b:
                    rawb.setdefault(b, rb)
        test = [{"brand": rawb.get(b, b), "code": c, "status": "selling"} for b, cs in unc.items() for c in cs]
        o["unc"] = unc
        os.environ[pf.SKU_ENV_TEST] = json.dumps(test, ensure_ascii=False)
        rep_codes = collections.defaultdict(set)
        for p in pf.PRODUCTS:
            rep_codes[p["brand"]].add(pf._sku_norm(p["code"]))
        rep_items = [it for it in P.get("items") or [] if it.get("kind") != "sku"]
        import io, contextlib
        now = datetime.datetime.now(pf.KST); today = now.date()
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                items, meta = pf.sku_stage(P, time.time(), today, today.isoformat(), rep_codes, rep_items)[:2]
            want = {(b, pf._sku_norm(c)) for b, cs in unc.items() for c in cs}
            res = {}
            for it in items:
                b = it.get("brand")
                k = (b, pf._sku_norm(it.get("code")))
                mk = "-model-" in str(it.get("id")) and any(b == b2 and str(c2).startswith(str(it.get("code"))) for (b2, c2) in want)
                if k in want or mk:
                    kr = (it.get("m") or {}).get("KR") or {}
                    res[it["id"]] = {"code": it.get("code"), "p": kr.get("p"), "lvl": kr.get("lvl"), "shop": kr.get("shop"), "stale": kr.get("stale_since"),
                                     "why": kr.get("why"), "kr_status": it.get("kr_status")}
            o["res"] = res
            kn = (meta or {}).get("kr_none") if isinstance(meta, dict) else None
            o["kr_none_n"] = len((kn or {}).get("tags") or []) if isinstance(kn, dict) else None
        except Exception:
            o["err"] = traceback.format_exc()[-1500:]
        lg = buf.getvalue().splitlines()
        o["log"] = [l[:400] for l in lg if any(x in l for x in ("언더아머", "어그", "반스", "파타고니아", "라코스테", "SKU 정가", "판매처", "a-rt", "29CM"))][-200:]
    elif TASK.startswith("art"):
        key = hashlib.pbkdf2_hmac("sha256", tok.encode(), b"kr-none|v1", pf.KR_NONE_ITER, 32)
        P = json.load(open("docs/prices.json"))
        try:
            o["art"] = art_diag(raw, key, P)
        except Exception:
            o["err"] = traceback.format_exc()[-1500:]
    else:
        grp = [c for c in SCAN if c.get("task") == TASK]
        res = []
        per = max(60, (int(os.environ.get("BUDGET", "780")) - 30) // max(1, len(grp)))
        for cfg in grp:
            codes = erp_codes_for(raw, cfg["erp"])
            if not codes:
                res.append({"name": cfg["name"], "skip": "목록에 이 브랜드 판매 중 품번 없음"}); continue
            try:
                res.append(scan_mall(cfg, codes, time.time() + per))
            except Exception:
                res.append({"name": cfg["name"], "err": traceback.format_exc()[-1200:]})
        o["scan"] = res
    o["secs"] = int(time.time() - t0)
    enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
