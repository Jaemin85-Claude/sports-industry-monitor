# 임시 시험(병합 안 함 · PR 전에 지움): 187차 — 1/1에 연다고 보도된 국내 공식몰(호카·뉴발란스) 접속·품번 찾는 길 시험(결과는 암호화)
# 우리 봇 이름(price_fetch get — 지금 이름) + 11-23 전 이름(첫 화면·robots.txt만 비교) · robots.txt 준수 · 봇 확인 화면이면 멈춤(우회 없음) · 번호 훑기 없음
# 결과는 암호화해서만 찍음(ERP 품번·찾은 수가 공개 로그에 남지 않게)
import base64, collections, json, os, re, subprocess, tempfile, time, traceback, urllib.parse, urllib.request, zlib
import requests
import price_fetch as pf

PUB = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe_kr13.pub")).read()
TASK = os.environ.get("PROBE_TASK", "all")
CANDS = json.loads(os.environ.get("CANDS") or "{}")   # {"hoka": ["https://..."], "nb": [...]} — 워크플로우에 적은 후보 주소
NK = lambda s: re.sub(r"[^0-9A-Z]", "", str(s or "").upper())
ERP_B = {"hoka": "호카", "nb": "뉴발란스"}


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


def erp_list():
    url, tok = os.environ.get(pf.SKU_ENV_URL, "").strip(), pf._sku_token()
    if not url or not tok:
        return None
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


def raw_try(url, ua, hops=5):
    """첫 화면·robots.txt만 — 두 이름 비교용(넘겨짐은 직접 따라가며 기록 · 본문은 앞부분만)"""
    chain = []
    for _ in range(hops + 1):
        try:
            r = requests.get(url, headers={**pf.HDR, "User-Agent": ua}, timeout=25, allow_redirects=False)
        except requests.RequestException as e:
            chain.append({"u": url, "err": type(e).__name__ + ": " + str(e)[:160]}); return chain, None
        loc = r.headers.get("Location") if 300 <= r.status_code < 400 else None
        chain.append({"u": url, "st": r.status_code, "len": len(r.content or b""), "ct": r.headers.get("Content-Type"), "srv": r.headers.get("Server"),
                      "loc": loc, "chal": pf._challenge(r)})
        if not loc:
            return chain, r
        url = urllib.parse.urljoin(url, loc)
    return chain, None


def hints(html):
    h = html or ""
    plat = [k for k, rx in {"shopify": r"cdn\.shopify\.com|Shopify\.theme", "sfcc": r"demandware|/on/demandware\.store|dwvar_", "cafe24": r"cafe24|ec-base",
                             "godo": r"godomall|goods_view\.php", "magento": r"Magento|mage/", "nextjs": r"__NEXT_DATA__|/_next/", "nuxt": r"__NUXT__",
                             "salesforce_b2c": r"sfcc|commercecloud", "vtex": r"vtex", "makeshop": r"makeshop", "imweb": r"imweb", "wisa": r"wisa"}.items()
            if re.search(rx, h, re.I)]
    title = re.search(r"(?is)<title[^>]*>(.*?)</title>", h)
    biz = re.findall(r"(사업자\s*등록\s*번호[^0-9]{0,20}[\d-]{10,14}|상호\s*[:：]?\s*[^<|\n]{2,40}|통신판매업\s*신고[^<\n]{0,40}|대표(?:자|이사)?\s*[:：]\s*[^<|\n]{2,20})", re.sub(r"<[^>]+>", " | ", h))
    forms = re.findall(r'<form[^>]+action="([^"]{1,120})"', h)[:6]
    links = collections.Counter(urllib.parse.urlsplit(x).path.split("/")[1] if urllib.parse.urlsplit(x).path.count("/") else "" for x in re.findall(r'href="(/[^"#?]{1,120})', h))
    return {"plat": plat, "title": (title.group(1).strip()[:120] if title else None), "biz": [re.sub(r"\s+", " ", b)[:80] for b in biz[:10]],
            "forms": forms, "paths": links.most_common(15), "ld": len(re.findall(r"application/ld\+json", h)), "size": len(h)}


