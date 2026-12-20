# 임시 시험(병합 안 함 · PR 전에 지움): 66차 — 이자벨마랑 한국 몰 목록·멜리사 국내 공식몰 상품 페이지 품번 지도(price_fetch v1.66 코드로 · 결과는 암호화)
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


from html import unescape
import hashlib, hmac, urllib.request
H = lambda b: hashlib.sha256(b.encode()).hexdigest()[:16]
KEY = lambda s: re.sub(r"[^0-9A-Z]", "", str(s or "").upper())
D = lambda s: base64.b64decode(s).decode()
T_END = time.time() + 22 * 60


def T(u):
    try:
        r = pf.get(u)
        return r.text, str(r.url), r.status_code
    except Exception as e:
        return None, f"{type(e).__name__}: {str(e)[:200]}", None


def sn(t, rx, n=6, w=260, back=80):
    return [re.sub(r"\s+", " ", t[max(0, m.start() - back): m.start() + w]) for m in list(re.finditer(rx, t or "", re.I))[:n]]


def gap(host):
    pf.HOST_GAP[host] = max(pf.HOST_GAP.get(host, 0), pf.KR_GAP)


def erp_unc():
    """ERP 판매 중 품번 중 prices.json으로 아직 안 맞춰진 것 — 브랜드 해시별(모든 품번)"""
    url, tok = os.environ.get(pf.SKU_ENV_URL, "").strip(), pf._sku_token()
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/json", "User-Agent": pf.UA})
    opener = urllib.request.build_opener(pf._NoRedirect)
    raw = None
    for w in (0, 15, 30, 60):
        time.sleep(w)
        try:
            with opener.open(req, timeout=40) as r:
                raw = json.loads(r.read()).get("items"); break
        except Exception:
            pass
    if not isinstance(raw, list):
        return None
    P = json.load(open("docs/prices.json"))
    sku_c, sku_m, rep = set(), set(), collections.defaultdict(list)
    for it in P.get("items") or []:
        kr = ((it.get("m") or {}).get("KR") or {})
        b, c = it.get("brand"), pf._sku_norm(it.get("code"))
        if kr.get("p"):
            if it.get("kind") == "sku":
                sku_c.add((b, c))
                if kr.get("lvl") == "model":
                    sku_m.add((b, c))
            else:
                rep[b].append(c)
    out = collections.defaultdict(list)
    for it in raw:
        if not isinstance(it, dict) or str(it.get("status") or "").lower() == "planned":
            continue
        rb = str(it.get("brand") or "?").strip()
        b = pf._SKU_AL.get(pf._SKU_KEY(rb)) or rb.upper()
        c = pf._sku_norm(it.get("code"))
        if not c or (b, c) in sku_c or (b, re.split(r"[-.]", c)[0]) in sku_m or any(r and c.startswith(r) for r in rep.get(b, ())):
            continue
        out[H(b)].append(c)
    return out


