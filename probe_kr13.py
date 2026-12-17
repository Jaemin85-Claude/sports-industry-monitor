# 임시 시험(병합 안 함 · PR 전에 지움): 46차 — v1.59 리바이스·팀버랜드·팔로마울 확인 · 아크테릭스 29CM 검색어 꼴(결과는 암호화)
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
import hashlib
H = lambda b: hashlib.sha256(b.encode()).hexdigest()[:16]
KEY = lambda s: re.sub(r"[^0-9A-Z]", "", str(s or "").upper())


def summ(got, none):
    return {"vals": {k: [v[0], (v[1] or {}).get("shop"), v[5]] for k, v in got.items() if not k.startswith("__")},
            "keys": sorted(k for k in got if k.startswith("__")), "none": none}


def run(B, b, lim=30):
    h = pf.SKU_BRANDS[b]
    unc = (B.get(b) or {}).get("unc") or []
    ok = [c for c in unc if not h.get("rx") or re.match(h["rx"], h["norm"](c) if h.get("norm") else c)][:lim]
    o = {"n_unc": len(unc), "n_ok": len(ok), "r": []}
    idx = None
    if h.get("idx"):
        try:
            want = {h["q"](h["norm"](c) if h.get("norm") else c) for c in ok}
            idx = pf._sku_index(b, "KR", want, time.time() + 300)
            o["idx"] = {"n": len(idx), "partial": bool(getattr(idx, "partial", False)), "nosku": len(getattr(idx, "nosku", []) or [])}
        except Exception as ex:
            o["idx"] = {"err": f"{type(ex).__name__}: {str(ex)[:120]}"}
    for c in ok:
        cn = h["norm"](c) if h.get("norm") else c
        q = h["q"](cn)
        r = {"c": c, "q": q}
        try:
            r.update(summ(*pf._sku_fetch(b, "KR", q, [c], idx)))
        except Exception as ex:
            r["ex"] = f"{type(ex).__name__}: {str(ex)[:160]}"
        o["r"].append(r)
    return o


def arc_r29(B):
    unc = (B.get("아크테릭스") or {}).get("unc") or []
    models = sorted({c.split("-")[0] for c in unc})
    o = {}
    for m in models[:13]:
        tries = {}
        for kw in (m, m.zfill(5), f"아크테릭스 {m}", f"ARCTERYX {m.zfill(5)}"):
            try:
                d = pf._json(pf.get(pf.R29_SEARCH.format(urllib.parse.quote(kw))))
                its = [it for it in (d.get("data") or []) if isinstance(it, dict)]
                tok = re.compile(r"(?<![0-9A-Z])[A-Z]{4,6}0*" + str(int(m)) + r"(?![0-9A-Z])")
                hit = [it for it in its if tok.search(str(it.get("itemName")).upper())]
                tries[kw] = [len(its), len(hit), [str(it.get("frontBrandNameEng")) for it in hit[:2]], [str(it.get("itemName"))[-30:] for it in hit[:2]]]
            except Exception as ex:
                tries[kw] = f"{type(ex).__name__}"
        o[m] = tries
    return o


res = {}
try:
    E = erp()
    if E.get("err"):
        res["err"] = E["err"]
    else:
        B = dict(E.get("brands") or {})
        for h_ in set(pf.SKU_KR_HOSTS) | set(pf.R29_HOSTS):
            pf.HOST_GAP[h_] = max(pf.HOST_GAP.get(h_, 0), pf.KR_GAP)
        res[TASK] = {"levis": run(B, "리바이스"), "tb": run(B, "팀버랜드"), "pw": run(B, "팔로마울")} if TASK == "p46a" else {"arc": arc_r29(B)}
except Exception:
    res[TASK + "_tb"] = traceback.format_exc()[-2500:]
enc_out(res)