def prod_info(html, codes_nk):
    nodes = [n for n in pf._ld_nodes(html) if pf._types(n) & {"product", "productgroup"}]
    out = []
    for n in nodes[:4]:
        offs = n.get("offers")
        offs = offs if isinstance(offs, list) else [offs] if offs else []
        o2 = []
        for o in offs[:4]:
            if isinstance(o, dict):
                o2.append({k: o.get(k) for k in ("price", "priceCurrency", "lowPrice", "highPrice", "availability")} | {"spec": str(o.get("priceSpecification"))[:200]})
        out.append({"name": str(n.get("name"))[:80], "sku": str(n.get("sku"))[:40], "mpn": str(n.get("mpn"))[:40], "pid": str(n.get("productID"))[:40],
                    "offers": o2, "nvar": len(n.get("hasVariant") or [])})
    txt = re.sub(r"<[^>]+>", " ", html)
    won = re.findall(r"[\d,]{5,9}\s*원", txt)[:12]
    code_lbl = re.findall(r"(?:품번|상품코드|스타일\s*코드|모델\s*번호|Style(?:\s*(?:No|Code))?\.?|SKU)\s*[:：]?\s*([A-Z0-9][A-Z0-9 _./-]{3,24})", txt, re.I)[:6]
    strike = bool(re.search(r"<(?:del|s|strike)\b|line-through|strikethrough|original-price|price--compare|was-price|list-price", html, re.I))
    meta = re.findall(r'<meta[^>]+property="(?:product:price:amount|og:price:amount|product:price:currency)"[^>]+content="([^"]{1,30})"', html)
    nd = "__NEXT_DATA__" in html
    hits = sorted({c for c in codes_nk if c and c in NK(html)})[:20] if codes_nk else []
    return {"ld": out, "won": won, "code_lbl": code_lbl, "strike": strike, "meta": meta, "next": nd, "erp_hits": len(hits)}


