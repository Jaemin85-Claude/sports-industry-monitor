# 임시 시험(병합 안 함 · PR 전에 지움): 91차 — 어그·호카 국내 정가 빈칸 품번별 진단(29CM 전체 검색·a-rt·슈마커 플러스) + hoka.co.kr 인증서 진단(결과는 암호화 · 사이트 공개 정보만 평문)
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


def q29(kw):
    d = pf._json(pf._r29_get(pf.R29_SEARCH.format(urllib.parse.quote(kw))))
    its = d.get("data") or []
    keep = ("itemNo", "itemName", "frontBrandNo", "frontBrandNameEng", "frontBrandNameKor", "consumerPrice", "lastSalePrice", "sellPrice", "isSoldOut")
    return {"n": len(its), "res": d.get("result"), "items": [{k: (str(v)[:90] if k == "itemName" else v) for k, v in it.items() if k in keep} for it in its[:30] if isinstance(it, dict)]}


def qart(kw):
    out = {}
    for ch, host, shop in pf.ART_CH:
        try:
            d = pf._json(pf._art_get(pf.ART_SEARCH.format(h=host, q=urllib.parse.quote(kw), ch=ch)))
        except Exception as e:
            out[shop] = {"err": f"{type(e).__name__}: {str(e)[:120]}"}; continue
        rows = d.get("SEARCH") if isinstance(d.get("SEARCH"), list) else []
        out[shop] = {"n": d.get("SEARCH_COUNT"), "grp": d.get("GROUP_COUNT_CHNNL_NO"),
                     "rows": [{k: x.get(k) for k in ("STYLE_INFO", "BRAND_EN_NAME", "NRMAL_AMT", "PRDT_DC_PRICE", "PRDT_NAME", "CHNNL_NO", "PRDT_NO", "MNFTR_NAME")} for x in rows[:20] if isinstance(x, dict)]}
        grp = d.get("GROUP_COUNT_CHNNL_NO") if isinstance(d.get("GROUP_COUNT_CHNNL_NO"), dict) else {}
        if shop == "grandstage" and grp and not pf.num(grp.get("10001")):
            break
    return out


def qsmk(kw):
    t = pf.get(pf.SMK_SEARCH.format(q=urllib.parse.quote(kw))).text
    m = (re.search(r'search_rec_cnt"[^>]*>\s*([\d,]+)\s*(?:</span>\s*)?개', t) or re.search(r'brand-content__count-num"[^>]*>\s*([\d,]+)\s*</span>\s*개', t))
    cards = [(pc, pf.unescape(br).strip(), pf._clean_name(nm)[:70] if pf._clean_name(nm) else "") for pc, br, nm in pf._SMK_CARD.findall(t)]
    return {"total": m.group(1) if m else ("0" if "검색 결과가 없습니다" in t else "?"), "cards": cards[:20]}


def diag(raw, key):
    P = snap("main")
    rows = classify(P, raw, key)
    res = {"rows": rows, "q": {}}
    want = sorted({(r["b"], r["c"]) for r in rows if r["st"] in ("none", "gap")})
    if TASK in BRANDS:
        want = [x for x in want if x[0] == TASK]
    kws = []
    for b, c in want:
        mdl = pf._mq(b, c) if hasattr(pf, "_mq") else seg(c)
        for kw in ([pf._hoka_q(c)] if b == "호카" else [c]) + [mdl]:
            if kw and (b, kw) not in kws:
                kws.append((b, kw))
    t0 = time.time()
    for b, kw in kws:
        if time.time() - t0 > 60 * 11:
            res["cut"] = True; break
        e = {}
        for lab, fn in (("29cm", q29), ("art", qart), ("smk", qsmk)):
            try:
                e[lab] = fn(kw)
            except Exception as ex:
                e[lab] = {"err": f"{type(ex).__name__}: {str(ex)[:150]}"}
        res["q"][f"{b}|{kw}"] = e
    return res


