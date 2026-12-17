# 임시 시험(병합 안 함 · PR 전에 지움): 41차 — 국내 공식몰 상품 페이지 품번 칸·크록스 지비츠 정가 칸 진단(결과는 암호화)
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
D = lambda s: base64.b64decode(s).decode()
HF, PY, FJ = D("aHR0cHM6Ly93d3cuaHlkcm8tZmxhc2suY28ua3I="), D("aHR0cHM6Ly9weXJlbmV4LWZhc2hpb24ua3I="), D("aHR0cHM6Ly93d3cuZmphbGxyYXZlbi5jby5rcg==")
HHF, HPY, HFJ = "40cb218a7a84cb88", "474f8309e9821eed", "5dc5916efd517ede"
GAPH = set()


def gap(host):
    if host not in GAPH:
        pf.HOST_GAP[host] = max(pf.HOST_GAP.get(host, 0), pf.KR_GAP); GAPH.add(host)


def dump(u, rxs, unc):
    t, fu, st = T(u)
    if not t:
        return {"u": u[-80:], "err": fu}
    ld = [n for n in pf._ld_nodes(t) if pf._types(n) & {"product", "productgroup"}]
    o = {"u": u[-80:], "st": st, "final": str(fu)[-80:], "len": len(t),
         "ld": [{k: str(n.get(k))[:100] for k in ("name", "sku", "mpn", "productID", "model", "gtin13") if n.get(k)} | {"offers": str(n.get("offers"))[:300]} for n in ld[:2]],
         "meta": re.findall(r'<meta[^>]+(?:price|sku|product)[^>]*>', t)[:8]}
    for nm, rx in rxs.items():
        ms = list(re.finditer(rx, t))
        o[nm] = {"n": len(ms), "vals": list(dict.fromkeys(m.group(0) for m in ms))[:10], "ctx": [re.sub(r"\s+", " ", t[max(0, m.start() - 150): m.end() + 150]) for m in ms[:3]]}
    o["unc_hit"] = [c for c in unc if KEY(c) in KEY(t)][:5]
    return o


