# 임시 시험(병합 안 함 · PR 전에 지움): 188차 — 호카 새 국내 공식몰 상품 페이지 품번·정가 칸, 29CM 판매자 칸 모양(결과는 암호화)
# 우리 봇 이름(price_fetch get) · robots.txt 준수 · 봇 확인 화면이면 멈춤(우회 없음) · 번호 훑기 없음(사이트맵에 적힌 상품 주소만)
import base64, collections, json, os, re, subprocess, tempfile, time, traceback, urllib.parse, urllib.request, zlib
import price_fetch as pf

PUB = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe_kr13.pub")).read()
TASK = os.environ.get("PROBE_TASK", "all")
NK = lambda s: re.sub(r"[^0-9A-Z]", "", str(s or "").upper())
HK = "https://hokakorea.co.kr"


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


def rsc_text(html):
    """Next.js 앱 라우터 화면 자료(self.__next_f.push([1,"…"]))를 풀어 한 글로"""
    parts = []
    for m in re.finditer(r'self\.__next_f\.push\(\[\d+,\s*"((?:[^"\\]|\\.)*)"\]\)', html):
        try:
            parts.append(json.loads('"' + m.group(1) + '"'))
        except ValueError:
            pass
    return "".join(parts)


def ctx(s, rx, n=25, w=220):
    out = []
    for m in re.finditer(rx, s):
        out.append(s[max(0, m.start() - w):m.end() + w])
        if len(out) >= n:
            break
    return out


def hoka(raw):
    codes = sorted({str(it.get("code") or "").strip().upper() for it in raw or [] if isinstance(it, dict)
                    and pf._SKU_AL.get(pf._SKU_KEY(str(it.get("brand") or ""))) == "호카"})
    sell = sorted({str(it.get("code") or "").strip().upper() for it in raw or [] if isinstance(it, dict)
                   and pf._SKU_AL.get(pf._SKU_KEY(str(it.get("brand") or ""))) == "호카" and str(it.get("status") or "").lower() != "planned"})
    o = {"n_erp": len(codes), "n_erp_sell": len(sell)}
    us = list(pf._sm_walk([HK + "/sitemap.xml"], "hokakorea.co.kr", "/", max_maps=5, budget=60))
    prods = [u for u in us if re.fullmatch(r"https://hokakorea\.co\.kr/products/\d+", u)]
    o["n_prod_urls"] = len(prods)
    o["other_urls"] = [u for u in us if u not in prods][:80]
    pages = []
    t0 = time.time()
    for i, u in enumerate(prods):
        if time.time() - t0 > 600:
            o["cut"] = i; break
        try:
            r = pf.get(u)
        except Exception as e:
            pages.append({"u": u, "err": str(e)[:200]}); continue
        h = r.text
        rs = rsc_text(h)
        full = h + "\n" + rs
        title = re.search(r"(?is)<title[^>]*>(.*?)</title>", h)
        ogt = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{1,200})"', h)
        m7 = collections.Counter(re.findall(r"(?<![0-9])(1\d{6})(?![0-9])", full))
        m7c = collections.Counter(re.findall(r"(?<![0-9])(1\d{6}[-_ ]?[A-Z]{2,5})(?![A-Z])", full))
        keys = collections.Counter(re.findall(r'"([A-Za-z_]*(?:[Pp]rice|[Aa]mt|[Aa]mount|[Cc]ode|[Ss]ku|[Ss]tyle|[Cc]olor|[Mm]odel)[A-Za-z_]*)"\s*:', rs))
        p = {"u": u, "st": r.status_code, "len": len(h), "rs_len": len(rs), "title": title.group(1).strip()[:120] if title else None,
             "og": ogt.group(1)[:120] if ogt else None, "m7": m7.most_common(8), "m7c": m7c.most_common(12), "keys": keys.most_common(40),
             "erp_hit": sorted(c for c in codes if NK(c) and NK(c) in NK(full))[:20],
             "erp_model_hit": sorted({re.split(r"[-_]", c)[0] for c in codes if re.split(r"[-_]", c)[0] in full})[:20],
             "ld": len(re.findall(r"application/ld\+json", h))}
        if i < 2:
            p["ctx_price"] = ctx(rs or h, r'"[A-Za-z_]*[Pp]rice[A-Za-z_]*"\s*:', n=30, w=160)
            p["ctx_code"] = ctx(rs or h, r"(?<![0-9])1\d{6}(?![0-9])", n=20, w=200)
            p["rs_head"] = rs[:3000]
            p["html_body_text"] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<script.*?</script>", " ", h)))[:3000]
        pages.append(p)
    o["pages"] = pages
    allhit = set(); allm = set()
    for p in pages:
        allhit |= set(p.get("erp_hit") or []); allm |= set(p.get("erp_model_hit") or [])
    o["erp_hit_total"] = len(allhit); o["erp_hit_sell"] = len(allhit & set(sell)); o["erp_model_total"] = len(allm)
    o["erp_models"] = len({re.split(r"[-_]", c)[0] for c in codes})
    o["erp_hit_codes"] = sorted(allhit)
    return o


def r29():
    P = json.load(open("docs/prices.json"))
    out = []
    byb = collections.defaultdict(list)
    for it in P.get("items") or []:
        kr = ((it.get("m") or {}).get("KR") or {})
        if kr.get("shop") == "29cm" and kr.get("url"):
            byb[it.get("brand")].append((kr.get("obs_date") or "", kr.get("url")))
    for b in ("뉴발란스", "아디다스", "어그"):
        for d_, u in sorted(byb[b], reverse=True)[:2]:
            try:
                h = pf.get(u).text
                sm = re.search(r'<td[^>]*data-stn-id="[^"]*_상호명"[^>]*>\s*([^<]{1,60}?)\s*<', h)
                out.append({"b": b, "obs": d_, "u": u, "len": len(h), "seller": sm.group(1) if sm else None,
                            "stn": re.findall(r'data-stn-id="([^"]{1,60})"', h)[:30],
                            "ctx": ctx(h, r"상호", n=6, w=260), "ctx2": ctx(h, r"판매자", n=6, w=200),
                            "title": (re.search(r"(?is)<title[^>]*>(.*?)</title>", h) or [None, None])[1]})
            except Exception as e:
                out.append({"b": b, "u": u, "err": str(e)[:200]})
    return out


def main():
    t0 = time.time()
    res = {"task": TASK}
    raw = erp_list()
    res["erp_ok"] = raw is not None
    try:
        if TASK in ("all", "hoka"):
            res["hoka"] = hoka(raw)
        if TASK in ("all", "r29"):
            res["r29"] = r29()
    except Exception:
        res["err"] = traceback.format_exc()[-1500:]
    res["secs"] = round(time.time() - t0)
    print(f"끝 · {res['secs']}초")
    enc_out(res)


if __name__ == "__main__":
    main()
