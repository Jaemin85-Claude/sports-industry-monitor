# 임시 시험(병합 안 함 · PR 전에 지움): 133차 — 브랜드별 빈칸·국내 공식 판매 없음 색상 중 같은 모델 국내 정가가 파일에 있는 것 세기(결과는 암호화)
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


def seg_m(c):
    return re.split(r"[-.]", c)[0]


def main():
    t0 = time.time()
    raw, tok = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    key = hashlib.pbkdf2_hmac("sha256", tok.encode(), b"kr-none|v1", pf.KR_NONE_ITER, 32)
    P = json.load(open("docs/prices.json"))
    r = count(P, raw, key)
    items = P.get("items") or []
    kn = P.get("kr_none") or {}
    d_, tags = kn.get("d") or "", set(kn.get("tags") or [])
    # 파일의 국내 색상 정가(모델 단위 값 빼고) — 브랜드·모델별
    known = collections.defaultdict(lambda: collections.defaultdict(list))
    models = collections.defaultdict(set)
    krst = {}
    for it in items:
        kr = ((it.get("m") or {}).get("KR") or {})
        b, c = it.get("brand"), str(it.get("code") or "").upper()
        if kr.get("p") and kr.get("cur", "KRW") == "KRW":
            if kr.get("lvl") == "model":
                models[b].add(c)
            elif re.search(r"[-.]", c):
                known[b][seg_m(c)].append([c, kr.get("p"), kr.get("shop") or kr.get("src") or "", bool(kr.get("stale_since"))])
        if it.get("kind") == "sku" and it.get("kr_status"):
            krst[(b, pf._sku_norm(c))] = it["kr_status"]
    out = collections.defaultdict(lambda: collections.Counter())
    ex = collections.defaultdict(list)
    for it in raw:
        if not isinstance(it, dict) or str(it.get("status") or "").lower() == "planned":
            continue
        rb = str(it.get("brand") or "?")
        b = pf._SKU_AL.get(pf._SKU_KEY(rb))
        if not b:
            continue
        rc = str(it.get("code") or "").upper()
        c = pf._sku_norm(rc)
        if not c:
            continue
        m = seg_m(rc)
        none = (hmac.new(key, f"{d_}|{c}".encode(), hashlib.sha256).hexdigest()[:16] in tags) or krst.get((b, c)) == "none"
        erp = (b, rc) in {(x.get("brand"), str(x.get("code") or "").upper()) for x in ()} 
        e = out[b]
        # 매칭 여부(규칙 ①②③ — count()와 같게 간단히)
        k1 = any(str(x.get("code") or "").upper() == rc and ((x.get("m") or {}).get("KR") or {}).get("p") for x in items if x.get("brand") == b and x.get("kind") == "sku")
        k2 = m in models[b]
        k3 = any(((x.get("m") or {}).get("KR") or {}).get("p") and rc.startswith(pf._sku_norm(x.get("code") or "")) for x in items if x.get("brand") == b and x.get("kind") != "sku")
        if k1 or k2 or k3:
            e["matched"] += 1; continue
        st = "none" if none else "gap"
        e[st] += 1
        if m == rc:
            e[st + ":nomodel"] += 1; continue
        kv = known[b].get(m) or []
        if not kv:
            e[st + ":nokn"] += 1; continue
        ps = sorted({round(float(x[1])) for x in kv})
        agree = len(ps) == 1 or max(ps) <= min(ps) * 1.005
        e[st + (":kn_same" if agree else ":kn_diff")] += 1
        if len(ex[b]) < 40:
            ex[b].append([rc, st, ps, len(kv), sorted({x[2] for x in kv})])
    o = {"tot": r["tot"], "by": {b: dict(v) for b, v in out.items()}, "ex": dict(ex),
         "mfill": sorted(b for b, h in pf.SKU_BRANDS.items() if h.get("mfill") or h.get("model")), "secs": int(time.time() - t0)}
    enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
