# 임시 시험(병합 안 함 · PR 전에 지움): 국내 공식 판매처 확인 — 29CM 브랜드관 판매자 정보·국내 도메인 회사 정보(공개 페이지)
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
import hashlib, socket


def nz(s):
    return re.sub(r"[^0-9a-z]", "", str(s or "").lower())


# ---------- 24차: 국내 공식 판매처 확인(브랜드 이름은 해시로만 — 결과는 암호화) ----------
H24 = set(["0035afe0c743149b", "01fb3ba7c2521145", "02888f1c47ac0694", "05b571d41fa561c8", "06fd1a1c103ea337", "0ac5d36cfa5b598c", "0b8d15cdc6d16340", "0be67e303cdab82b", "11bc0c3166062b47", "12add55c61881a00", "17bf4fdd633fb3d8", "18d3932844ba1926", "1b5f089cf5fffbf4", "1f6b81c6b432be30", "207606b153dce4a8", "3dd256e397f11409", "5223453485487008", "567c6ec6fbae0b08", "5b182e2f5a6d974f", "5bb6a94c4b171856", "5c3e2ebd4e961ade", "5dc5916efd517ede", "60a36c88c94eff4c", "62d53d6bed2dec7f", "63d144a57698b28a", "68d2a63b9a3f2ffa", "6e08f3aae3eeef60", "6e093f538a5bf5c3", "7804713448940b97", "7ef3a404ad198cca", "81c9525a97adf3d1", "84423c2732b4c74b", "92b37107d8245a95", "951e50d19cdb0937", "9dd5f2c4266aafbc", "a08ddedcaa6a9c82", "a3c6598eb32f1244", "a426c2f6c26f79d1", "a65c964d368964b7", "af096e6881394187", "af645a691d3bc667", "afabcec23b0da7b7", "c862e543c7749998", "d271f57219c86484", "dae1aa3503b9afd9", "db417b2f66815450", "dc0b774341ae1586", "df94fb406060e18b", "e33764e10091df21", "efbec9a0040f9053", "f7b1b4033563b0e9"])
NOTICE = re.compile(r'<td[^>]*data-stn-id="([^"]*)"[^>]*>\s*([^<]{1,200}?)\s*<')
KEYS = {}


def r29q(q):
    time.sleep(3)
    t, u, st = T(pf.R29_SEARCH.format(urllib.parse.quote(q)))
    try:
        d = json.loads(t) if t else {}
    except Exception:
        d = {}
    its = [it for it in (d.get("data") or []) if isinstance(it, dict)]
    if its and "k" not in KEYS:
        KEYS["k"] = sorted(its[0].keys())
    return st, its, (None if t else u)


def page_info(no):
    time.sleep(3)
    t, u, st = T(f"{pf.R29_WWW}/products/{no}")
    f = [(k.rsplit("_", 1)[-1], unescape(v).strip()) for k, v in NOTICE.findall(t or "")]
    keep = [(k, v) for k, v in f if re.search(r"상호|수입|제조|판매|대표|소재|보증|A/S|책임|전화|브랜드|원산|국", k)]
    ld = [n for n in pf._ld_nodes(t or "") if pf._types(n) & {"product", "productgroup"}]
    br = ld[0].get("brand") if ld else None
    return {"no": no, "st": st, "err": None if t else u, "nf": len(f), "f": keep[:25], "name": str(ld[0].get("name"))[:100] if ld else None,
            "brand": str(br.get("name") if isinstance(br, dict) else br)[:60] if ld else None}


def hall_ok(name, eng):
    a, b = nz(name), nz(eng)
    if not a or not b:
        return False
    return a == b or (len(a) >= 5 and a in b) or (len(b) >= 5 and b in a) or (len(a) >= 4 and b.startswith(a)) or (b.isdigit() and len(b) >= 2 and a.startswith(b))


