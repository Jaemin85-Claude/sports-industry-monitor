# 임시 시험(병합 안 함 · PR 전에 지움): 38차 — 스포츠 브랜드 국내 빈칸 품번별 판매처 진단(결과는 암호화)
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
import hashlib
H = lambda b: hashlib.sha256(b.encode()).hexdigest()[:16]
KEY = lambda s: re.sub(r"[^0-9A-Z]", "", str(s or "").upper())
RET = ("뉴발란스", "아디다스", "어그", "반스", "언더아머", "노스페이스", "수부", "브룩스", "미즈노", "알레시", "아식스")
OFF = ("컨버스", "락포트", "캠퍼", "팀버랜드", "크록스", "리바이스")
LIM = int(os.environ.get("P38_LIM", "60"))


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


def r29_raw(q):
    try:
        d = pf._json(pf.get(pf.R29_SEARCH.format(urllib.parse.quote(q))))
    except Exception as e:
        return {"err": f"{type(e).__name__}: {str(e)[:100]}"}
    its = d.get("data") if isinstance(d.get("data"), list) else []
    tk = KEY(q)
    m = re.split(r"[-.\s]", q.upper())[0]
    hit = [it for it in its if isinstance(it, dict) and (tk in KEY(it.get("itemName")) or (len(m) >= 4 and KEY(m) in KEY(it.get("itemName"))))]
    return {"n": len(its), "hit": [{"b": it.get("frontBrandNameEng"), "bno": it.get("frontBrandNo"), "cp": it.get("consumerPrice"), "nm": str(it.get("itemName"))[:80]} for it in hit[:5]]}


def art_raw(q):
    res = []
    for ch, host, shop in pf.ART_CH:
        try:
            d = pf._json(pf.get(pf.ART_SEARCH.format(h=host, q=urllib.parse.quote(q), ch=ch)))
        except Exception as e:
            res.append({"ch": shop, "err": f"{type(e).__name__}: {str(e)[:100]}"}); continue
        rows = d.get("SEARCH") if isinstance(d.get("SEARCH"), list) else []
        tk = KEY(q); m = KEY(re.split(r"[-.\s]", q.upper())[0])
        res.append({"ch": shop, "n": len(rows), "cnt": d.get("SEARCH_COUNT"), "grp": d.get("GROUP_COUNT_CHNNL_NO"),
                    "rows": [{k: str(r.get(k))[:50] for k in ("STYLE_INFO", "BRAND_EN_NAME", "PRDT_NAME", "NRMAL_AMT", "PRDT_DC_PRICE", "CHNNL_NO")}
                             for r in rows if isinstance(r, dict) and (tk in KEY(r.get("STYLE_INFO")) or (len(m) >= 4 and KEY(r.get("STYLE_INFO")).startswith(m)) or tk in KEY(r.get("PRDT_NAME")))][:5]})
        if not (isinstance(d.get("GROUP_COUNT_CHNNL_NO"), dict) and pf.num(d["GROUP_COUNT_CHNNL_NO"].get("10001"))):
            break
    return res


def smk_raw(q):
    try:
        t = pf.get(pf.SMK_SEARCH.format(q=urllib.parse.quote(q))).text
    except Exception as e:
        return {"err": f"{type(e).__name__}: {str(e)[:100]}"}
    m = re.search(r'search_rec_cnt"[^>]*>\s*([\d,]+)', t)
    cards = pf._SMK_CARD.findall(t)
    o = {"total": m.group(1) if m else None, "noresult": "검색 결과가 없습니다" in t, "cards": [[a, unescape(b_), unescape(c_)[:60]] for a, b_, c_ in cards[:6]], "pages": []}
    for pc, br, nm in cards[:3]:
        try:
            tt = pf.get(pf.SMK_PAGE.format(n=pc)).text
            code, brd, name, hid = pf._smk_head(tt)
            o["pages"].append({"pc": pc, "code": code, "brand": brd, "name": name[:60], "tag": hid.get("TagPrice"), "sale": hid.get("SalePrice")})
        except Exception as e:
            o["pages"].append({"pc": pc, "err": f"{type(e).__name__}: {str(e)[:100]}"})
    return o


def summ(got, none):
    vals = {k: [v[0], (v[1] or {}).get("shop"), v[5]] for k, v in got.items() if not k.startswith("__")}
    return {"vals": vals, "keys": sorted(k for k in got if k.startswith("__")), "none": none}


def p38():
    E = erp()
    if E.get("err"):
        return {"err": E["err"]}
    setup()
    B = E.get("brands") or {}
    out = {"gap": {b: {k: e.get(k) for k in ("sell", "cov", "none", "krst", "shapes")} | {"n_unc": len(e.get("unc") or [])} for b, e in B.items() if not b.startswith("?")}, "d": {}}
    t0 = time.time()
    lst = RET if TASK == "p38a" else OFF
    for b in lst:
        e = B.get(b) or {}
        unc = e.get("unc") or []
        h = pf.SKU_BRANDS.get(b) or {}
        rx = h.get("rx")
        bad = [c for c in unc if rx and not re.match(rx, c)]
        o = {"n_unc": len(unc), "n_bad": len(bad), "bad": bad[:60], "r": []}
        for c in [c for c in unc if not rx or re.match(rx, c)][:LIM]:
            if time.time() - t0 > 44 * 60:
                out["cut"] = b; break
            cn = h["norm"](c) if h.get("norm") else c
            q = h["q"](cn)
            r = {"c": c, "q": q}
            if TASK == "p38a":
                try:
                    got, none = pf._sku_fetch(b, "KR", q, [c], None)
                    r.update(summ(got, none))
                except Exception as ex:
                    r["ex"] = f"{type(ex).__name__}: {str(ex)[:140]}"
                done = bool(r.get("vals")) or "__rnone__" in (r.get("keys") or [])
            else:
                done = False
            if not done:
                r["raw"] = {"r29": r29_raw(q), "art": art_raw(q), "smk": smk_raw(q)}
            o["r"].append(r)
        out["d"][b] = o
        print(f"p38 {H(b)[:6]} {len(o['r'])}", flush=True)
    out["alive"] = dict(pf._RETAIL_ALIVE); out["seen"] = dict(pf._RETAIL_SEEN)
    return out


res = {}
try:
    res[TASK] = p38() if TASK in ("p38a", "p38b") else {"err": "task?"}
except Exception:
    res[TASK + "_tb"] = traceback.format_exc()[-2500:]
enc_out(res)
