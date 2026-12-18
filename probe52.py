# 임시 시험(병합 안 함 · PR 전에 지움): 52차 — v1.61 병합 뒤 ERP 맞춤 수 다시 세기(결과는 암호화)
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

SNAPS = [("12-12", "a60dc3bd224ebbb98891600f44ce1c7993310127"), ("12-13", "86e42a7a9496bdd18f90f67e846e17ea05f0cc78"),
         ("12-15", "862bb1ce571337c16243df2ca11cc88f67900266"), ("12-17", "a08e6a5a4c3983196128a25069b881c9ddd56adb"),
         ("12-18", "e0002e65464cc83c9767c67b65dfb659c7aac2c7"), ("12-18b", "1110023ba8684d5dd835fbe36f461cefec3d5876")]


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


def main():
    raw, tok = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    key = hashlib.pbkdf2_hmac("sha256", tok.encode(), b"kr-none|v1", pf.KR_NONE_ITER, 32)
    out = {"n_raw": len(raw), "snaps": {}}
    for lab, sha in SNAPS:
        try:
            P = snap(sha)
            r = count(P, raw, key)
            if lab != "12-18b":
                r.pop("unc", None)
            out["snaps"][lab] = r
        except Exception as e:
            out["snaps"][lab] = {"err": f"{type(e).__name__}: {str(e)[:200]}"}
    enc_out(out)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
