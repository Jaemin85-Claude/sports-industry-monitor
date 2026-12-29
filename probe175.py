# 임시 시험(병합 안 함 · PR 전에 지움): 175차 — 읽는 브랜드 남은 빈칸 하나씩 · 톰브라운 한국 몰 목록(173차 다시 · 진행 줄)(결과는 암호화)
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
import hashlib, urllib.request, datetime, requests


def erp_list():
    url, tok = os.environ.get(pf.SKU_ENV_URL, "").strip(), pf._sku_token()
    if not url or not tok:
        return None
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/json", "User-Agent": pf.UA})
    opener = urllib.request.build_opener(pf._NoRedirect)
    for w in (0, 15, 30, 60):
        time.sleep(w)
        try:
            with opener.open(req, timeout=40) as r:
                return json.loads(r.read()).get("items")
        except Exception:
            pass
    return None


def prices():
    u = f"https://raw.githubusercontent.com/{os.environ.get('GITHUB_REPOSITORY')}/main/docs/prices.json"
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": pf.UA}), timeout=60) as r:
        return json.loads(r.read())


def seg(c):
    return re.split(r"[-.]", c)[0]


def gaps(P, raw):
    """읽는 브랜드 목록 품번 중 ERP 규칙 ①②③에 안 맞고 국내 상태 none도 아닌 것(kr_none 꼬리표는 못 봄 — 파일 상품 상태만)"""
    sku_c, sku_m, rep, krst = set(), set(), collections.defaultdict(list), {}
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
        elif it.get("kind") == "sku" and it.get("kr_status"):
            krst[(b, c)] = it["kr_status"]
    out = collections.defaultdict(list)
    for it in raw:
        if not isinstance(it, dict):
            continue
        b = pf._SKU_AL.get(pf._SKU_KEY(str(it.get("brand") or "")))
        c = str(it.get("code") or "").upper()
        cn = pf._sku_norm(c)
        if not b or not cn:
            continue
        if (b, c) in sku_c or (b, seg(c)) in sku_m or any(r and c.startswith(r) for r in rep.get(b, ())):
            continue
        out[b].append({"c": cn, "st": krst.get((b, cn)), "infile": any(x[1] == cn for x in krst)})
    return out


def g2j(g):
    return {k: (sorted(v) if isinstance(v, set) else [v[0], {kk: vv for kk, vv in (v[1] or {}).items() if kk in ("lst", "cur_price", "via")}, v[2], v[3], v[4], v[5]] if isinstance(v, tuple) else str(v)) for k, v in g.items()}


SKIP = {"메종키츠네", "단톤", "멜리사"}


def diag(raw, P):
    gp = gaps(P, raw)
    o = {"gap_n": {b: len(v) for b, v in gp.items()}}
    det = {}
    for b, rows in gp.items():
        if b in SKIP or b not in pf.SKU_BRANDS:
            continue
        h = pf.SKU_BRANDS[b]
        print(f"단계 {len(det) + 1} 시작 · {int(time.time() - T0)}초", flush=True)
        d = {"rows": rows, "res": {}}
        rx = re.compile(h.get("rx") or r"^$")
        idx = None
        if h.get("idx"):
            try:
                t1 = time.time()
                idx = pf._sku_index(b, "KR", stop=time.time() + 180)
                d["idx"] = {"n": len(idx), "partial": bool(getattr(idx, "partial", False)), "secs": int(time.time() - t1)}
            except Exception as e:
                d["idx_err"] = f"{type(e).__name__}: {str(e)[:200]}"
        for ri, r in enumerate(rows):
            print(f"  {ri + 1}/{len(rows)} · {int(time.time() - T0)}초", flush=True)
            c = r["c"]
            cc = h["norm"](c) if h.get("norm") else c
            if not rx.match(cc):
                d["res"][c] = {"shape": True}
                continue
            q = h["q"](cc)
            try:
                g, nf = pf._sku_fetch(b, "KR", q, [cc], idx if idx is not None else {})
                d["res"][c] = {"q": q, "nf": nf, "got": g2j(g), "in_idx": (q in idx) if idx is not None else None}
            except Exception as e:
                d["res"][c] = {"q": q, "err": f"{type(e).__name__}: {str(e)[:200]}"}
            # 판매처 원자료(29CM · a-rt) — 이름만
            if h.get("r29") or h.get("r29_after"):
                try:
                    hit, single = pf._r29_search(b, q)
                    d["res"][c]["r29"] = {"hit": [str(x.get("itemName"))[:120] for x in hit][:6], "full": hit.full, "near": hit.near}
                except Exception as e:
                    d["res"][c]["r29_err"] = f"{type(e).__name__}: {str(e)[:150]}"
            if b == "팀버랜드":
                for u in (f"https://www.timberland.co.kr/product/{cc}", f"https://www.timberland.co.kr/product/{cc.lower()}"):
                    try:
                        rr = pf.get(u)
                        t = rr.text
                        d["res"][c].setdefault("tb", []).append({"u_end": rr.url[-40:], "st": rr.status_code, "len": len(t), "model": re.findall(r'data-model="([^"]+)"', t)[:3],
                                                               "price": re.findall(r'data-price="([^"]+)"', t)[:3], "title": (re.findall(r"<title>([^<]{0,120})", t) or [""])[0]})
                    except Exception as e:
                        d["res"][c].setdefault("tb", []).append({"err": f"{type(e).__name__}: {str(e)[:150]}"})
        det[b] = d
    o["det"] = det
    return o