def dom(name):
    w = [x for x in re.split(r"[^a-z0-9]+", name.lower()) if x]
    slugs = [s for s in dict.fromkeys(["".join(w), w[0] if w else "", "-".join(w) if len(w) > 1 else ""]) if len(s) >= 4]
    hosts = []
    for s in slugs:
        hosts += [f"www.{s}.co.kr", f"www.{s}korea.com", f"www.{s}korea.co.kr", f"www.{s}.kr", f"kr.{s}.com", f"{s}korea.com", f"{s}.co.kr"]
    out, n_http, seen_ip = [], 0, set()
    for h in dict.fromkeys(hosts):
        try:
            ips = sorted({a[4][0] for a in socket.getaddrinfo(h, 443)})
        except Exception:
            continue
        ent = {"h": h, "ip": ips[:2]}
        key = (h.replace("www.", ""), tuple(ips[:1]))
        if n_http >= 5 or key in seen_ip:
            out.append(ent); continue
        seen_ip.add(key); n_http += 1
        t, u, st = T(f"https://{h}/")
        ent.update({"st": st, "final": u, "len": len(t or ""), "title": sn(t, r"<title", 1, 160, 0), "site": sn(t, r'og:site_name', 1, 120, 10),
                    "co": sn(t, r"상호|사업자\s*등록\s*번호|대표자|회사명|통신판매업", 5, 220, 80), "cart": bool(re.search(r"장바구니|add.to.cart|/cart|basket", t or "", re.I)),
                    "krw": len(re.findall(r"\d{1,3}(?:,\d{3})+\s*원|₩\s*\d", t or "")), "plat": sorted(set(re.findall(r"cafe24|godomall|makeshop|shopify|imweb|sixshop|magento|salesforce|demandware", (t or "").lower())))[:5],
                    "has_name": nz(name) in nz((t or "")[:400000])})
        out.append(ent)
    return out


def p24():
    E = erp()
    B = E.get("brands") or {}
    tgt = [b for b in B if hashlib.sha256(b.encode()).hexdigest()[:16] in H24]
    R = {"n_tgt": len(tgt), "n_h": len(H24)}
    t_end = time.time() + 44 * 60
    for i, b in enumerate(tgt):
        if time.time() > t_end:
            R[b] = {"skip": "time"}; continue
        name, e = b.lstrip("?"), B[b]
        o = {"sell": e.get("sell"), "cov": e.get("cov"), "none": e.get("none"), "unc_n": len(e.get("unc") or [])}
        try:
            st, its, err = r29q(name)
            o["r29"] = {"st": st, "n": len(its), "err": err}
            halls = collections.Counter((str(it.get("frontBrandNameEng")), str(it.get("frontBrandNameKor") or it.get("frontBrandName") or ""), str(it.get("frontBrandNo"))) for it in its)
            o["halls"] = [(list(k), v) for k, v in halls.most_common(6)]
            mine = [k for k, _ in halls.most_common() if hall_ok(name, k[0])][:2]
            o["mine"] = [list(k) for k in mine]
            o["items"], o["pages"] = [], []
            for k in mine:
                hi = [it for it in its if str(it.get("frontBrandNo")) == k[2]]
                o["items"] += [(it.get("itemNo"), str(it.get("itemName"))[:80], it.get("consumerPrice"), it.get("sellPrice"), it.get("isSoldOut")) for it in hi[:5]]
                pick = sorted(hi, key=lambda it: bool(it.get("isSoldOut")))[:2]
                for it in pick:
                    if re.fullmatch(r"\d{1,12}", str(it.get("itemNo") or "")):
                        o["pages"].append(page_info(it["itemNo"]))
            if e.get("unc") and (mine or "?" in b):
                cs = []
                for c in (e["unc"][:: max(1, len(e["unc"]) // 3)])[:3]:
                    st2, its2, err2 = r29q(c)
                    tok = re.compile(r"(?<![0-9A-Z])" + re.escape(c.upper()) + r"(?![0-9A-Z])")
                    seg = re.split(r"[-./_ ]", c)[0]
                    cs.append({"c": c, "st": st2, "n": len(its2), "hit": [(it.get("frontBrandNameEng"), it.get("frontBrandNo"), it.get("itemNo"), str(it.get("itemName"))[:70],
                                                                         it.get("consumerPrice"), it.get("sellPrice"), bool(tok.search(str(it.get("itemName")).upper())),
                                                                         seg.upper() in str(it.get("itemName")).upper()) for it in its2 if hall_ok(name, it.get("frontBrandNameEng"))][:4]})
                o["codes"] = cs
        except Exception:
            o["r29_tb"] = traceback.format_exc()[-1200:]
        try:
            o["dom"] = dom(name)
        except Exception:
            o["dom_tb"] = traceback.format_exc()[-1200:]
        R[b] = o
        print(f"p24 {i + 1}/{len(tgt)}", flush=True)
    R["keys"] = KEYS.get("k")
    return R


res = {}
if TASK == "p24":
    try:
        res["p24"] = p24()
    except Exception:
        res["p24_tb"] = traceback.format_exc()[-2500:]
enc_out(res)