def main():
    U = erp_unc() or {}
    o, t0 = {}, time.time()
    td = time.strftime("%Y-%m-%d")
    # ---- 이자벨마랑
    im = sorted(set(U.get(H("이자벨마랑"), [])))
    rx = pf.SKU_BRANDS["이자벨마랑"]["rx"]
    gap("intl.isabelmarant.com")
    try:
        ix = pf._im_index(time.time() + 300)
        base, pre = pf.IM_KR
        ps = pf._shop_all(base + pre, pages=16, lim=250, stop=time.time() + 300)
        corp = [KEY(" ".join([p.get("handle") or "", p.get("title") or "", " ".join(str((i or {}).get("src") or "").rsplit("/", 1)[-1] for i in p.get("images") or [] if isinstance(i, dict))])) for p in ps]
        hk = sum(1 for p in ps if pf._im_pkeys(p)[0])
        ik = sum(1 for p in ps if pf._im_pkeys(p)[1])
        both_eq = sum(1 for p in ps if pf._im_pkeys(p)[0] and pf._im_pkeys(p)[0] in pf._im_pkeys(p)[1])
        o["im"] = {"n_prod": len(ps), "partial": bool(ix.partial), "n_keys": len(ix), "nocode": len(ix.nocode), "nocode_s": ix.nocode[:25],
                   "hk": hk, "ik": ik, "h_in_img": both_eq, "sample": pf._sm_sample("이자벨마랑", ix),
                   "alive_none": pf._sm_alive("이자벨마랑", ix, None), "loose": sorted(ix.loose)[:40], "n_loose": len(ix.loose),
                   "types": collections.Counter(str(p.get("product_type") or "") for p in ps).most_common(12),
                   "vendors": collections.Counter(str(p.get("vendor") or "") for p in ps).most_common(5)}
        vals = []
        for k in sorted(ix)[:4]:
            got, _ = pf._im_pick(k, [k], ix[k])
            vals.append([k, {c: (v if c.startswith("__") else [v[0], v[1], v[2], v[4]]) for c, v in got.items()}])
        o["im"]["vals"] = json.loads(json.dumps(vals, default=list))
        erp = {}
        for c in im:
            k = pf._im_key(c)
            st6 = k[:8]
            erp[c] = {"rx": bool(re.match(rx, c)), "key": k, "in": k in ix, "h": any(e.get("h") for e in ix.get(k, [])), "loose": pf._im_loose(ix, k),
                      "txt": any(k in x for x in corp), "style": any(st6 in x for x in corp)}
        o["im"]["erp"] = erp
        o["im"]["erp_cnt"] = collections.Counter(tuple(sorted(kk for kk, vv in v.items() if vv is True)) for v in erp.values()).most_common()
    except Exception as e:
        o["im"] = {"err": f"{type(e).__name__}: {str(e)[:200]}", "tb": traceback.format_exc()[-1500:]}
    o["t_im"] = round(time.time() - t0)
    # ---- 멜리사
    if TASK == "im":
        o["secs"] = round(time.time() - t0)
        print("공개 요약:", json.dumps({"im": {k: o.get("im", {}).get(k) for k in ("n_prod", "partial", "n_keys", "nocode", "hk", "ik", "alive_none", "n_loose")}, "secs": o["secs"]}, ensure_ascii=False))
        enc_out(o); return
    ml = sorted(set(U.get(H("멜리사"), [])))
    mrx = pf.SKU_BRANDS["멜리사"]["rx"]
    gap("shopmelissa.kr")
    try:
        ix = pf._ml_index(time.time() + 120)
        o["ml"] = {"ents": len(ix.ents), "partial": bool(ix.partial), "keys": len(ix), "odd": ix.odd[:30]}
        pf.ML_CRAWL_MAX = 400
        P = pf.PM_ML
        P.pages.clear(); P.stat.clear(); P.done.clear()
        pf._pm_crawl(P, time.time() + 22 * 60, td)
        o["ml"]["stat"] = {k: v for k, v in P.stat.items() if k != "ix"}
        vals_ = list(P.pages.values())
        o["ml"]["cells"] = collections.Counter(("code" if re.match(r"MS", v) else v.split("|")[0][:2] or "''") for v in vals_).most_common()
        o["ml"]["odd"] = [v for v in vals_ if not re.match(r"MS", v)][:20]
        full, by, codes = pf._pm_view(P, ix)
        o["ml"]["full"], o["ml"]["n_codes"] = full, len(codes)
        o["ml"]["code_shapes"] = collections.Counter(re.sub(r"[A-Z]", "A", re.sub(r"\d", "9", c)) for c in codes).most_common(5)
        o["ml"]["seasons"] = collections.Counter(c[:5] for c in codes).most_common(30)
        o["ml"]["alive_none"] = pf._sm_alive("멜리사", ix, None)
        o["ml"]["sample"] = pf._sm_sample("멜리사", ix)
        pv = []
        for c in sorted(codes)[:3]:
            u = by[c][0][0]
            try:
                r = pf.get(u)
                pv.append([c, list(pf.melissa_price(r.text, c)), str(r.url)[-50:], pf._ml_ok(urllib.parse.urlsplit(str(r.url)), u)])
            except Exception as e:
                pv.append([c, f"{type(e).__name__}: {str(e)[:120]}"])
        o["ml"]["prices"] = pv
        o["ml"]["fake"] = list(T("https://shopmelissa.kr/product/x/99999/")[1:])
        erp = {}
        for c in ml:
            erp[c] = {"rx": bool(re.match(mrx, c)), "in": c in codes, "model": any(x[:12] == c[:12] for x in codes) if len(c) >= 12 else False,
                      "season": c[:5] if re.match(mrx, c) else None}
        o["ml"]["erp"] = erp
        o["ml"]["erp_cnt"] = collections.Counter(tuple(sorted(kk for kk, vv in v.items() if vv is True)) for v in erp.values()).most_common()
        o["ml"]["erp_seasons"] = collections.Counter(v["season"] for v in erp.values() if v["season"]).most_common()
    except Exception as e:
        o["ml"] = {"err": f"{type(e).__name__}: {str(e)[:200]}", "tb": traceback.format_exc()[-1500:]}
    o["secs"] = round(time.time() - t0)
    print("공개 요약:", json.dumps({"im": {k: o.get("im", {}).get(k) for k in ("n_prod", "partial", "n_keys", "nocode", "hk", "ik", "alive_none", "n_loose")},
                                 "ml": {k: o.get("ml", {}).get(k) for k in ("ents", "partial", "full", "n_codes", "alive_none", "odd")}, "ml_stat": o.get("ml", {}).get("stat"), "secs": o["secs"]}, ensure_ascii=False))
    enc_out(o)


if __name__ == "__main__":
    main()