def tb_kr(raw):
    """톰브라운 — ERP 품번과 한국 몰(브랜드 공식 쇼피파이 ko-kr) 목록 대조 · 색상 숫자 ↔ 이름 표"""
    codes = [pf._sku_norm(str(it.get("code") or "")) for it in raw if isinstance(it, dict) and pf._SKU_AL.get(pf._SKU_KEY(str(it.get("brand") or ""))) == "톰브라운"]
    o = {"codes": codes}
    t1 = time.time()
    try:
        ls = pf._shop_all("https://www.thombrowne.com/ko-kr", pages=40, lim=250, stop=time.time() + 600)
    except Exception as e:
        o["err"] = f"{type(e).__name__}: {str(e)[:200]}"; return o
    print(f"목록 {len(ls)}개 · {int(time.time() - t1)}초", flush=True)
    o["n"] = len(ls); o["partial"] = bool(getattr(ls, "partial", False)); o["secs"] = int(time.time() - t1)
    tab = collections.Counter()
    sku_ex = []
    for p in ls:
        hd = str(p.get("handle") or "")
        m = re.search(r"-([a-z]{2,4}\d{3}[a-z])-([a-z0-9]{5})-(\d{3})$", hd)
        cols = []
        for op in p.get("options") or []:
            if str(op.get("name") or "").lower() in ("color", "colour", "색상", "컬러"):
                cols = op.get("values") or []
        if m:
            tab[(m.group(3), "|".join(map(str, cols))[:40])] += 1
        if len(sku_ex) < 8:
            sku_ex.append({"h": hd[-40:], "skus": [v.get("sku") for v in (p.get("variants") or [])[:3]], "opts": [o_.get("name") for o_ in p.get("options") or []]})
    o["tab"] = [[a, b, n] for (a, b), n in tab.most_common(120)]
    o["sku_ex"] = sku_ex
    hits = {}
    for c in codes:
        parts = c.lower().split("-")
        sf = "-".join(parts[:2])
        st = parts[0]
        hs = []
        for p in ls:
            hd = str(p.get("handle") or "")
            if st in hd:
                hs.append({"h": hd[-60:], "t": p.get("title"), "type": p.get("product_type"), "opts": [(o_.get("name"), o_.get("values")) for o_ in p.get("options") or []],
                           "v": [(v.get("sku"), v.get("title"), v.get("price"), v.get("compare_at_price"), v.get("available")) for v in (p.get("variants") or [])[:6]],
                           "sf": sf in hd})
        hits[c] = hs[:12]
    o["hits"] = hits
    return o


