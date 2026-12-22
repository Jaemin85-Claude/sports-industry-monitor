# 임시 시험(병합 안 함 · PR 전에 지움): 108차 — 새 국내 공식 채널 후보(코오롱몰 브랜드관 · 29CM 폴로 랄프로렌 · 에코 글로벌 한국어) 품번 대조(결과는 암호화)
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

SNAPS = [("prev", "4a211723c132e62bb400e48b0929e21b2047cdeb"), ("now", "cd841f083caccc9e24bf6d1c03c01dfc79b5d487")]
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


def N(s):
    return re.sub(r"[^0-9A-Z]", "", str(s or "").upper())

KOLON = "https://www.kolonmall.com"
HALLS = {"SPORTY AND RICH": ["/Brands/SPORTYRICH"], "OAKLEY": ["/Brands/OAKLEYEYEWEAR", "/Brands/OAKLEY"], "RAB": ["/Brands/rab"],
         "CALVIN KLEIN": ["/Brands/CalvinKleinUnderwear", "/Brands/CalvinKleinJeans"]}
NOTICE = re.compile(r"(수입(?:자|원|사|처)|판매자|상호(?:명)?|제조(?:자|사|원)|사업자)[^<]{0,6}</[^>]+>\s*<[^>]+>\s*([^<]{1,80})")


def kolon_list(path, maxp=6):
    dec = json.JSONDecoder(); rows, total, keys = [], None, set()
    for page in range(1, maxp + 1):
        t = pf.get(KOLON + path + (f"?page={page}" if page > 1 else "")).text.replace('\\"', '"')
        res = None
        for mm in re.finditer(r'"productSearchCodes":\s*', t):
            try:
                d, _ = dec.raw_decode(t, mm.end())
            except ValueError:
                continue
            if isinstance(d, dict) and isinstance(d.get("results"), list):
                res = d; break
        if res is None:
            return rows, total, keys, f"p{page} 상품 자료 없음"
        if page == 1:
            total = (res.get("page") or {}).get("totalCount")
        new = 0
        for r_ in res["results"]:
            if isinstance(r_, dict):
                keys |= set(r_.keys()); rows.append(r_); new += 1
        time.sleep(3)
        if not new or (total and len(rows) >= int(total)):
            break
    return rows, total, keys, None


def flat(x):
    if isinstance(x, dict):
        return " ".join(flat(v) for v in x.values())
    if isinstance(x, list):
        return " ".join(flat(v) for v in x)
    return str(x)


