# 임시 시험(병합 안 함 · PR 전에 지움): 104차 — price_fetch v1.72 최종(검토 반영)을 어그·호카 ERP 판매 중 품번만으로 실제 SKU 단계 두 번(첫날 → 받아 둔 지도로 둘째 차례) 실행(결과는 암호화)
# 우리 봇 이름(price_fetch get) · robots.txt 준수 · 봇 확인 화면이면 멈춤(우회 없음) · 결과는 암호화해서만 찍음(ERP 품번·브랜드 구성이 공개 로그에 남지 않게)
import base64, collections, json, os, re, subprocess, sys, tempfile, time, traceback, urllib.parse, zlib
import price_fetch as pf

PUB = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe_kr13.pub")).read()
TASK = {"ugg": "어그", "hoka": "호카"}.get(os.environ.get("PROBE_TASK", "all"), os.environ.get("PROBE_TASK", "all"))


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



BRANDS = ("어그", "호카")


def seg(c):
    return re.split(r"[-.]", c)[0]


def seg(c):
    return re.split(r"[-.]", c)[0]


def classify(P, raw, key):
    """어그·호카 판매 중 품번 → [(브랜드, 품번, 상태)] 상태 = r1·r2·r3·none·gap"""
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
    out = []
    for it in raw:
        if not isinstance(it, dict) or str(it.get("status") or "").lower() == "planned":
            continue
        b = pf._SKU_AL.get(pf._SKU_KEY(str(it.get("brand") or "?")))
        if b not in BRANDS:
            continue
        raw_c = str(it.get("code") or "").upper()
        c = pf._sku_norm(raw_c)
        if not c:
            continue
        r1 = (b, raw_c) in sku_c
        r2 = (b, seg(raw_c)) in sku_m
        r3 = any(r and raw_c.startswith(r) for r in rep.get(b, ()))
        none = hmac.new(key, f"{d_}|{c}".encode(), hashlib.sha256).hexdigest()[:16] in tags or krst.get((b, c)) == "none"
        st = "r1" if r1 else "r2" if r2 else "r3" if r3 else "none" if none else "gap"
        kr = sku_c.get((b, raw_c)) or sku_m.get((b, seg(raw_c))) or {}
        out.append({"b": b, "c": raw_c, "st": st, "shop": kr.get("shop"), "p": kr.get("p"), "name": str(it.get("name") or "")[:60]})
    return out




def main():
    import io, contextlib, datetime as dt
    raw, tok = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    key = hashlib.pbkdf2_hmac("sha256", tok.encode(), b"kr-none|v1", pf.KR_NONE_ITER, 32)
    P = snap("main")
    before = classify(P, raw, key)
    test = [{"brand": it.get("brand"), "code": it.get("code"), "status": it.get("status")} for it in raw if isinstance(it, dict)
            and pf._SKU_AL.get(pf._SKU_KEY(str(it.get("brand") or ""))) in BRANDS]
    os.environ[pf.SKU_ENV_TEST] = json.dumps(test, ensure_ascii=False)
    rep_codes = collections.defaultdict(set)
    for p in pf.PRODUCTS:
        rep_codes[p["brand"]].add(pf._sku_norm(p["code"]))
    rep_items = [it for it in P.get("items") or [] if it.get("kind") != "sku"]
    now = dt.datetime.now(pf.KST); today = now.date()
    buf = io.StringIO()
    o = {"n_test": len(test), "n_raw": len(raw), "runs": []}
    t0 = time.time()
    cur = P
    for rn in (1, 2):
        buf = io.StringIO()
        r_ = {}
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                items, meta = pf.sku_stage(cur, time.time(), today, today.isoformat(), rep_codes, rep_items)[:2]
            nxt = dict(cur); nxt["items"] = rep_items + items
            for k_, v_ in (meta or {}).items():
                nxt[k_] = v_
            gp = ((meta or {}).get("gr_pages") or {}).get("p") or {}
            r_["gr_pages_n"] = len(gp)
            r_["gr_bad"] = {k: v for k, v in gp.items() if not v or v.startswith(("?", "!", "~", "|"))}
            r_["vals"] = {it["id"]: {"code": it.get("code"), "p": ((it.get("m") or {}).get("KR") or {}).get("p"), "shop": ((it.get("m") or {}).get("KR") or {}).get("shop"),
                                     "lvl": ((it.get("m") or {}).get("KR") or {}).get("lvl"), "kr_status": it.get("kr_status")}
                          for it in items if it.get("brand") in BRANDS}
            r_["after"] = classify(nxt, raw, key)
            cur = nxt
        except Exception:
            r_["err"] = traceback.format_exc()[-1500:]
        lg = buf.getvalue().splitlines()
        r_["log"] = [l[:700] for l in lg if any(x in l for x in ("SKU 정가", "굿러너", "지도", "WARN", "Traceback", "Error"))][-40:]
        o["runs"].append(r_)
    o["before"] = before
    o["secs"] = int(time.time() - t0)
    enc_out(o)


if __name__ == "__main__":
    import requests
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
