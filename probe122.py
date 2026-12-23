# 임시 시험(병합 안 함 · PR 전에 지움): 122차 — 지금 ERP 맞춤 수 + 사이트맵 7일 확인 진행 + 읽는 브랜드 남은 빈칸 품번을 실제 SKU 단계(시험 목록)로 다시 물어 까닭(결과는 암호화)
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
            if st == "sell" and len(unc[b]) < 40:
                unc[b].append(raw_c)
    return {"kc_ok": kc_ok, "tot": dict(tot), "srcs": dict(srcs), "by": {b: dict(v) for b, v in by.items()}, "unc": dict(unc)}



import io, contextlib, datetime
SKIP = {"메종키츠네", "가니", "이자벨마랑", "MLB", "캠퍼", "멜리사", "젠틀몬스터", "온러닝"}


def main():
    t0 = time.time()
    raw, tok = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    key = hashlib.pbkdf2_hmac("sha256", tok.encode(), b"kr-none|v1", pf.KR_NONE_ITER, 32)
    P = json.load(open("docs/prices.json"))
    r = count(P, raw, key)
    unc = {b: v for b, v in (r.get("unc") or {}).items() if not b.startswith("?") and "|" not in b and b not in SKIP}
    # 사이트맵 7일 확인 진행(kr_wait 암호 기록) — 브랜드별 기록 수·확인한 날 수 분포 · 표본·크기 기록 상태 · 빈칸 품번이 기록에 있는지
    W = pf._kr_wait_open(key, P.get("kr_wait"))
    wsum, spec = collections.defaultdict(collections.Counter), {}
    for t_, e in (W or {}).items():
        if t_[:3] in ("cn:", "sz:", "hv:"):
            spec[t_[:3] + t_[3:].split("|")[0][:20]] = [str(x)[:12] for x in e[1:]] if t_.startswith("cn:") else e
            continue
        if isinstance(e, list) and len(e) == 4:
            b_ = str(e[3]).split("|")[0]
            wsum[b_]["n"] += 1; wsum[b_][f"d{min(int(e[2]), 7)}"] += 1
            wsum[b_]["first:" + str(e[0])] += 1
    gapw = collections.defaultdict(collections.Counter)
    for b_, cs in (r.get("unc") or {}).items():
        if "|" in b_ or b_.startswith("?"):
            continue
        for c in cs:
            hit = None
            for cc_ in {c, pf._sku_norm(c)}:
                e = (W or {}).get(pf._kr_tag(key, f"wait|{b_}|{cc_}"))
                if e: hit = e
            gapw[b_]["wait" if hit else "nowait"] += 1
            if hit: gapw[b_][f"d{min(int(hit[2]), 7)}"] += 1
    r["wait"] = {"ok": W is not None, "n": len(W or {}), "by": {b: dict(v) for b, v in wsum.items()}, "spec": spec, "gap": {b: dict(v) for b, v in gapw.items()}}
    rawb = {}
    for it in raw:
        if isinstance(it, dict):
            rb = str(it.get("brand") or "?")
            b = pf._SKU_AL.get(pf._SKU_KEY(rb))
            if b:
                rawb.setdefault(b, rb)
    test = [{"brand": rawb.get(b, b), "code": c, "status": "selling"} for b, cs in unc.items() for c in cs]
    o = {"unc": unc, "n_test": len(test), "count": {k: r[k] for k in ("kc_ok", "tot", "srcs", "by")}, "wait": r["wait"]}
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
        want = {(b, pf._sku_norm(c)) for b, cs in unc.items() for c in cs}
        res = {}
        for it in items:
            b = it.get("brand")
            k = (b, pf._sku_norm(it.get("code")))
            mk = any(b == b2 and str(c2).startswith(str(it.get("code"))) for (b2, c2) in want) if "-model-" in str(it.get("id")) else False
            if k in want or mk:
                kr = (it.get("m") or {}).get("KR") or {}
                res[it["id"]] = {"code": it.get("code"), "p": kr.get("p"), "lvl": kr.get("lvl"), "src": kr.get("src"), "shop": kr.get("shop"),
                                 "stale": kr.get("stale_since"), "why": kr.get("why"), "kr_status": it.get("kr_status"), "held": it.get("held"),
                                 "cc": sorted((it.get("m") or {}).keys())}
        o["res"] = res
    except Exception:
        o["err"] = traceback.format_exc()[-1500:]
    lg = buf.getvalue().splitlines()
    o["log"] = [l[:400] for l in lg if any(x in l for x in ("SKU", "KR", "한국", "모델", "없음", "못", "보류", "실패", "오류"))][-400:]
    o["secs"] = int(time.time() - t0)
    enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