def tls():
    """hoka.co.kr 인증서 진단 — 공개 정보(인증서 사슬)만 평문으로"""
    import ssl, socket
    for host in ("hoka.co.kr", "www.hoka.co.kr"):
        print(f"--- {host}")
        try:
            r = requests.get(f"https://{host}/robots.txt", headers={"User-Agent": pf.UA}, timeout=20)
            print("  requests 기본 검증: HTTP", r.status_code, "len", len(r.content))
        except Exception as e:
            print("  requests 기본 검증 오류:", type(e).__name__, str(e)[:300])
        try:
            p = subprocess.run(["openssl", "s_client", "-connect", f"{host}:443", "-servername", host, "-showcerts"], input=b"", capture_output=True, timeout=30)
            txt = p.stdout.decode("latin1")
            for ln in txt.splitlines():
                if re.match(r"\s*\d+ s:|\s*i:|\s*a:|\s*v:|Verify return code|Verification|depth=|verify error", ln):
                    print("  ", ln.strip()[:200])
            certs = re.findall(r"-----BEGIN CERTIFICATE-----.+?-----END CERTIFICATE-----", txt, re.S)
            print("  인증서 수:", len(certs))
            if certs:
                q = subprocess.run(["openssl", "x509", "-noout", "-subject", "-issuer", "-dates", "-ext", "subjectAltName,authorityInfoAccess"], input=certs[0].encode(), capture_output=True, timeout=20)
                print("  ", q.stdout.decode()[:1200])
                aia = re.search(r"CA Issuers - URI:(\S+)", q.stdout.decode())
                if aia:
                    u = aia.group(1)
                    try:
                        der = requests.get(u, headers={"User-Agent": pf.UA}, timeout=20).content
                        cv = subprocess.run(["openssl", "x509", "-inform", "DER", "-outform", "PEM"], input=der, capture_output=True, timeout=20)
                        pem = cv.stdout.decode() if cv.returncode == 0 else der.decode("latin1")
                        print("  AIA 중간 인증서:", u, "PEM" if "BEGIN" in pem else "읽기 실패")
                        s2 = subprocess.run(["openssl", "x509", "-noout", "-subject", "-issuer", "-dates", "-fingerprint", "-sha256"], input=pem.encode(), capture_output=True)
                        print("  ", s2.stdout.decode()[:600])
                        import certifi
                        bundle = tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False)
                        bundle.write(open(certifi.where()).read() + "\n" + pem); bundle.close()
                        for ua_lab, ua in (("지금 이름", pf.UA), ("옛 이름", pf.OLD_UA)):
                            try:
                                r = requests.get(f"https://{host}/robots.txt", headers={"User-Agent": ua}, timeout=20, verify=bundle.name, allow_redirects=False)
                                print(f"  중간 인증서 추가 검증 robots.txt({ua_lab}): HTTP", r.status_code, r.headers.get("Location", ""))
                                if r.status_code == 200 and ua_lab == "지금 이름":
                                    print("   robots.txt:\n" + "\n".join("     " + x for x in r.text.splitlines()[:60]))
                                h = requests.get(f"https://{host}/", headers={"User-Agent": ua}, timeout=25, verify=bundle.name, allow_redirects=False)
                                body = h.text
                                sig = [k for k in ("cafe24", "godomall", "godo", "shopify", "makeshop", "sixshop", "imweb", "wisa", "NHN", "salesforce", "demandware", "magento", "next", "Captcha", "challenge", "cloudflare") if k.lower() in body.lower()]
                                print(f"  첫 화면({ua_lab}): HTTP", h.status_code, h.headers.get("Location", ""), "len", len(body), "server", h.headers.get("Server"), "표식", sig)
                                links = sorted(set(re.findall(r'href="(/[^"#?]{1,60}(?:\?[^"#]{0,60})?)"', body)))[:60]
                                print("   링크 일부:", links)
                                frm = re.findall(r"<form[^>]*>", body)[:5]
                                print("   form:", [f[:200] for f in frm])
                            except Exception as e:
                                print(f"  중간 인증서 추가 검증({ua_lab}) 오류:", type(e).__name__, str(e)[:300])
                    except Exception as e:
                        print("  AIA 받기 오류:", type(e).__name__, str(e)[:200])
        except Exception as e:
            print("  openssl 오류:", type(e).__name__, str(e)[:200])


def main():
    if TASK == "tls":
        tls(); return
    raw, tok = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    key = hashlib.pbkdf2_hmac("sha256", tok.encode(), b"kr-none|v1", pf.KR_NONE_ITER, 32)
    pf._QUIET[0] = True
    enc_out(diag(raw, key))


if __name__ == "__main__":
    import requests
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
