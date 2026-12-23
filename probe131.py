# 임시 시험(병합 안 함 · PR 전에 지움): 131차 — price_fetch v1.79 캠퍼 모델 단위 채우기 SKU 단계 시험(캠퍼 빈칸 품번)(결과는 암호화)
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




import datetime
import contextlib, io


def diag(models):
    ix = pf._camper_index()
    D = {}
    for m in models:
        ks = sorted(k for k in ix if str(k).split("-")[0] == m)
        rows = []
        for k in ks[:10]:
            try:
                t = pf.get(ix[k][0]).text
            except Exception as e:
                rows.append({"k": k, "err": str(e)[:100]}); continue
            d = pf._camper_sheet(t, k)
            if d is None:
                rows.append({"k": k, "sheet": None, "has_ps": bool(re.search(r'"productSheet"\s*:', t))}); continue
            try:
                cp = str(pf.camper_price(t, k, mixed_ok=True))[:120]
            except Exception as e:
                cp = "EXC " + str(e)[:80]
            rows.append({"k": k, "nameBase": d.get("nameBase"), "exists": d.get("exists"), "noprice": pf._camper_noprice(t, k), "cp": cp,
                         "bp": [[bp.get("id"), bp.get("name"), (bp.get("prices") or {}).get("current"), (bp.get("prices") or {}).get("previous"), (bp.get("prices") or {}).get("currency"), (bp.get("prices") or {}).get("pricePerSize")]
                                for bp in d.get("brandProducts") or [] if isinstance(bp, dict) and str(bp.get("id") or "").upper().split("-")[0] == m][:15],
                         "bp_n": len(d.get("brandProducts") or []), "bp_keys": sorted({kk for bp in d.get("brandProducts") or [] if isinstance(bp, dict) for kk in bp})})
        try:
            r_ = pf._camper_model(m, ix)
        except Exception as e:
            r_ = "EXC " + str(e)[:100]
        D[m] = {"rows": rows, "res": str(r_)[:200], "known": pf._CAMPER_KNOWN.get(m)}
    return D


def main():
    if TASK == "diag":
        P = json.load(open("docs/prices.json"))
        for it_ in P.get("items") or []:
            o_ = ((it_.get("m") or {}).get("KR")) or {}
            if it_.get("brand") == "캠퍼" and o_.get("p") and o_.get("lvl") != "model" and "-" in str(it_.get("code") or ""):
                pf._CAMPER_KNOWN.setdefault(str(it_["code"]).upper().split("-")[0], []).append(float(o_["p"]))
        enc_out({"diag": diag(["K201643", "K201486", "K201629", "K201253", "21595"])}); return
    t0 = time.time()
    raw, tok = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    key = hashlib.pbkdf2_hmac("sha256", tok.encode(), b"kr-none|v1", pf.KR_NONE_ITER, 32)
    P = json.load(open("docs/prices.json"))
    r = count(P, raw, key)
    gaps = {b: cs for b, cs in (r.get("unc") or {}).items() if b == "캠퍼"}
    o = {"gaps": gaps, "tot": r["tot"]}
    rawb = {}
    for it in raw:
        if isinstance(it, dict):
            b = pf._SKU_AL.get(pf._SKU_KEY(str(it.get("brand") or "")))
            if b:
                rawb.setdefault(b, str(it.get("brand")))
    test = [{"brand": rawb.get(b, b), "code": c, "status": "selling"} for b, cs in gaps.items() for c in cs]
    os.environ[pf.SKU_ENV_TEST] = json.dumps(test, ensure_ascii=False)
    TR = []
    def wrap(name):
        f0 = getattr(pf, name)
        def w(*a, **k):
            try:
                r_ = f0(*a, **k)
                TR.append([name, [str(x)[:60] for x in a[:4] if not isinstance(x, (dict,)) or len(str(x)) < 60], str(r_)[:300]])
                return r_
            except Exception as e:
                TR.append([name, [str(x)[:60] for x in a[:4] if not isinstance(x, dict) or len(str(x)) < 60], "EXC " + type(e).__name__ + ": " + str(e)[:200]])
                raise
        setattr(pf, name, w)
    for n_ in ("_sku_fetch", "_sku_fetch_main", "_camper_model"):
        wrap(n_)
    f_cp, f_np = pf.camper_price, pf._camper_noprice
    def cp(html, code, *a, **k):
        try:
            r_ = f_cp(html, code, *a, **k)
            TR.append(["camper_price", [code, str(k)], str(r_)[:200]]); return r_
        except Exception as e:
            TR.append(["camper_price", [code, str(k)], "EXC " + str(e)[:200]]); raise
    def npf(html, code):
        r_ = f_np(html, code)
        TR.append(["_camper_noprice", [code], str(r_)]); return r_
    pf.camper_price, pf._camper_noprice = cp, npf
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
            for c in cs:
                cn = pf._sku_norm(c)
                it = byc.get((b, cn))
                m = pf._mq(b, cn)
                mit = byc.get((b, m))
                st[f"{b}|{c}"] = {"tag": pf._kr_tag(pf._kr_none_key(True), f"{d_}|{cn}") in tags, "item": bool(it), "kr_status": (it or {}).get("kr_status"),
                                  "kr": ((it or {}).get("m") or {}).get("KR"), "model_item": bool(mit), "model_id": (mit or {}).get("id"), "model_code": (mit or {}).get("code"),
                                  "model_kr": ((mit or {}).get("m") or {}).get("KR"), "model_st": (mit or {}).get("kr_status"), "model_name": (mit or {}).get("name"), "model_cat": (mit or {}).get("cat")}
        o["stage"] = st
        o["n_items"] = len(items)
        o["wait"] = bool(meta.get("kr_wait"))
    except Exception:
        o["stage_err"] = traceback.format_exc()[-1500:]
    lg = buf.getvalue().splitlines()
    o["log"] = [l[:400] for l in lg if any(x in l for x in ("SKU", "KR", "한국", "모델", "없음", "못", "보류", "실패", "오류", "캠퍼"))][-300:]
    o["secs"] = int(time.time() - t0)
    enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