def p41a(B):
    out = {}
    gap(urllib.parse.urlsplit(HF).netloc); gap("hydro-flask.co.kr")
    unc = (B.get(HHF) or {}).get("unc") or []
    rx = {"erp": r"(?<![A-Z0-9])(?:HF)?(?:[A-Z]\d{2}[A-Z]{2,4}\d{3}|\d{2}-\d{2}-\d{4})(?![A-Z0-9])", "fld": r"상품코드|자체상품코드|모델명|모델번호|품번|제품코드|product_code|custom_product_code|model_name",
          "price": r"product_price|product_custom|소비자가|판매가|정가"}
    o = {"lists": {}, "pages": []}
    links = []
    for cn in ("24", "170", "157"):
        t, fu, st = T(HF + "/product/list.html?cate_no=" + cn)
        ls = list(dict.fromkeys(re.findall(r'href="(/product/[^"?#]+?/\d+/(?:category/\d+/display/\d+/)?)"', t or "")))
        ls2 = list(dict.fromkeys(re.findall(r'product_no=(\d+)', t or "")))
        o["lists"][cn] = {"st": st, "final": str(fu)[-60:], "n": len(ls), "ex": ls[:3], "pno": ls2[:6], "erp_hits": list(dict.fromkeys(re.findall(rx["erp"], t or "")))[:10]}
        links += ls
    links = list(dict.fromkeys(links))
    for l_ in links[:5]:
        o["pages"].append(dump(HF + l_, rx, unc))
    pno = [re.search(r"/(\d+)/", l_).group(1) for l_ in links[:2] if re.search(r"/(\d+)/", l_)]
    for n in pno[:1]:
        o["pages"].append(dump(HF + "/product/detail.html?product_no=" + n, rx, unc))
    o["unc_ex"] = unc[:5]
    out["hf"] = o
    print("p41a hf", flush=True)
    # 피레넥스
    gap(urllib.parse.urlsplit(PY).netloc)
    unc = (B.get(HPY) or {}).get("unc") or []
    rx = {"erp": r"(?<![A-Z0-9])H[A-Z]{2}\d{3}[A-Z](?:-\d{4}[A-Z])?(?![A-Z0-9])", "fld": r"상품코드|자체상품코드|모델명|품번|prod_code|product_code|\"code\"|sku",
          "member": r"회원공개|회원\s*전용|로그인\s*후|member_only|is_member"}
    o = {"pages": []}
    for n in (437, 443, 300, 200):
        o["pages"].append(dump(f"{PY}/shop_view/{n}", rx, unc))
    t, fu, st = T(PY + "/search?keyword=" + urllib.parse.quote(unc[0] if unc else "HMY026P"))
    o["search"] = {"st": st, "erp": list(dict.fromkeys(re.findall(rx["erp"], t or "")))[:10], "shop_view": list(dict.fromkeys(re.findall(r"/shop_view/\?idx=\d+|/shop_view/\d+", t or "")))[:10],
                   "cards": sn(t or "", r"shop-item|item-wrap|_item|prod_list", 3, 200, 20)}
    o["unc_ex"] = unc[:7]
    out["py"] = o
    print("p41a py", flush=True)
    # 피엘라벤
    gap(urllib.parse.urlsplit(FJ).netloc)
    unc = (B.get(HFJ) or {}).get("unc") or []
    rx = {"erp": r"(?<![0-9])\d{5}-\d{3}(?![0-9])", "erp2": r"(?<![0-9A-Z])F?\d{5}(?![0-9])", "fld": r"품번|모델|상품코드|스타일|STYLE|style_no|goods_code|prd_code", "price": r"정가|판매가|소비자가|price"}
    o = {"pages": [dump(f"{FJ}/app/product/detail/{n}/0", rx, unc) for n in (134531, 134508)]}
    t, fu, st = T(FJ + "/app/category/lists/007001002001")
    o["list"] = {"st": st, "len": len(t or ""), "erp": list(dict.fromkeys(re.findall(rx["erp"], t or "")))[:10], "det": list(dict.fromkeys(re.findall(r"/app/product/detail/\d+/\d+", t or "")))[:6],
                 "api": sn(t or "", r"/api/|axios|fetch\(", 4, 120, 40)}
    o["unc_ex"] = unc
    out["fj"] = o
    return out


def p41b(B):
    out = {}
    for host, cur in (("www.crocs.com", "USD"), ("www.crocs.co.uk", "GBP"), ("www.crocs.de", "EUR"), ("www.crocs.co.jp", "JPY"), ("www.crocs.co.kr", "KRW")):
        gap(host)
        for c in ("10008179", "10008182", "10006803"):
            t, fu, st = T(f"https://{host}/p/x/{c}.html")
            if not t:
                out[f"{host}|{c}"] = {"err": fu}; continue
            tt = t.replace('\\"', '"')
            ms = [tt[m.start(): m.start() + 600] for m in re.finditer(r'"product":\{"slugUrl":"[^"]*","id":"' + c + '"', tt)]
            ld = [{"sku": n.get("sku"), "offers": n.get("offers")} for n in pf._ld_nodes(t) if "product" in pf._types(n)]
            out[f"{host}|{c}"] = {"st": st, "final": str(fu)[-70:], "blocks": ms[:2], "n_blocks": len(ms), "ld": ld[:2],
                                  "other_ids": list(dict.fromkeys(re.findall(r'"product":\{"slugUrl":"[^"]*","id":"(\d+)"', tt)))[:6]}
    return out


res = {}
try:
    E = erp()
    if E.get("err"):
        res["err"] = E["err"]
    else:
        B = {}
        for b, e in (E.get("brands") or {}).items():
            B[H(b)] = e; B[b] = e
        res[TASK] = p41a(B) if TASK == "p41a" else p41b(B) if TASK == "p41b" else {"err": "task?"}
except Exception:
    res[TASK + "_tb"] = traceback.format_exc()[-2500:]
enc_out(res)
