# 임시 시험(병합 안 함 · PR 전에 지움): 123차 — 읽는 브랜드 남은 빈칸(7일 확인 대상 아닌 것) 품번별 깊은 진단 + SKU 단계 시험 목록의 국내 상태·꼬리표(결과는 암호화)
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
    stop = time.time() + 600
    # 캠퍼 · 젠틀몬스터 — 사이트맵 색인 + 페이지
    try:
        cix = pf._camper_index()
    except Exception as e:
        cix = None; D["camper_ix_err"] = str(e)[:200]
    for c in gaps.get("캠퍼", []):
        us = (cix or {}).get(c) or []
        e = {"in_ix": len(us), "partial": getattr(cix, "partial", None)}
        for u in us[:3]:
            try:
                r = pf.get(u); t = r.text
                e.setdefault("pages", []).append({"u": u[-90:], "final": str(r.url)[-90:], "len": len(t), "sheet": sheet(t, c), "jl": jl(t, 3), "read": tryf(pf.camper_price, t, c)})
            except Exception as ex:
                e.setdefault("pages", []).append({"u": u[-90:], "err": str(ex)[:200]})
        D[f"캠퍼|{c}"] = e
    try:
        gix = pf._gm_index(stop=time.time() + 150)
    except Exception as e:
        gix = None; D["gm_ix_err"] = str(e)[:200]
    for c in gaps.get("젠틀몬스터", []):
        k = re.sub(r"[^0-9A-Z]", "", c.upper())
        us = (gix or {}).get(k) or []
        e = {"in_ix": len(us), "partial": getattr(gix, "partial", None), "near": [x for x in (gix or {}) if x[:5] == k[:5]][:10]}
        for u in us[:3]:
            try:
                r = pf.get(u); t = r.text
                e.setdefault("pages", []).append({"u": u[-90:], "final": str(r.url)[-90:], "len": len(t), "jl": jl(t, 6), "read": tryf(pf.gm_price, t, u)})
            except Exception as ex:
                e.setdefault("pages", []).append({"u": u[-90:], "err": str(ex)[:200]})
        D[f"젠틀몬스터|{c}"] = e
    # 팀버랜드
    for c in gaps.get("팀버랜드", []):
        u = f"{pf.TIMBERLAND_KR}/product/{c}"
        try:
            r = pf.get(u); t = r.text
            vis = re.sub(r"<(script|style)\b.*?</\1\s*>", " ", t, flags=re.S | re.I)
            sc = re.search(r'<p\s+class="style-code"\s+data-model="([^"]+)"', t)
            seg = t[sc.end(): sc.end() + 2500] if sc else ""
            D[f"팀버랜드|{c}"] = {"final": str(r.url)[-90:], "len": len(t), "style": sc.group(1) if sc else None, "ended": bool(pf.TB_ENDED.search(vis)),
                                 "pairs": sorted({(a, b_) for a, b_ in pf.TB_RETAIL.findall(t)})[:10], "price_seg": re.sub(r"\s+", " ", seg[:700]),
                                 "soldout_words": [w for w in ("품절", "SOLD OUT", "일시품절", "재입고") if w in vis][:4], "read": tryf(pf.timberland_price, t, c), "jl": jl(t, 3)}
        except Exception as ex:
            D[f"팀버랜드|{c}"] = {"err": str(ex)[:200]}
    # 29CM · a-rt · 슈마커 플러스 검색
    for b in ("수부", "반스", "컨버스", "아크테릭스", "라코스테", "언더아머"):
        for c in gaps.get(b, []):
            q = pf.SKU_BRANDS[b]["q"](pf.SKU_BRANDS[b].get("norm", lambda x: x)(c))
            e = {"q": q}
            if pf.SKU_BRANDS[b].get("r29") or pf.SKU_BRANDS[b].get("r29_after") or pf.SKU_BRANDS[b].get("r29_fb"):
                e["r29"] = r29_dump(b, q)
            if pf.SKU_BRANDS[b].get("art"):
                e["art"] = art_dump(b, q)
            if pf.SKU_BRANDS[b].get("smk"):
                e["smk"] = smk_dump(b, q)
            D[f"{b}|{c}"] = e
    # 컨버스 · 크록스 · 아크테릭스 공식몰 길(그대로)
    for b in ("컨버스", "크록스", "아크테릭스", "반스", "수부"):
        for c in gaps.get(b, []):
            q = pf.SKU_BRANDS[b]["q"](pf.SKU_BRANDS[b].get("norm", lambda x: x)(c))
            D.setdefault(f"{b}|{c}", {})["main"] = tryf(pf._sku_fetch_main, b, "KR", q, [pf._sku_norm(c)], None)
    for c in gaps.get("크록스", []):
        q = pf._sku_model(c)
        try:
            r = pf.get(f"https://www.crocs.co.kr/p/x/{q}.html"); t = r.text
            D[f"크록스|{c}"]["page"] = {"final": str(r.url)[-90:], "len": len(t), "color_in": [m.start() for m in re.finditer(re.escape(c.split("-")[-1]), t)][:3],
                                        "read": tryf(lambda *a: pf.crocs_list(*a, color=c.split("-", 1)[1]), t, q, "KRW"),
                                        "variants": sorted(set(re.findall(rf'{pf._JQ}productId{pf._JQ}\s*:\s*{pf._JQ}({re.escape(q)}-[0-9A-Z]{{3}})', t, re.I)))[:30]}
        except Exception as ex:
            D[f"크록스|{c}"]["page"] = {"err": str(ex)[:200]}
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
    o["deep"] = deep(gaps)
    # SKU 단계 시험 목록 — 이 품번들의 국내 상태(파일 상품 kr_status · 꼬리표 kr_none)
    rawb = {}
    for it in raw:
        if isinstance(it, dict):
            b = pf._SKU_AL.get(pf._SKU_KEY(str(it.get("brand") or "")))
            if b:
                rawb.setdefault(b, str(it.get("brand")))
    test = [{"brand": rawb.get(b, b), "code": c, "status": "selling"} for b, cs in gaps.items() for c in cs]
    os.environ[pf.SKU_ENV_TEST] = json.dumps(test, ensure_ascii=False)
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
            for c in cs:
                cn = pf._sku_norm(c)
                it = byc.get((b, cn))
                q = pf.SKU_BRANDS[b]["q"](pf.SKU_BRANDS[b].get("norm", lambda x: x)(cn))
                mit = byc.get((b, q))
                st[f"{b}|{c}"] = {"tag": pf._kr_tag(key, f"{d_}|{cn}") in tags, "item": bool(it), "kr_status": (it or {}).get("kr_status"),
                                  "kr": ((it or {}).get("m") or {}).get("KR"), "model_item": bool(mit), "model_kr": ((mit or {}).get("m") or {}).get("KR")}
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
