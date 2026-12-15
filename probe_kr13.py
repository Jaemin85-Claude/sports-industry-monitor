# 임시 시험(병합 안 함 · PR 전에 지움): 34차 — 공식 총판 에스마켓·슈마커 본몰 검색·상품 페이지 정가 칸(공개 값 대조 · 빠진 품번 · 결과는 암호화)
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
RB = ("뉴발란스", "아디다스", "반스", "어그", "언더아머", "아식스", "호카", "노스페이스", "컨버스", "크록스", "나이키", "브룩스", "미즈노")


def ctx(t, rx, n=8, w=220, back=120):
    return [re.sub(r"\s+", " ", t[max(0, m.start() - back): m.end() + w]) for m in list(re.finditer(rx, t or "", re.I | re.S))[:n]]


def known():
    """공개 prices.json의 국내 판매처·공식몰 값(대조용) — 브랜드마다 몇 개"""
    P = json.load(open("docs/prices.json"))
    out = collections.defaultdict(list)
    for it in P.get("items") or []:
        kr = (it.get("m") or {}).get("KR") or {}
        if it.get("kind") == "sku" and kr.get("p") and it.get("brand") in RB and not kr.get("stale_since") and kr.get("lvl") != "model":
            if len(out[it["brand"]]) < 4:
                out[it["brand"]].append((it["code"], kr["p"], kr.get("shop") or "official"))
    return out


# ---------- 에스마켓(고도몰) ----------
SM = "https://www.smarket.co.kr"


def sm_search(q):
    t, u, st = T(f"{SM}/goods/goods_search.php?keyword={urllib.parse.quote(q)}")
    links = list(dict.fromkeys(re.findall(r"goods_view\.php\?goodsNo=(\d+)", t or "")))
    return {"st": st, "final": (u or "")[:120], "n": len(links), "links": links[:6],
            "cnt": ctx(t, r"검색결과|총\s*<[^>]*>?\s*\d+|개의 상품", 2, 80, 40),
            "names": [re.sub(r"\s+", " ", unescape(x))[:70] for x in re.findall(r'class="item_name"[^>]*>\s*([^<]{2,120})<', t or "")][:6]}, t


def sm_page(no):
    t, u, st = T(f"{SM}/goods/goods_view.php?goodsNo={no}")
    hid = {}
    for tag_ in re.findall(r"<input\b[^>]*>", t or ""):
        at = dict(re.findall(r'\b(name|value|type)="([^"]*)"', tag_))
        if at.get("name") in ("set_goods_fixedPrice", "set_goods_price", "goodsNo", "set_goods_mileage", "goodsDiscount", "set_goods_stock"):
            hid.setdefault(at["name"], at.get("value"))
    vis = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t or ""))
    ld = [n for n in pf._ld_nodes(t or "") if pf._types(n) & {"product", "productgroup"}]
    return {"no": no, "st": st, "hid": hid,
            "code_fields": ctx(vis, r"자체상품코드|모델명|품번|상품코드|스타일", 6, 70, 10),
            "brand": ctx(vis, r"브랜드", 2, 50, 5),
            "price_txt": ctx(vis, r"정가|판매가|소비자가|할인가|혜택가", 6, 50, 10),
            "seller": ctx(vis, r"상호명|판매자|수입자|수입원|제조자", 4, 60, 5),
            "ld": [{k: str(n.get(k))[:200] for k in ("name", "sku", "mpn", "offers", "brand") if n.get(k)} for n in ld[:1]],
            "meta": re.findall(r'(?:product:price:amount|og:price:amount|product:sale_price:amount)"\s+content="([^"]+)"', t or "")[:4]}


# ---------- 슈마커 본몰(ASP) ----------
SH = "https://www.shoemarker.co.kr"


def sh_probe():
    t, u, st = T(SH + "/")
    o = {"home": st, "forms": ctx(t, r"<form[^>]*topSearchForm.*?</form>", 1, 1500, 0),
         "searching_js": ctx(t, r"function\s+Searching\s*\(", 2, 1500, 0),
         "js_srcs": list(dict.fromkeys(re.findall(r'<script[^>]+src="([^"]+)"', t or "")))[:25]}
    # 검색 함수가 다른 스크립트 파일에 있으면 그 파일에서
    if not o["searching_js"]:
        for s_ in o["js_srcs"]:
            if not re.search(r"(?i)common|search|front|ui", s_):
                continue
            uu = s_ if s_.startswith("http") else SH + (s_ if s_.startswith("/") else "/" + s_)
            if urllib.parse.urlsplit(uu).netloc != urllib.parse.urlsplit(SH).netloc:
                continue
            time.sleep(2)
            tt, _, st2 = T(uu)
            hit = ctx(tt, r"function\s+Searching\s*\(|SearchProductList", 3, 1500, 50)
            if hit:
                o.setdefault("js_hits", []).append({"src": s_, "st": st2, "hit": hit}); break
    return o


