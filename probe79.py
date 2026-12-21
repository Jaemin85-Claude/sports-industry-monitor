# 임시 시험(병합 안 함 · PR 전에 지움): 79차 — 아직 시험 안 한 국내 공식몰(롬앤·스케쳐스·쿠레주·파라점퍼스·보테가)·29CM(챔피언·오로라) 품번 찾기(결과는 암호화)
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
T_END = time.time() + 11 * 60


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
def tag(u):
    return "|".join(x[:120] for x in re.findall(r"<title[^>]*>([^<]{0,160})", u or "", re.I)[:1])


def bot_marks(t):
    return [k for k in ("Just a moment", "Client Challenge", "Access Denied", "captcha", "_fs-ch-", "cf-chl", "px-captcha", "Pardon Our Interruption") if k.lower() in (t or "").lower()]


def rob_lines(txt):
    out, keep = [], False
    for ln in (txt or "").splitlines():
        s = ln.split("#", 1)[0].strip()
        if not s:
            continue
        if s.lower().startswith("user-agent"):
            keep = s.split(":", 1)[1].strip() in ("*", pf.BOT, pf.OLD_BOT)
        if keep or s.lower().startswith("user-agent") or s.lower().startswith("sitemap"):
            out.append(s[:160])
    return out[:60]


PLAT = {"cafe24": r"cafe24|ec-base|/product/search\.html", "godo": r"godomall|goods_view\.php", "shopify": r"cdn\.shopify\.com|Shopify\.theme",
        "makeshop": r"makeshop", "sfcc": r"demandware|dwvar_|/on/demandware", "next": r"__NEXT_DATA__", "magento": r"Magento|mage/cookies", "wisa": r"wisa|/shop/detail\.php"}


def shapes(cs):
    return dict(collections.Counter(re.sub(r"[0-9]", "9", re.sub(r"[A-Z]", "A", c)) for c in cs).most_common(6))


def page_info(t, codes):
    return {"title": tag(t), "len": len(t or ""), "codes_in": [c for c in codes if KEY(c) in KEY(t or "")][:3],
            "mdl_in": [c for c in codes if len(KEY(re.split(r"[-_. ]", c)[0])) >= 4 and KEY(re.split(r"[-_. ]", c)[0]) in KEY(t or "")][:3],
            "ld": re.findall(r'"(?:sku|mpn|productID|price|priceCurrency)"\s*:\s*"?([^",}]{1,60})', t or "")[:10],
            "lbl": sn(re.sub(r"<script.*?</script>", " ", t or "", flags=re.S), r"(상품코드|모델명|모델|품번|스타일|Style|Article|자체상품코드|제품번호)", 5, 140, 10)}


def disc(b, base, codes):
    host = urllib.parse.urlsplit(base).netloc
    gap(host)
    e = {"n": len(codes), "shape": shapes(codes)}
    try:
        r = pf.requests.get(f"https://{host}/robots.txt", headers=pf.HDR, timeout=20)
        e["rob"] = [r.status_code] + rob_lines(r.text)[:20]
        sm = re.findall(r"(?im)^sitemap:\s*(\S+)", r.text or "") if r.status_code == 200 else []
    except Exception as ex:
        e["rob"] = [f"{type(ex).__name__}: {str(ex)[:80]}"]; sm = []
    t, fin, st = T(base + "/")
    e["home"] = [st, (fin or "")[:120], len(t or ""), tag(t), bot_marks(t)]
    e["plat"] = [k for k, rx in PLAT.items() if re.search(rx, t or "", re.I)]
    e["links"] = list(dict.fromkeys(re.findall(r'href="([^"]*(?:/product[s]?/|/goods|/p/|detail)[^"]{0,90})"', t or "")))[:6]
    e["search_links"] = list(dict.fromkeys(re.findall(r'(?:action|href)\s*=\s*["\']([^"\']*(?:search|Search)[^"\']{0,90})', t or "")))[:6]
    if not t or bot_marks(t):
        return e
    # 사이트맵(robots.txt에 적힌 것 · 없으면 /sitemap.xml) — 주소에 품번이 있는지
    try:
        idx = pf._sm_walk(sm or [f"https://{host}/sitemap.xml"], host, "/", max_maps=12, budget=70)
        urls = list(idx)
        K = {KEY(u.rsplit("/", 2)[-1] + u.rsplit("/", 2)[-2]) for u in urls}
        joined = " ".join(KEY(u) for u in urls)
        e["sm"] = {"n": len(urls), "partial": getattr(idx, "partial", None), "samp": urls[:4],
                   "code_hits": [c for c in codes if KEY(c) in joined][:10], "mdl_hits": [c for c in codes if len(KEY(re.split(r"[-_. ]", c)[0])) >= 4 and KEY(re.split(r"[-_. ]", c)[0]) in joined][:10]}
        prod = [u for u in urls if re.search(r"/product|/goods|/p/|/products/|detail|\.html", u)][:2]
        e["sm_pages"] = []
        for u in prod:
            if time.time() > T_END - 120:
                break
            pt, pfn, pst = T(u)
            e["sm_pages"].append([pst, u[-90:], page_info(pt, codes)])
    except Exception as ex:
        e["sm_err"] = f"{type(ex).__name__}: {str(ex)[:120]}"
    # 검색
    pats = [base + "/product/search.html?keyword={}"] if "cafe24" in e["plat"] else []
    pats += [base + "/search?q={}", base + "/search?keyword={}", base + "/goods/goods_search.php?keyword={}"]
    for c in codes[:3]:
        for p in pats:
            if time.time() > T_END - 120:
                break
            u = p.format(urllib.parse.quote(c))
            ok = pf.robots_ok(u)
            if not ok[0]:
                e.setdefault("q", []).append([p[-40:], "robots"]); continue
            tt, ff, ss = T(u)
            ee = [p[-40:], ss, len(tt or ""), KEY(c) in KEY(tt or ""), KEY(re.split(r"[-_. ]", c)[0]) in KEY(tt or ""),
                  bool(re.search(r"검색\s*결과가\s*없|결과가 없습니다|일치하는 정보가 없|No results|0 results", tt or "", re.I))]
            if "cafe24" in e["plat"] and "/product/search" in p:
                ls = list(dict.fromkeys(re.findall(r'href="(/product/[^"]+?/\d+/)', tt or "")))
                ee.append(len(ls))
                for l in ls[:1]:
                    pt, pfn, pst = T(base + l)
                    pi = page_info(pt, [c])
                    try:
                        full, ex = pf.cafe24_full(pt or ""); pi["pr"] = [full, ex.get("cur_price")]
                    except Exception as e2:
                        pi["pr"] = f"{type(e2).__name__}: {str(e2)[:60]}"
                    ee.append(pi)
            e.setdefault("q", []).append(ee)
    return e


