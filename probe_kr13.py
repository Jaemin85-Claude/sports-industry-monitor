# 임시 시험(병합 안 함 · PR 전에 지움): 44차 — 읽는 브랜드 국내 빈칸 품번별 진단 · 지난 시즌 확인(결과는 암호화)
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
import hashlib, gzip
H = lambda b: hashlib.sha256(b.encode()).hexdigest()[:16]
KEY = lambda s: re.sub(r"[^0-9A-Z]", "", str(s or "").upper())
RET = ("뉴발란스", "아디다스", "언더아머", "어그", "반스", "노스페이스", "아식스", "알레시", "미즈노")
OFF = ("리바이스", "캠퍼", "팀버랜드", "젠틀몬스터", "크록스", "컨버스", "팔로마울", "아크테릭스", "락포트")
LIM = int(os.environ.get("P44_LIM", "40"))


def setup():
    for h_ in set(pf.SKU_KR_HOSTS) | set(pf.R29_HOSTS) | set(pf.ART_HOSTS) | {pf.SMK_HOST}:
        pf.HOST_GAP[h_] = max(pf.HOST_GAP.get(h_, 0), pf.KR_GAP)
    P = json.load(open("docs/prices.json"))
    pf._RETAIL_SEEN.clear(); pf._RETAIL_ALIVE.clear(); pf._RETAIL_CANARY.clear()
    for it_ in P.get("items") or []:
        if it_.get("kind") != "sku":
            continue
        o_ = (it_.get("m") or {}).get("KR") or {}
        src_ = "r29" if o_.get("shop") == "29cm" else "art" if pf.SHOP_FAM.get(o_.get("shop")) == "a-rt" else "smk" if o_.get("shop") == "shoemarker" else None
        if src_ and o_.get("p") and not o_.get("stale_since") and it_.get("brand") in pf.SKU_BRANDS and it_.get("code"):
            pf._RETAIL_CANARY.setdefault(src_, []).append((o_.get("lvl") == "model", it_["brand"], str(it_["code"])))
    for src_, v_ in list(pf._RETAIL_CANARY.items()):
        pf._RETAIL_CANARY[src_] = [(b_, pf.SKU_BRANDS[b_]["q"](c_)) for _m, b_, c_ in sorted(v_)]
    return P


def summ(got, none):
    return {"vals": {k: [v[0], (v[1] or {}).get("shop"), v[5]] for k, v in got.items() if not k.startswith("__")},
            "keys": sorted(k for k in got if k.startswith("__")), "none": none}


def r29_raw(q):
    try:
        d = pf._json(pf.get(pf.R29_SEARCH.format(urllib.parse.quote(q))))
    except Exception as e:
        return {"err": f"{type(e).__name__}: {str(e)[:100]}"}
    its = d.get("data") if isinstance(d.get("data"), list) else []
    tk = KEY(q); m = KEY(re.split(r"[-.\s]", q.upper())[0])
    hit = [it for it in its if isinstance(it, dict) and (tk in KEY(it.get("itemName")) or (len(m) >= 4 and m in KEY(it.get("itemName"))))]
    return {"n": len(its), "hit": [{"b": it.get("frontBrandNameEng"), "bno": it.get("frontBrandNo"), "cp": it.get("consumerPrice"), "nm": str(it.get("itemName"))[:80]} for it in hit[:4]]}


def art_raw(q):
    res = []
    for ch, host, shop in pf.ART_CH:
        try:
            d = pf._json(pf.get(pf.ART_SEARCH.format(h=host, q=urllib.parse.quote(q), ch=ch)))
        except Exception as e:
            res.append({"ch": shop, "err": f"{type(e).__name__}: {str(e)[:100]}"}); continue
        rows = d.get("SEARCH") if isinstance(d.get("SEARCH"), list) else []
        tk = KEY(q); m = KEY(re.split(r"[-.\s]", q.upper())[0])
        res.append({"ch": shop, "n": len(rows), "cnt": d.get("SEARCH_COUNT"),
                    "rows": [{k: str(r.get(k))[:40] for k in ("STYLE_INFO", "BRAND_EN_NAME", "NRMAL_AMT", "PRDT_DC_PRICE")}
                             for r in rows if isinstance(r, dict) and (tk in KEY(r.get("STYLE_INFO")) or (len(m) >= 4 and KEY(r.get("STYLE_INFO")).startswith(m)))][:4]})
        if not (isinstance(d.get("GROUP_COUNT_CHNNL_NO"), dict) and pf.num(d["GROUP_COUNT_CHNNL_NO"].get("10001"))):
            break
    return res