def sh_search(q, variant):
    u0 = {"a": f"{SH}/ASP/Product/SearchProductList.asp?SearchWord={urllib.parse.quote(q)}",
          "b": f"{SH}/ASP/Product/SearchProductList.asp?SearchWord={urllib.parse.quote(q)}&SearchType=A",
          "c": f"{SH}/ASP/Product/SearchProductList.asp?Keyword={urllib.parse.quote(q)}"}[variant]
    t, u, st = T(u0)
    links = list(dict.fromkeys(re.findall(r"ProductDetail\.asp\?ProductCode=(\d+)", t or "")))
    return {"v": variant, "st": st, "n": len(links), "links": links[:6],
            "cnt": ctx(t, r"검색결과|검색 결과|건의|개의 상품|결과가 없습니다", 3, 80, 40),
            "ajax": ctx(t, r"\$\.ajax|url\s*:\s*['\"][^'\"]*(?:Search|Product)[^'\"]*['\"]|\.asp\?", 4, 200, 40)}, t


def sh_page(no):
    t, u, st = T(f"{SH}/ASP/Product/ProductDetail.asp?ProductCode={no}")
    vis = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t or ""))
    hid = {}
    for tag_ in re.findall(r"<input\b[^>]*>", t or ""):
        at = dict(re.findall(r'\b(name|value|type)="([^"]*)"', tag_))
        if at.get("type", "").lower() == "hidden" and re.search(r"(?i)price|code|brand|name", at.get("name", "")):
            hid.setdefault(at["name"], at.get("value", "")[:60])
    return {"no": no, "st": st, "hid": hid, "code_fields": ctx(vis, r"스타일|품번|상품코드|모델", 6, 70, 10),
            "price_txt": ctx(vis, r"정상가|판매가|소비자가|할인", 6, 50, 10), "seller": ctx(vis, r"수입|제조|판매자", 4, 60, 5)}


def p34():
    E = erp()
    B = E.get("brands") or {}
    K = known()
    out = {"sh": {}, "sm": {}, "known": {b: len(v) for b, v in K.items()}}
    try:
        out["sh"]["probe"] = sh_probe()
    except Exception as e:
        out["sh"]["probe_err"] = f"{type(e).__name__}: {str(e)[:120]}"
    t0 = time.time()
    for b in RB:
        e = B.get(b) or {}
        tests = [("known", c, p, shop) for c, p, shop in K.get(b, [])[:3]] + [("miss", c, None, None) for c in (e.get("unc") or [])[:6]]
        sm_r, sh_r = [], []
        for kind, c, p, shop in tests:
            if time.time() - t0 > 42 * 60:
                out["cut"] = b; break
            time.sleep(2)
            try:
                r, _t = sm_search(c)
                rec = {"k": kind, "c": c, "p": p, "shop": shop, **r, "pages": []}
                for no in r["links"][:2]:
                    time.sleep(2)
                    rec["pages"].append(sm_page(no))
            except Exception as ex:
                rec = {"k": kind, "c": c, "err": f"{type(ex).__name__}: {str(ex)[:100]}"}
            sm_r.append(rec)
            if kind == "known" or len(sh_r) < 4:
                for v in ("a", "b", "c") if (b == RB[0] and len(sh_r) < 2) else ("a",):
                    time.sleep(2)
                    try:
                        r2, _t2 = sh_search(c, v)
                        rec2 = {"k": kind, "c": c, "p": p, **r2, "pages": []}
                        for no in r2["links"][:1]:
                            time.sleep(2)
                            rec2["pages"].append(sh_page(no))
                    except Exception as ex:
                        rec2 = {"k": kind, "c": c, "v": v, "err": f"{type(ex).__name__}: {str(ex)[:100]}"}
                    sh_r.append(rec2)
        out["sm"][b] = sm_r
        out["sh"][b] = sh_r
        print(f"p34 {H(b)[:6]} sm{len(sm_r)} sh{len(sh_r)}", flush=True)
    return out


res = {}
try:
    res[TASK] = p34() if TASK == "p34" else {"err": "task?"}
except Exception:
    res[TASK + "_tb"] = traceback.format_exc()[-2500:]
enc_out(res)
