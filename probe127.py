# 임시 시험(병합 안 함 · PR 전에 지움): 127차 — 컨버스 공식몰 검색 화면: 받아 둔 품번에도 '결과 없음' 표시가 뜨는 까닭(검색 결과 칸·숨김 표시·상품 고리) — 결과는 암호화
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
            if st == "sell" and len(unc[b]) < 400:
                unc[b].append(raw_c)
    return {"kc_ok": kc_ok, "tot": dict(tot), "srcs": dict(srcs), "by": {b: dict(v) for b, v in by.items()}, "unc": dict(unc)}




import io, contextlib, datetime


def jl(html, n=6):
    try:
        out = []
        for x in pf._ld_nodes(html):
            if "product" in pf._types(x):
                offs = x.get("offers")
                offs = offs if isinstance(offs, list) else [offs]
                out.append({"sku": x.get("sku"), "name": str(x.get("name"))[:80], "url": str(x.get("url") or x.get("@id"))[-80:],
                            "offers": [{k: o.get(k) for k in ("price", "priceCurrency", "availability")} | {"spec": str(o.get("priceSpecification"))[:200]} for o in offs if isinstance(o, dict)][:6]})
        return out[:n]
    except Exception as e:
        return f"jl err {e}"


def sheet(html, code):
    dec = json.JSONDecoder(); out = []
    for m in re.finditer(r'"productSheet"\s*:\s*', html):
        try:
            d, _ = dec.raw_decode(html, m.end())
        except ValueError:
            continue
        if isinstance(d, dict):
            szs = [((s or {}).get("price") or {}) for s in (d.get("sizes") or []) if isinstance(s, dict)]
            out.append({"code": d.get("code"), "exists": d.get("exists"), "n_sizes": len(d.get("sizes") or []),
                        "pairs": sorted({(str(p.get("current")), str(p.get("previous")), str(p.get("currency"))) for p in szs if isinstance(p, dict)})[:12],
                        "avail": collections.Counter(str((s or {}).get("available") if isinstance(s, dict) else "?") for s in (d.get("sizes") or [])).most_common(4)})
    return out[:4]


def tryf(fn, *a):
    try:
        r = fn(*a)
        return {"ok": str(r)[:600]}
    except Exception as e:
        return {"err": f"{type(e).__name__}: {str(e)[:300]}"}


def r29_dump(b, q):
    eng, bno, sellers = pf._r29c(b)
    kw = (pf.SKU_BRANDS[b].get("r29_q") or (lambda x: x))(q)
    try:
        d = pf._json(pf.get(pf.R29_SEARCH.format(urllib.parse.quote(kw))))
    except Exception as e:
        return {"err": str(e)[:200]}
    its = d.get("data") or []
    rows = [{k: it.get(k) for k in ("itemNo", "itemName", "frontBrandNameEng", "frontBrandNo", "consumerPrice", "lastSalePrice", "saleRate", "isSoldOut")} for it in its if isinstance(it, dict)]
    rows = [r for r in rows if str(r.get("frontBrandNameEng") or "").upper() == eng or q.upper()[:5] in str(r.get("itemName") or "").upper()]
    try:
        hit, single = pf._r29_search(b, q)
        hs = {"hit": len(hit), "single": len(single), "full": getattr(hit, "full", None), "near": getattr(hit, "near", None)}
    except Exception as e:
        hs = {"err": str(e)[:200]}
    return {"kw": kw, "n": len(its), "rows": rows[:25], "search": hs, "hall": [eng, bno, sellers]}


def art_dump(b, q):
    out = {}
    for ch, host, shop in pf.ART_CH:
        try:
            d = pf._json(pf.get(pf.ART_SEARCH.format(h=host, q=urllib.parse.quote(q), ch=ch)))
        except Exception as e:
            out[shop] = {"err": str(e)[:200]}; continue
        rows = d.get("SEARCH") if isinstance(d.get("SEARCH"), list) else []
        out[shop] = {"count": d.get("SEARCH_COUNT"), "grp": d.get("GROUP_COUNT_CHNNL_NO"),
                     "rows": [{k: x.get(k) for k in ("STYLE_INFO", "BRAND_EN_NAME", "NRMAL_AMT", "PRDT_DC_PRICE", "CHNNL_NO", "PRDT_NO", "PRDT_NAME")} for x in rows if isinstance(x, dict)][:20]}
    return out


