# 임시 시험(병합 안 함 · PR 전에 지움): 130차 — 캠퍼 품절 색상의 같은 모델 다른 색상 페이지 상품 자료(이 품번 가격) · 아크테릭스 한국 공개 기획전 페이지 상품 이미지로 모델 상품 번호 찾기(결과는 암호화)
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


def sheets(html):
    dec = json.JSONDecoder(); out = []
    for m in re.finditer(r'"productSheet"\s*:\s*', html):
        try:
            d, _ = dec.raw_decode(html, m.end())
        except ValueError:
            continue
        if isinstance(d, dict):
            out.append(d)
    return out


def camper(gaps):
    D = {}
    ix = pf._camper_index()
    for c in gaps.get("캠퍼", []):
        m = c.split("-")[0]
        sib = sorted(k for k in ix if k.split("-")[0] == m and k != c)
        e = {"in_ix": c in ix, "sib": sib, "own": None, "from_sib": []}
        if c in ix:
            t = pf.get(ix[c][0]).text
            sh = [x for x in sheets(t) if str(x.get("code") or "").upper() == c]
            e["own"] = {"prices": (sh[0].get("prices") if sh else "?"), "n_sizes": len((sh[0].get("sizes") or [])) if sh else None}
        for k in sib[:4]:
            try:
                t = pf.get(ix[k][0]).text
                for x in sheets(t):
                    if str(x.get("code") or "").upper() != k:
                        continue
                    own_sz = {(str(((s or {}).get("price") or {}).get("current")), str(((s or {}).get("price") or {}).get("previous"))) for s in (x.get("sizes") or []) if isinstance(s, dict)}
                    bp = x.get("brandProducts") or []
                    hit = [{"code": y.get("code"), "prices": y.get("prices"), "keys": sorted(y.keys())} for y in bp if isinstance(y, dict) and str(y.get("code") or "").upper() == c]
                    e["from_sib"].append({"sib": k, "sib_sizes": sorted(own_sz)[:4], "sib_bp_codes": [y.get("code") for y in bp if isinstance(y, dict)][:12], "hit": hit,
                                          "read_sib": str(pf.camper_price(t, k)) if True else None})
                    break
            except Exception as ex:
                e["from_sib"].append({"sib": k, "err": str(ex)[:200]})
        D[c] = e
    return D


def arc(gaps):
    D = {"pages": [], "found": {}}
    want = {pf._arc_norm(c) for c in gaps.get("아크테릭스", [])}
    D["want"] = sorted(want)
    base = "https://arcteryx.co.kr"
    try:
        t = pf.get(base + "/").text
    except Exception as ex:
        D["home_err"] = str(ex)[:200]; return D
    links = sorted(set(re.findall(r'href="(/lp/[^"#?]+)"', t)) | set(re.findall(r'href="https://arcteryx\.co\.kr(/lp/[^"#?]+)"', t)))
    D["lp_links"] = links[:60]
    seen = {}
    for l_ in links[:40]:
        try:
            tt = pf.get(base + l_).text
        except Exception as ex:
            D["pages"].append([l_, "ERR " + str(ex)[:80]]); continue
        hits = re.findall(r'products/(\d{5,7})/[A-Z0-9]{2,4}_X0*(\d{3,6})', tt)
        D["pages"].append([l_, len(tt), len(hits)])
        for pid, mdl in hits:
            seen.setdefault(str(int(mdl)), set()).add(pid)
    D["n_models"] = len(seen)
    D["found"] = {m: sorted(seen[m]) for m in want if m in seen}
    return D


def main():
    t0 = time.time()
    raw, tok = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    key = hashlib.pbkdf2_hmac("sha256", tok.encode(), b"kr-none|v1", pf.KR_NONE_ITER, 32)
    P = json.load(open("docs/prices.json"))
    r = count(P, raw, key)
    gaps = {b: cs for b, cs in (r.get("unc") or {}).items() if "|" not in b and not b.startswith("?")}
    o = {"gaps": {b: gaps.get(b) for b in ("캠퍼", "아크테릭스")}}
    for nm, fn in (("camper", camper), ("arc", arc)):
        try:
            o[nm] = fn(gaps)
        except Exception:
            o[nm + "_err"] = traceback.format_exc()[-1200:]
    o["secs"] = int(time.time() - t0)
    enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