def run_host(base, codes, pub_codes):
    o = {"base": base}
    host = urllib.parse.urlsplit(base).netloc
    # 1) 두 이름으로 robots.txt·첫 화면
    for nm, ua in (("new", pf.UA), ("old", pf.OLD_UA)):
        rc, rr = raw_try(base + "/robots.txt", ua)
        fc, fr = raw_try(base + "/", ua)
        o[nm] = {"robots": rc, "robots_txt": (rr.text[:2500] if rr is not None and rr.status_code == 200 else None), "front": fc,
                 "front_hints": hints(fr.text) if fr is not None and fr.status_code == 200 else None}
        time.sleep(3)
    newok = o["new"]["front"] and o["new"]["front"][-1].get("st") == 200 and not o["new"]["front"][-1].get("chal")
    oldok = o["old"]["front"] and o["old"]["front"][-1].get("st") == 200 and not o["old"]["front"][-1].get("chal")
    o["open_new"], o["open_old"] = bool(newok), bool(oldok)
    if not (newok and oldok):
        return o
    fin = urllib.parse.urlsplit(o["new"]["front"][-1]["u"])
    fbase = f"{fin.scheme}://{fin.netloc}"
    o["final_base"] = fbase
    # 2) robots.txt 규칙(우리 이름 — price_fetch 규칙)과 사이트맵
    try:
        ok, why = pf.robots_ok(fbase + "/")
        o["robots_root"] = [ok, why]
        for p_ in ("/product/", "/products/", "/goods/", "/p/", "/search", "/search?q=test", "/sitemap.xml", "/api/", "/display/", "/shop/"):
            o.setdefault("robots_paths", {})[p_] = pf.robots_ok(fbase + p_)[0]
    except Exception as e:
        o["robots_err"] = str(e)[:200]
    try:
        maps = pf._robots_maps(fin.netloc)
    except Exception as e:
        maps = []; o["maps_err"] = str(e)[:200]
    o["maps"] = maps[:10]
    if not maps:
        for cand in ("/sitemap.xml", "/sitemap_index.xml"):
            try:
                r = pf.get(fbase + cand)
                if r.status_code == 200 and "<loc>" in r.text[:5000]:
                    maps = [fbase + cand]; o["maps_guess"] = cand; break
            except Exception as e:
                o.setdefault("maps_guess_err", []).append(cand + ": " + str(e)[:120])
    urls = []
    if maps:
        try:
            us = pf._sm_walk(maps[:6], fin.netloc, "/", max_maps=25, budget=150)
            urls = list(us)
            o["sm_n"], o["sm_partial"] = len(urls), bool(getattr(us, "partial", False))
            pat = collections.Counter(re.sub(r"\d{3,}", "#", urllib.parse.urlsplit(u).path.rsplit("/", 1)[0] if u.count("/") > 3 else urllib.parse.urlsplit(u).path)[:60] for u in urls)
            o["sm_pat"] = pat.most_common(12)
            o["sm_sample"] = urls[:3] + urls[len(urls) // 2:len(urls) // 2 + 3]
        except Exception as e:
            o["sm_err"] = type(e).__name__ + ": " + str(e)[:200]
    # 3) ERP 품번이 사이트맵 주소에 있는지(암호화로만)
    if urls and codes:
        nk_urls = [NK(u) for u in urls]
        big = "\n".join(nk_urls)
        hit = [c for c in codes if NK(c) and NK(c) in big]
        o["erp_in_sm"] = len(hit)
        mdl = sorted({re.split(r"[-_]", c)[0] for c in codes})
        o["erp_model_in_sm"] = sum(1 for m in mdl if NK(m) and NK(m) in big)
        o["erp_models"] = len(mdl)
        o["erp_hit_codes"] = hit[:40]
        o["pub_in_sm"] = sum(1 for c in pub_codes if NK(c) in big)
    # 4) 상품 페이지 몇 개(사이트맵 상품 주소 — 주소 꼴이 상품 같은 것만)
    prod_urls = [u for u in urls if re.search(r"/(?:product|products|goods|p|item|pd)/|goodsNo=|prdtNo=|product_no=|\.html$", u, re.I)]
    o["prod_url_n"] = len(prod_urls)
    if codes and prod_urls:
        nk_set = {NK(c): c for c in codes}
        pick = [u for u in prod_urls if any(k in NK(u) for k in nk_set)][:3]
    else:
        pick = []
    pick = (pick + prod_urls[:2] + prod_urls[len(prod_urls) // 2:len(prod_urls) // 2 + 1])[:5]
    for u in pick:
        try:
            r = pf.get(u)
            o.setdefault("pages", []).append({"u": u if not codes or not any(NK(c) in NK(u) for c in codes) else "(ERP 품번 주소)", "st": r.status_code,
                                              "info": prod_info(r.text, [NK(c) for c in codes])})
        except Exception as e:
            o.setdefault("pages", []).append({"u": "(주소)", "err": str(e)[:200]})
    # 5) 검색 주소(첫 화면 form action이 robots.txt 허용일 때만 · 공개 품번 하나)
    fh = (o["new"].get("front_hints") or {})
    for act in fh.get("forms") or []:
        if not re.search(r"search|srch|find", act, re.I) or not pub_codes:
            continue
        su = urllib.parse.urljoin(fbase + "/", act)
        for qn in ("q", "keyword", "query", "searchWord", "kwd"):
            u = su + ("&" if "?" in su else "?") + f"{qn}={urllib.parse.quote(pub_codes[0])}"
            ok, why = pf.robots_ok(u)
            if not ok:
                o.setdefault("search", []).append({"form": act, "qn": qn, "robots": False}); continue
            try:
                r = pf.get(u)
                o.setdefault("search", []).append({"form": act, "qn": qn, "st": r.status_code, "len": len(r.text), "has_code": NK(pub_codes[0]) in NK(r.text),
                                                   "won": re.findall(r"[\d,]{5,9}\s*원", re.sub(r"<[^>]+>", " ", r.text))[:5]})
            except Exception as e:
                o.setdefault("search", []).append({"form": act, "qn": qn, "err": str(e)[:160]})
            break
        break
    return o


def r29_sellers():
    """29CM 뉴발란스 — 받아 둔 공개 상품 페이지(prices.json) 몇 개의 판매자 정보 칸 상호명"""
    P = json.load(open("docs/prices.json"))
    us = [((it.get("m") or {}).get("KR") or {}).get("url") for it in P.get("items") or [] if it.get("brand") == "뉴발란스"]
    us = [u for u in us if u and "29cm.co.kr" in u][:4]
    out = []
    for u in us:
        try:
            h = pf.get(u).text
            sm = re.search(r'<td[^>]*data-stn-id="[^"]*_상호명"[^>]*>\s*([^<]{1,60}?)\s*<', h)
            out.append({"u": u, "seller": sm.group(1) if sm else None})
        except Exception as e:
            out.append({"u": u, "err": str(e)[:160]})
    return out


def main():
    t0 = time.time()
    res = {"task": TASK, "cands": CANDS}
    raw = erp_list()
    res["erp_ok"] = raw is not None
    P = json.load(open("docs/prices.json"))
    pubc = collections.defaultdict(list)
    for it in P.get("items") or []:
        if it.get("brand") in ERP_B.values():
            pubc[it["brand"]].append(it.get("code"))
    for key, bases in CANDS.items():
        if TASK not in ("all", key):
            continue
        b = ERP_B[key]
        codes = sorted({str(it.get("code") or "").strip().upper() for it in raw or [] if isinstance(it, dict)
                        and pf._SKU_AL.get(pf._SKU_KEY(str(it.get("brand") or ""))) == b and str(it.get("status") or "").lower() != "planned"})
        res.setdefault(key, {})["n_erp_sell"] = len(codes)
        for base in bases:
            try:
                res[key][base] = run_host(base.rstrip("/"), codes, [c for c in pubc[b] if c][:5])
            except Exception as e:
                res[key][base] = {"err": traceback.format_exc()[-800:]}
    if TASK in ("all", "nb"):
        res["r29_nb"] = r29_sellers()
    res["secs"] = round(time.time() - t0)
    print(f"끝 · {res['secs']}초")
    enc_out(res)


if __name__ == "__main__":
    main()