def smk_dump(b, q):
    try:
        out, total, n = pf._smk_search(b, q)
        return {"total": total, "n": n, "brand": out[:15]}
    except Exception as e:
        return {"err": str(e)[:200]}


def deep(gaps):
    D = {}
    P = json.load(open("docs/prices.json"))
    base, rd = pf.CAFE24_SKU["컨버스"]
    cs = [str(it.get("code")) for it in P.get("items") or [] if it.get("kind") == "sku" and it.get("brand") == "컨버스" and ((it.get("m") or {}).get("KR") or {}).get("p")
          and not ((it.get("m") or {}).get("KR") or {}).get("shop")]
    for c in cs[:5] + gaps.get("컨버스", []):
        try:
            r = pf.get(f"{base}/product/search.html?keyword={urllib.parse.quote(c)}"); t = r.text
            m = pf.CAFE24_EMPTY.search(t)
            ls = list(dict.fromkeys(re.findall(r'href="(/product/[^"?#]+?/\d+/)(?:category/\d+/display/\d+/?)?"', t)))
            # 결과 없음 문구를 감싼 칸들(가장 가까운 앞쪽 class 3개)
            pre = t[max(0, (m.start() if m else 0) - 3000):(m.start() if m else 0)]
            cls = re.findall(r'class="([^"]*)"', pre)[-8:]
            # 검색 결과 칸(카페24 xans-search-result / prdList) 안의 상품 고리
            res_blk = re.search(r'xans-search-result[^>]*>(.*?)(?:xans-search-paging|</ul>\s*</div>\s*</div>)', t, re.S)
            in_res = sorted(set(re.findall(r'/product/[^"?#]+?/(\d+)/', res_blk.group(1)))) if res_blk else None
            pages = []
            for l_ in ls[:12]:
                try:
                    rr = pf.get(base + l_)
                    ok = tryf(rd, rr.text, c)
                    pages.append([l_[-40:], ok.get("ok", "")[:60] or ok.get("err", "")[:60]])
                except Exception as ex:
                    pages.append([l_[-40:], "ERR " + str(ex)[:60]])
                if any("품번이 다름" not in x[1] and not x[1].startswith("ERR") for x in pages):
                    break
            D[f"cv|{c}|{'ok' if c in cs else 'gap'}"] = {"empty": pf._cafe24_empty(r), "marker_ctx_cls": cls, "n_ls": len(ls), "in_res": in_res,
                                                        "res_blk": bool(res_blk), "res_cls": re.findall(r'class="(xans-element-[^"]*xans-search[^"]*)"', t)[:10], "pages": pages,
                                                        "count_txt": re.findall(r'(?:총|검색결과)\s*<[^>]*>\s*([\d,]+)\s*<', t)[:3] + re.findall(r'<strong[^>]*>\s*([\d,]+)\s*</strong>\s*개', t)[:3]}
        except Exception as ex:
            D[f"cv|{c}"] = {"err": str(ex)[:200]}
    return D