def smk_raw(q):
    try:
        t = pf.get(pf.SMK_SEARCH.format(q=urllib.parse.quote(q))).text
    except Exception as e:
        return {"err": f"{type(e).__name__}: {str(e)[:100]}"}
    cards = pf._SMK_CARD.findall(t)
    o = {"cards": [[a, unescape(b_), unescape(c_)[:40]] for a, b_, c_ in cards[:4]], "pages": []}
    for pc, br, nm in cards[:3]:
        try:
            code, brd, name, hid = pf._smk_head(pf.get(pf.SMK_PAGE.format(n=pc)).text)
            o["pages"].append([code, brd, hid.get("TagPrice"), hid.get("SalePrice")])
        except Exception as e:
            o["pages"].append([pc, type(e).__name__])
    return o


def diag(lst, B, t_end, raw=True):
    out = {}
    for b in lst:
        e = B.get(b) or {}
        unc = e.get("unc") or []
        h = pf.SKU_BRANDS.get(b) or {}
        rx = h.get("rx")
        o = {"sell": e.get("sell"), "cov": e.get("cov"), "none": e.get("none"), "n_unc": len(unc), "shapes": e.get("shapes"),
             "bad": [c for c in unc if rx and not re.match(rx, h["norm"](c) if h.get("norm") else c)][:40], "r": []}
        ok = [c for c in unc if not rx or re.match(rx, h["norm"](c) if h.get("norm") else c)][:LIM]
        idx = None
        if h.get("idx"):
            try:
                want = {h["q"](h["norm"](c) if h.get("norm") else c) for c in ok}
                idx = pf._sku_index(b, "KR", want, time.time() + 240)
                o["idx"] = {"n": len(idx), "partial": bool(getattr(idx, "partial", False))}
            except Exception as ex:
                o["idx"] = {"err": f"{type(ex).__name__}: {str(ex)[:120]}"}
        for c in ok:
            if time.time() > t_end:
                o["cut"] = True; break
            cn = h["norm"](c) if h.get("norm") else c
            q = h["q"](cn)
            r = {"c": c, "q": q}
            if idx is not None:
                try:
                    r["in_idx"] = bool(idx.get(q)) if hasattr(idx, "get") else None
                except Exception:
                    r["in_idx"] = None
            try:
                r.update(summ(*pf._sku_fetch(b, "KR", q, [c], idx)))
            except Exception as ex:
                r["ex"] = f"{type(ex).__name__}: {str(ex)[:160]}"
            done = bool(r.get("vals")) or "__rnone__" in (r.get("keys") or []) or r.get("none") is True
            if raw and not done and b in RET:
                r["raw"] = {"r29": r29_raw(q), "art": art_raw(q), "smk": smk_raw(q)}
            if b == "팀버랜드" and not r.get("vals"):
                t, fu, st = T(f"https://www.timberland.co.kr/product/{c}")
                r["page"] = {"st": st, "final": str(fu)[-60:], "len": len(t or ""),
                             "state": sn(re.sub(r"<[^>]+>", " ", t or ""), r"판매\s*종료|품절|일시\s*품절|SOLD\s*OUT|재입고", 3, 60, 20),
                             "style": re.findall(r'data-model="([^"]+)"', t or "")[:3], "price": re.findall(r'data-price="([^"]*)"', t or "")[:3]}
            o["r"].append(r)
        out[b] = o
        print(f"diag {H(b)[:6]} {len(o['r'])}", flush=True)
    return out