def r29(b, codes):
    e = {"n": len(codes), "shape": shapes(codes), "q": []}
    for c in codes[:8]:
        if time.time() > T_END - 120:
            break
        try:
            d = json.loads(pf.get(pf.R29_SEARCH.format(urllib.parse.quote(c))).text)
        except Exception as ex:
            e["q"].append([f"{type(ex).__name__}: {str(ex)[:80]}"]); continue
        its = d.get("data") or []
        hits = [[it.get("frontBrandNameEng"), it.get("frontBrandNo"), it.get("itemNo"), it.get("consumerPrice"), it.get("sellPrice"), (it.get("itemName") or "")[:80]]
                for it in its if isinstance(it, dict) and KEY(c) in KEY(it.get("itemName"))]
        mh = [[it.get("frontBrandNameEng"), it.get("frontBrandNo"), (it.get("itemName") or "")[:60]] for it in its
              if isinstance(it, dict) and len(KEY(re.split(r"[-_. ]", c)[0])) >= 4 and KEY(re.split(r"[-_. ]", c)[0]) in KEY(it.get("itemName"))]
        ee = {"c": c, "n": len(its), "hit": hits[:4], "mhit": mh[:3]}
        if hits:
            pt, pfn, pst = T(f"{pf.R29_WWW}/products/{hits[0][2]}")
            ee["seller"] = sn(re.sub(r"<[^>]+>", " ", pt or ""), r"(상호명|판매자|수입자|수입원|제조자|제조국)", 6, 90, 5)
            ee["ld"] = re.findall(r'"(?:price|priceCurrency|name)"\s*:\s*"?([^",}]{1,60})', pt or "")[:6]
        e["q"].append(ee)
    return e


def main():
    t0 = time.time()
    U = erp_unc() or {}
    o = {"task": TASK, "n_unc_brands": len(U)}
    if TASK == "t1":
        for b, base in (("ROM&ND", "https://romand.co.kr"), ("SKECHERS", "https://www.skechers.co.kr"), ("COURREGES", "https://courreges.kr")):
            try:
                o[b] = disc(b, base, U.get(H(b), []))
            except Exception:
                o[b + "_err"] = traceback.format_exc()[-600:]
    else:
        for b, base in (("PARAJUMPERS", "https://www.parajumpers.it/kr/en"), ("BOTTEGA VENETA", "https://www.bottegaveneta.com/ko-kr")):
            try:
                o[b] = disc(b, base, U.get(H(b), []))
            except Exception:
                o[b + "_err"] = traceback.format_exc()[-600:]
        for b in ("CHAMPION", "AURORA", "SOREL", "DICKIES", "JANSPORT", "47 BRAND", "KENZO"):
            try:
                o["r29_" + b] = r29(b, U.get(H(b), []))
            except Exception:
                o["r29_" + b + "_err"] = traceback.format_exc()[-600:]
    o["secs"] = int(time.time() - t0)
    enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