def main():
    t0 = time.time()
    raw, tok = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    key = hashlib.pbkdf2_hmac("sha256", tok.encode(), b"kr-none|v1", pf.KR_NONE_ITER, 32)
    P = json.load(open("docs/prices.json"))
    r = count(P, raw, key)
    W = pf._kr_wait_open(key, P.get("kr_wait")) or {}
    gaps, waited = collections.defaultdict(list), collections.Counter()
    for b_, cs in (r.get("unc") or {}).items():
        if "|" in b_ or b_.startswith("?"):
            continue
        for c in cs:
            hit = any(W.get(pf._kr_tag(key, f"wait|{b_}|{cc_}")) for cc_ in {c, pf._sku_norm(c)})
            if hit:
                waited[b_] += 1
            elif b_ not in ("메종키츠네", "멜리사"):
                gaps[b_].append(c)
    o = {"gaps": dict(gaps), "waited": dict(waited), "tot": r["tot"]}
    gm_all = [pf._sku_norm(str(it.get("code") or "")) for it in raw if isinstance(it, dict) and pf._SKU_AL.get(pf._SKU_KEY(str(it.get("brand") or ""))) == "젠틀몬스터"]
    o["gm_shape"] = {"n": len(gm_all), "old_rx_fail": [c for c in gm_all if not re.fullmatch(pf.SKU_BRANDS["젠틀몬스터"]["rx"], c)],
                     "new_rx_fail": [c for c in gm_all if not re.fullmatch(r"^[A-Z][A-Z0-9.]{1,15}(?:-[0-9A-Z]{1,4}){1,2}$", c)]}
    o["deep"] = deep(gaps)
    # SKU 단계 시험 목록 — 이 품번들의 국내 상태(파일 상품 kr_status · 꼬리표 kr_none)
    rawb = {}
    for it in raw:
        if isinstance(it, dict):
            b = pf._SKU_AL.get(pf._SKU_KEY(str(it.get("brand") or "")))
            if b:
                rawb.setdefault(b, str(it.get("brand")))
    test = [{"brand": rawb.get(b, b), "code": c, "status": "selling"} for b, cs in gaps.items() for c in cs if b in pf.SKU_BRANDS]
    o["secs"] = int(time.time() - t0); enc_out(o); return
    os.environ[pf.SKU_ENV_TEST] = json.dumps(test, ensure_ascii=False)
    TR = []
    def wrap(name):
        f0 = getattr(pf, name)
        def w(*a, **k):
            try:
                r_ = f0(*a, **k)
                if not a or a[0] in ("컨버스", "수부", "크록스", "r29", "art", "smk") or name in ("_retail_alive",):
                    TR.append([name, [str(x)[:60] for x in a[:4]], str(r_)[:300]])
                return r_
            except Exception as e:
                if not a or a[0] in ("컨버스", "수부", "크록스"):
                    TR.append([name, [str(x)[:60] for x in a[:4]], "EXC " + type(e).__name__ + ": " + str(e)[:200]])
                raise
        setattr(pf, name, w)
    for n_ in ("_off_alive", "_retail_alive", "_kr_retail", "_sku_fetch", "_sku_fetch_main", "_r29_fetch", "_art_fetch", "_smk_fetch"):
        wrap(n_)
    o["trace"] = TR
    rep_codes = collections.defaultdict(set)
    for p in pf.PRODUCTS:
        rep_codes[p["brand"]].add(pf._sku_norm(p["code"]))
    rep_items = [it for it in P.get("items") or [] if it.get("kind") != "sku"]
    now = datetime.datetime.now(pf.KST); today = now.date()
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            items, meta = pf.sku_stage(P, time.time(), today, today.isoformat(), rep_codes, rep_items)[:2]
        kn = meta.get("kr_none") or {}
        tags, d_ = set(kn.get("tags") or []), kn.get("d") or ""
        st = {}
        byc = {(it.get("brand"), pf._sku_norm(it.get("code"))): it for it in items}
        for b, cs in gaps.items():
            if b not in pf.SKU_BRANDS:
                continue
            for c in cs:
                cn = pf._sku_norm(c)
                it = byc.get((b, cn))
                q = pf.SKU_BRANDS[b]["q"](pf.SKU_BRANDS[b].get("norm", lambda x: x)(cn))
                mit = byc.get((b, q))
                st[f"{b}|{c}"] = {"tag": pf._kr_tag(key, f"{d_}|{cn}") in tags, "item": bool(it), "kr_status": (it or {}).get("kr_status"),
                                  "kr": ((it or {}).get("m") or {}).get("KR"), "model_item": bool(mit), "model_kr": ((mit or {}).get("m") or {}).get("KR"), "model_st": (mit or {}).get("kr_status")}
        o["stage"] = st
    except Exception:
        o["stage_err"] = traceback.format_exc()[-1500:]
    lg = buf.getvalue().splitlines()
    o["log"] = [l[:400] for l in lg if any(x in l for x in ("SKU", "KR", "한국", "모델", "없음", "못", "보류", "실패", "오류"))][-300:]
    o["secs"] = int(time.time() - t0)
    enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