def body(u, cap=6000000):
    r = pf.get(u)
    c = r.content
    if c[:2] == b"\x1f\x8b":
        try:
            c = gzip.decompress(c)
        except Exception:
            pass
    return c.decode("utf-8", "replace")[:cap]


def past(B, t_end):
    out = {}
    # 가니 — 세계 사이트맵 색인
    e = B.get("가니") or {}
    unc = e.get("unc") or []
    try:
        ix = pf._ganni_index(time.time() + 200)
        sty = lambda c: pf.SKU_BRANDS["가니"]["q"](c)
        out["가니"] = {"n_unc": len(unc), "idx": len(ix), "partial": bool(getattr(ix, "partial", False)),
                      "in_world": sum(1 for c in unc if ix.get(sty(c))), "not_world": [c for c in unc if not ix.get(sty(c))][:80]}
    except Exception as ex:
        out["가니"] = {"err": f"{type(ex).__name__}: {str(ex)[:150]}"}
    print("past ganni", flush=True)
    # 메종키츠네 — 다른 나라 사이트맵
    e = B.get("메종키츠네") or {}
    unc = e.get("unc") or []
    o = {"n_unc": len(unc), "maps": []}
    try:
        rb = body(f"https://{pf.MK_HOST}/robots.txt")
        o["robots_maps"] = [l.split(":", 1)[1].strip() for l in rb.splitlines() if l.lower().startswith("sitemap:")][:30]
    except Exception as ex:
        o["robots_err"] = f"{type(ex).__name__}"
    cand = [u for u in o.get("robots_maps", []) if re.search(r"(?i)us_en|fr_fr|eu_en|gb_en|jp_ja|en_index", u) and "kr_" not in u][:3] or \
           [f"https://{pf.MK_HOST}/media/sitemap/sitemap_{x}_index.xml" for x in ("us_en", "eu_en", "fr_fr")]
    names = set()
    for u in cand:
        if time.time() > t_end:
            break
        try:
            t0 = body(u)
            kids = [unescape(k) for k in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", t0) if "product" in k.rsplit("/", 1)[-1]][:3]
            got = 0
            for k in kids:
                tx = body(k)
                for im in re.findall(r"<image:loc>\s*([^<\s]+)\s*</image:loc>", tx):
                    names.add(im.rsplit("/", 1)[-1].lower())
                for lc in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", tx):
                    names.add(lc.rsplit("/", 1)[-1].lower())
                got += 1
            o["maps"].append([u[-50:], len(kids), got])
        except Exception as ex:
            o["maps"].append([u[-50:], f"{type(ex).__name__}: {str(ex)[:80]}"])
    blob = " ".join(names)
    def mk_sty(c):
        return re.sub(r"[^a-z0-9]", "", c.split("-")[0].lower())
    blobk = re.sub(r"[^a-z0-9]", "", blob)
    o["n_names"] = len(names)
    o["style_glob"] = sum(1 for c in unc if mk_sty(c) and mk_sty(c) in blobk)
    o["full_glob"] = sum(1 for c in unc if re.sub(r"[^a-z0-9]", "", c.lower()) in blobk)
    o["not_glob"] = [c for c in unc if mk_sty(c) not in blobk][:80]
    try:
        kx = pf._mk_index(time.time() + 200)
        o["kr_idx"] = len(kx); o["kr_partial"] = bool(getattr(kx, "partial", False))
        o["style_kr"] = sum(1 for c in unc if kx.get(pf.SKU_BRANDS["메종키츠네"]["q"](c)))
    except Exception as ex:
        o["kr_err"] = f"{type(ex).__name__}: {str(ex)[:120]}"
    out["메종키츠네"] = o
    print("past mk", flush=True)
    # 캠퍼 — 다른 나라 사이트맵
    e = B.get("캠퍼") or {}
    unc = e.get("unc") or []
    o = {"n_unc": len(unc), "unc": unc[:20]}
    for loc in ("en_US", "en_GB", "es_ES"):
        if time.time() > t_end:
            break
        try:
            tx = body(f"{pf.CAMPER_KR}/{loc}/products.xml")
            locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", tx)
            codes = {m.group(1) for u in locs for m in [pf.CAMPER_CODE.search(urllib.parse.urlsplit(unescape(u)).path)] if m}
            o[loc] = {"n": len(codes), "end": "</urlset>" in tx[-2000:], "in": sum(1 for c in unc if c in codes), "mod_in": sum(1 for c in unc if any(x.startswith(c.split("-")[0]) for x in codes))}
        except Exception as ex:
            o[loc] = {"err": f"{type(ex).__name__}: {str(ex)[:100]}"}
    try:
        kx = pf._camper_index(time.time() + 120)
        o["kr"] = {"n": len(kx), "partial": bool(getattr(kx, "partial", False)), "in": sum(1 for c in unc if kx.get(c)), "mod_in": sum(1 for c in unc if any(k.startswith(c.split("-")[0]) for k in kx))}
    except Exception as ex:
        o["kr"] = {"err": f"{type(ex).__name__}: {str(ex)[:100]}"}
    out["캠퍼"] = o
    print("past camper", flush=True)
    # 드래곤디퓨전 · 톰브라운 — 감시 브랜드(대표 상품만 읽음)
    for b in ("드래곤디퓨전", "톰브라운"):
        e = B.get(b) or {}
        out[b] = {"n_unc": len(e.get("unc") or []), "unc": (e.get("unc") or [])[:20], "shapes": e.get("shapes"), "sell": e.get("sell"), "cov": e.get("cov")}
    try:
        t, fu, st = T(pf.KOLON + "/Brands/DRAGON_DIFFUSION")
        tt = (t or "").replace('\\"', '"')
        dec = json.JSONDecoder()
        for mm in re.finditer(r'"productSearchCodes":\s*', tt):
            try:
                d, _ = dec.raw_decode(tt, mm.end())
            except ValueError:
                continue
            if isinstance(d, dict) and isinstance(d.get("results"), list):
                res = d["results"]
                out["드래곤디퓨전"]["kolon"] = {"total": (d.get("page") or {}).get("totalCount"),
                                           "names": [[str(r.get("code")), str(r.get("name"))[:80], str(r.get("color"))[:15], (r.get("price") or {}).get("wishPrice")] for r in res[:30]]}
                break
        out["드래곤디퓨전"]["kolon_lists"] = list(dict.fromkeys(re.findall(r'/Brands/DRAGON_DIFFUSION/List/\d+', t or "")))[:4]
    except Exception as ex:
        out["드래곤디퓨전"]["kolon_err"] = f"{type(ex).__name__}"
    try:
        dd = [p for p in pf.PRODUCTS if p["brand"] == "드래곤디퓨전"]
        out["드래곤디퓨전"]["rep"] = [[p["id"], p.get("code"), str(p.get("alt"))[:60], str((p.get("urls") or {}).get("KR"))[-60:]] for p in dd][:10]
        tb = [p for p in pf.PRODUCTS if p["brand"] == "톰브라운"]
        out["톰브라운"]["rep"] = [[p["id"], p.get("code"), str((p.get("urls") or {}).get("KR"))[-80:]] for p in tb][:4]
    except Exception as ex:
        out["rep_err"] = f"{type(ex).__name__}: {str(ex)[:100]}"
    return out


res = {}
try:
    E = erp()
    if E.get("err"):
        res["err"] = E["err"]
    else:
        B = dict(E.get("brands") or {})
        setup()
        t_end = time.time() + 46 * 60
        res[TASK] = diag(RET, B, t_end) if TASK == "p44a" else diag(OFF, B, t_end) if TASK == "p44b" else past(B, t_end) if TASK == "p44c" else {"err": "task?"}
except Exception:
    res[TASK + "_tb"] = traceback.format_exc()[-2500:]
enc_out(res)