def main():
    raw, tok = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    erp = collections.defaultdict(list)
    for it in raw:
        if isinstance(it, dict) and str(it.get("status") or "").lower() != "planned":
            erp[str(it.get("brand") or "").strip().upper()].append(str(it.get("code") or ""))
    out = {"erp_n": {b: len(erp.get(b, [])) for b in list(HALLS) + ["POLO RALPH LAUREN", "ECCO"]},
           "erp_shape": {b: sorted({re.sub(r"[A-Z]", "A", re.sub(r"[0-9]", "9", c.upper())) for c in erp.get(b, [])})[:8] for b in list(HALLS) + ["POLO RALPH LAUREN", "ECCO"]}}
    # A. 코오롱몰 브랜드관
    for b, paths in HALLS.items():
        codes = [c for c in erp.get(b, []) if c]
        for path in paths:
            r = {"path": path}
            try:
                rows, total, keys, err = kolon_list(path)
                r.update({"total": total, "n": len(rows), "keys": sorted(keys)[:40], "err": err,
                          "brands": collections.Counter(str(x.get("supplierBrandName") or "") for x in rows).most_common(5),
                          "names": [str(x.get("name") or "")[:90] for x in rows[:8]],
                          "codes_k": [str(x.get("code") or "") for x in rows[:5]]})
                blob = {N(flat(x)): x for x in rows}
                hit = []
                for c in codes:
                    full = N(c); sty = N(re.split(r"[-./ ]", c.strip())[0])
                    f1 = [k for k in blob if full and full in k]
                    f2 = [k for k in blob if len(sty) >= 5 and sty in k]
                    if f1 or f2:
                        x = blob[(f1 or f2)[0]]
                        hit.append({"c": c, "how": "full" if f1 else "style", "name": str(x.get("name") or "")[:90], "k": x.get("code"),
                                    "p": (x.get("price") or {}).get("price"), "w": (x.get("price") or {}).get("wishPrice")})
                r["hit"] = hit; r["hit_n"] = len(hit); r["erp_n"] = len(codes)
                if rows:
                    k0 = str(rows[0].get("code") or "")
                    try:
                        h = pf.get(KOLON + path.split("/List")[0] + "/Product/" + k0).text
                        r["notice"] = [(a, re.sub(r"\s+", " ", v).strip()) for a, v in NOTICE.findall(h)][:12]
                        r["page_codes_hit"] = [c for c in codes if N(c) and N(c) in N(h)][:5]
                    except Exception as e:
                        r["notice_err"] = f"{type(e).__name__}: {str(e)[:120]}"
            except Exception as e:
                r["err"] = f"{type(e).__name__}: {str(e)[:160]}"
            out.setdefault("kolon", {}).setdefault(b, []).append(r)
            time.sleep(2)
    # B. 29CM 폴로 랄프로렌 — 브랜드관·판매자 · ERP 품번 검색
    r29 = {}
    try:
        for kw in ("폴로 랄프로렌", "POLO RALPH LAUREN"):
            d = pf._json(pf.get(pf.R29_SEARCH.format(urllib.parse.quote(kw))))
            its = [it for it in (d.get("data") or []) if isinstance(it, dict)]
            r29.setdefault("halls", collections.Counter()).update(f"{it.get('frontBrandNameEng')}|{it.get('frontBrandNo')}" for it in its)
            r29.setdefault("names", []).extend(str(it.get("itemName") or "")[:90] for it in its[:10])
            r29.setdefault("items", []).extend(str(it.get("itemNo")) for it in its if "RALPH" in str(it.get("frontBrandNameEng") or "").upper())
            time.sleep(2)
        r29["halls"] = r29["halls"].most_common(8)
        codes = [c for c in erp.get("POLO RALPH LAUREN", []) if c]
        sh = []
        for c in codes[:10]:
            d = pf._json(pf.get(pf.R29_SEARCH.format(urllib.parse.quote(c.strip()))))
            its = [it for it in (d.get("data") or []) if isinstance(it, dict)]
            sh.append({"c": c, "n": len(its), "ralph": [str(it.get("itemName") or "")[:80] for it in its if "RALPH" in str(it.get("frontBrandNameEng") or "").upper()][:3]})
            time.sleep(2)
        r29["code_search"] = sh
        pages = []
        for no in list(dict.fromkeys(r29["items"]))[:6]:
            h = pf.get(f"{pf.R29_WWW}/products/{no}").text
            sm = re.search(r'<td[^>]*data-stn-id="[^"]*_상호명"[^>]*>\s*([^<]{1,60}?)\s*<', h)
            ld = [n for n in pf._ld_nodes(h) if "product" in pf._types(n)]
            pages.append({"no": no, "seller": sm.group(1) if sm else None, "name": str((ld[0] if ld else {}).get("name") or "")[:90],
                          "sku": str((ld[0] if ld else {}).get("sku") or "")[:40], "mpn": str((ld[0] if ld else {}).get("mpn") or "")[:40],
                          "erp_in_page": [c for c in codes if N(c) and N(c) in N(h)][:3],
                          "style_like": sorted(set(re.findall(r"(?<![0-9A-Z])(?:7\d{8,11}|[A-Z]{4,6}[0-9A-Z]{6,12})(?![0-9A-Z])", h.upper())))[:12]})
            time.sleep(2)
        r29["pages"] = pages
    except Exception as e:
        r29["err"] = f"{type(e).__name__}: {str(e)[:200]}"
    out["r29_prl"] = r29
    # C. 에코 글로벌 한국어 페이지
    ec = {}
    try:
        u = "https://global.ecco.com/ko-kr/men/product-types/shoes/track+25+men%27s-831714-51052"
        h = pf.get(u).text
        ec = {"kb": len(h) // 1000, "won": len(re.findall(r"₩|원", h)), "krw": "KRW" in h, "price": re.findall(r'"price"\s*:\s*"?([0-9.,]+)', h)[:4],
              "cur": re.findall(r'"priceCurrency"\s*:\s*"([A-Z]{3})"', h)[:3]}
    except Exception as e:
        ec = {"err": f"{type(e).__name__}: {str(e)[:200]}"}
    out["ecco_global"] = ec
    enc_out(out)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