def shapes(raw):
    out = collections.defaultdict(list)
    for it in raw:
        if not isinstance(it, dict):
            continue
        bn = str(it.get("brand") or "")
        k = re.sub(r"[^a-z]", "", bn.lower())
        if k in ("stoneisland", "pokemontcg", "pokemon", "thombrowne"):
            out[bn].append({"c": it.get("code"), "n": str(it.get("name") or "")[:60], "s": it.get("status")})
    return dict(out)


SITES = ["https://www.kurly.com", "https://humanmade.jp", "https://www.thehandsome.com", "https://www.apc-korea.com", "https://kr.ecco.com", "https://www.ssfshop.com",
         "https://www.musinsa.com", "https://www.calvinklein.co.kr", "https://m.shinsegaev.com", "https://www.neweracapkorea.com", "https://rab.equipment",
         "https://eastpak.co.kr", "https://kr.maxmara.com", "https://www.ralphlauren.co.kr", "https://romand.co.kr", "https://www.sivillage.com", "https://www.skechers.co.kr",
         "https://www.barbour.kr", "https://www.ssg.com", "https://www.oakley.com", "https://www.colehaan.co.kr", "https://kangolkorea.com", "https://www.29cm.co.kr",
         "https://www.birkenstock.com", "https://www.bottegaveneta.com", "https://www.fjallraven.co.kr", "https://www.parajumpers.it", "https://www.ferragamo.com",
         "https://www.dior.com", "https://kr.diesel.com", "https://www.gucci.com", "https://www.stoneisland.com", "https://kr.toteme.com", "https://www.lfmall.co.kr",
         "https://www.wconcept.co.kr", "https://www.lotteon.com", "https://www.patagonia.co.kr", "https://www.nbkorea.com", "https://www.adidas.co.kr",
         "https://www.vans.co.kr", "https://www.ugg.com", "https://www.asics.co.kr", "https://www.underarmour.co.kr", "https://www.brooksrunning.co.kr",
         "https://www.marni.com", "https://www.jacquemus.com", "https://www.kenzo.com", "https://www.tods.com", "https://www.lacoste.com", "https://www.moncler.com",
         "https://www.pokemonkorea.co.kr", "https://pokemonstore.co.kr", "https://www.pokemonstore.co.kr"]


def site_pass(ua):
    pf.HDR["User-Agent"] = ua
    pf._ROB.clear(); pf._BLOCKED.clear(); pf._DOWN.clear()
    res = {}
    for base in SITES:
        e = {}
        try:
            rr = requests.get(base + "/robots.txt", headers=pf.HDR, timeout=20, allow_redirects=False)
            e["rob"] = rr.status_code
        except Exception as ex:
            e["rob"] = f"{type(ex).__name__}"
        try:
            ok, why = pf.robots_ok(base + "/")
            e["rob_ok"] = ok if ok else why[:60]
            if ok:
                r = pf.get(base + "/")
                t = r.text
                e["home"] = {"st": r.status_code, "len": len(t), "final": r.url[:80], "title": (re.findall(r"<title[^>]*>([^<]{0,80})", t) or [""])[0].strip(),
                             "ld": t.count("application/ld+json"), "krw": len(re.findall(r"\d{1,3}(?:,\d{3})+\s*원", t))}
        except Exception as ex:
            e["home_err"] = f"{type(ex).__name__}: {str(ex)[:120]}"
        res[base] = e
    return res


T0 = time.time()


def main():
    t0 = time.time()
    if TASK == "sites":
        o = {"new": site_pass(pf.UA), "old": site_pass(pf.OLD_UA)}
        o["secs"] = int(time.time() - t0)
        enc_out(o); return
    raw = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    P = prices()
    out = {"n_raw": len(raw), "shapes": shapes(raw)}
    for nm, fn in ((("tb", lambda: tb_kr(raw)),) if TASK == "tb" else (("diag", lambda: diag(raw, P)),)):
        try:
            out[nm] = fn()
        except Exception:
            out[nm] = {"err": traceback.format_exc()[-1500:]}
    out["secs"] = int(time.time() - t0)
    enc_out(out)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
