# 임시 시험(병합 안 함 · PR 전에 지움): 45차 — 아크테릭스 국내몰 색인 길·리바이스 목록 품번·캠퍼 사이즈 가격 진단(결과는 암호화)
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


def gap(h):
    pf.HOST_GAP[h] = max(pf.HOST_GAP.get(h, 0), pf.KR_GAP)


def arc(unc):
    gap("arcteryx.co.kr")
    o = {"unc": unc[:30]}
    models = sorted({re.split(r"-", c)[0] for c in unc})
    o["models"] = models
    for u in ("https://arcteryx.co.kr/robots.txt", "https://arcteryx.co.kr/sitemap.xml", "https://arcteryx.co.kr/sitemap_index.xml"):
        t, fu, st = T(u)
        o[u.rsplit("/", 1)[-1]] = {"st": st, "final": str(fu)[-60:], "len": len(t or ""), "head": (t or "")[:300], "locs": len(re.findall(r"<loc>", t or ""))}
    t, fu, st = T("https://arcteryx.co.kr/")
    lps = list(dict.fromkeys(re.findall(r'href="((?:https://arcteryx\.co\.kr)?/lp/[^"#?]+)"', t or "")))
    cats = list(dict.fromkeys(re.findall(r'href="((?:https://arcteryx\.co\.kr)?/(?:category|products/list|shop)[^"#]*)"', t or "")))[:10]
    o["home"] = {"st": st, "lps": lps[:30], "n_lps": len(lps), "cats": cats, "img_pairs": len(re.findall(r"products/(\d{5,7})/[A-Z0-9]*_?X0000(\d{4,6})", t or ""))}
    idx = collections.defaultdict(set)
    for m in re.finditer(r"products/(\d{5,7})/[A-Za-z0-9]*_?X0*(\d{3,6})", t or ""):
        idx[str(int(m.group(2)))].add(m.group(1))
    for l in lps[:25]:
        u = l if l.startswith("http") else "https://arcteryx.co.kr" + l
        tt, fu2, st2 = T(u)
        for m in re.finditer(r"products/(\d{5,7})/[A-Za-z0-9]*_?X0*(\d{3,6})", tt or ""):
            idx[str(int(m.group(2)))].add(m.group(1))
    for l in cats[:6]:
        u = l if l.startswith("http") else "https://arcteryx.co.kr" + l
        tt, fu2, st2 = T(u)
        o.setdefault("cat_pages", []).append([l[-50:], st2, len(tt or ""), len(re.findall(r"products/(\d{5,7})/", tt or "")), "__NEXT_DATA__" in (tt or "")])
        for m in re.finditer(r"products/(\d{5,7})/[A-Za-z0-9]*_?X0*(\d{3,6})", tt or ""):
            idx[str(int(m.group(2)))].add(m.group(1))
    o["idx_models"] = len(idx)
    o["hit"] = {m: sorted(idx.get(str(int(m)), []))[:3] for m in models if m.isdigit()}
    # 29CM 아크테릭스 브랜드관 — 한국 품번 꼴 예(이름 끝)
    try:
        d = pf._json(pf.get(pf.R29_SEARCH.format(urllib.parse.quote("아크테릭스"))))
        its = [it for it in (d.get("data") or []) if isinstance(it, dict)]
        o["r29_names"] = [str(it.get("itemName"))[-40:] for it in its[:20]]
        o["r29_codes"] = sorted({m for it in its for m in re.findall(r"[A-Z]{4,6}\d{4,6}", str(it.get("itemName")).upper())})[:40]
    except Exception as e:
        o["r29_err"] = f"{type(e).__name__}"
    return o


def levis(unc):
    base, pre, lim = pf.SHOP_KR["리바이스"]
    gap("levi.co.kr")
    o = {"unc": unc}
    try:
        ps = pf._shop_all(base + pre, pages=12, lim=lim, stop=time.time() + 300)
        o["n"] = len(ps); o["partial"] = bool(getattr(ps, "partial", False))
        un = []
        mapped = 0
        for p in ps:
            h = p.get("handle") or ""
            skus = [pf._sku_norm(v.get("sku")) for v in p.get("variants") or [] if isinstance(v, dict)]
            tr = [pf.SHOP_KR_SKU["리바이스"](s) for s in skus]
            hz = re.sub(r"[^0-9]", "", f"{h} {p.get('title') or ''}")
            ok = [x for x in tr if x and pf._seg1(x) in hz]
            if ok:
                mapped += 1
            else:
                un.append([h[:60], str(p.get("title"))[:50], skus[:2], tr[:1]])
        o["mapped"] = mapped; o["unmapped_n"] = len(un); o["unmapped"] = un[:25]
        allsku = {pf.SHOP_KR_SKU["리바이스"](pf._sku_norm(v.get("sku"))) for p in ps for v in p.get("variants") or [] if isinstance(v, dict)}
        o["unc_in_any_sku"] = [c for c in unc if c in allsku]
    except Exception as e:
        o["err"] = f"{type(e).__name__}: {str(e)[:150]}"
    return o


def camper(codes):
    gap("www.camper.com")
    o = []
    try:
        ix = pf._camper_index(time.time() + 120)
    except Exception as e:
        return {"err": f"{type(e).__name__}"}
    for c in codes:
        us = ix.get(c) or []
        if not us:
            o.append({"c": c, "in": False}); continue
        t, fu, st = T(us[0])
        dec = json.JSONDecoder(); sheet = None
        for m in re.finditer(r'"productSheet"\s*:\s*', t or ""):
            try:
                d, _ = dec.raw_decode(t, m.end())
            except ValueError:
                continue
            if isinstance(d, dict) and str(d.get("code") or "").upper() == c.upper():
                sheet = d; break
        o.append({"c": c, "st": st, "sheet": None if sheet is None else {"exists": sheet.get("exists"), "keys": sorted(sheet.keys())[:30],
                  "sizes": [[(s or {}).get("value") or (s or {}).get("name"), (s or {}).get("available"), (s or {}).get("price")] for s in (sheet.get("sizes") or [])][:14],
                  "prices": sheet.get("prices"), "price": sheet.get("price")},
                  "ld": [str(n.get("offers"))[:200] for n in pf._ld_nodes(t or "") if "product" in pf._types(n)][:1]})
    return o


res = {}
try:
    E = erp()
    if E.get("err"):
        res["err"] = E["err"]
    else:
        B = dict(E.get("brands") or {})
        if TASK == "p45a":
            res[TASK] = {"arc": arc((B.get("아크테릭스") or {}).get("unc") or [])}
        else:
            res[TASK] = {"levis": levis((B.get("리바이스") or {}).get("unc") or []),
                         "camper": camper(["K201486-005", "K201486-007", "K201629-002", "K201643-001", "K400299-001"])}
except Exception:
    res[TASK + "_tb"] = traceback.format_exc()[-2500:]
enc_out(res)
