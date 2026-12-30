# 임시 시험(병합 안 함 · PR 전에 지움): 185차 — v1.84 배포 뒤 ERP 매칭 수(결과는 암호화)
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

SNAPS = [("prev", "5be4bba0db89581bcf21c1d07b669deb3d90bf21"), ("now", "29affba0b4d07061b7b5dfa4659eff3fceeae25b")]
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
    allf = set()
    gr = collections.defaultdict(collections.Counter)
    for it in items:
        if it.get("kind") == "sku":
            allf.add((it.get("brand"), pf._sku_norm(it.get("code"))))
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
    codes_out = []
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
        codes_out.append([rb, raw_c, st, ("r1" if r1 else "r2" if r2 else "r3") if erp else ("ours_only" if ours else ("none" if none else "gap"))])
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
            if st == "sell":
                rs = "notread" if b not in pf.SKU_BRANDS else ("file_" + str(krst.get((b, c)) or ("kr" if (b, c) in sku_c else "nost")) if (b, c) in allf else "absent")
                gr[b][rs] += 1
            if st == "sell" and len(unc[b]) < 200:
                unc[b].append(raw_c)
    return {"kc_ok": kc_ok, "tot": dict(tot), "srcs": dict(srcs), "by": {b: dict(v) for b, v in by.items()}, "unc": dict(unc), "gr": {b: dict(v) for b, v in gr.items()}, "codes": codes_out}




def main():
    t0 = time.time()
    raw, tok = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    key = hashlib.pbkdf2_hmac("sha256", tok.encode(), b"kr-none|v1", pf.KR_NONE_ITER, 32)
    snaps = {}
    for nm, sha in SNAPS:
        Pn = snap(sha)
        rn = count(Pn, raw, key)
        snaps[nm] = {"tot": rn["tot"], "kc_ok": rn["kc_ok"], "srcs": rn["srcs"], "by": rn["by"]}
    P = Pn
    r = rn
    wst = pf._kr_wait_open(key, P.get("kr_wait"))
    o = {"n_raw": len(raw), "snaps": snaps, "codes": r["codes"], "wst_ok": wst is not None, "wst_n": len(wst or {}), "today": str(datetime.date.today())}
    o["state"] = {k: v for k, v in (wst or {}).items() if k[:3] in ("cn:", "sz:", "hv:") and ("melissa" in k or "kitsune" in k or "maison" in k)}
    o["state_keys"] = sorted({k.split(":")[0] + ":" + k.split(":")[1] for k in (wst or {}) if k[:3] in ("cn:", "sz:", "hv:")})
    mk = ((P.get("mk_pages") or {}).get("p") or {})
    mk_codes = {v.split("|")[0] for v in mk.values()}
    per = {}
    for b, codes in r["unc"].items():
        if b.startswith("?") or "|" in b:
            continue
        h = pf.SKU_BRANDS.get(b) or {}
        rows = []
        for raw_c in codes:
            c = pf._sku_norm(raw_c)
            cands = {c}
            try:
                cands.add(h["q"](c))
            except Exception:
                pass
            rec = None
            for cc in cands:
                e = (wst or {}).get(pf._kr_tag(key, f"wait|{b}|{cc}"))
                if e: rec = e; break
            row = {"c": raw_c, "rec": rec}
            if b == "멜리사":
                row["ms"] = bool(re.match(pf.ML_RX, c))
            if b == "메종키츠네":
                st = c.split("-")[0]
                row["st_in_map"] = any(x.startswith(st) for x in mk_codes)
                row["c_in_map"] = c in mk_codes
            rows.append(row)
        per[b] = rows
    o["per"] = per
    o["secs"] = int(time.time() - t0)
    enc_out(o)


import datetime
if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
