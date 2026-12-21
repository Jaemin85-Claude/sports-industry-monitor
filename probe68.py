# 임시 시험(병합 안 함 · PR 전에 지움): 68차 — 큰 판매처 robots.txt 다시 확인 · 작은 브랜드 국내 공식몰 품번 꼴(결과는 암호화)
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


def t1():
    o = {}
    HOSTS = {"musinsa": ("https://www.musinsa.com", ["/products/4000000", "/search/goods?keyword=a", "/brand/nike", "/app/goods/4000000"]),
             "ssf": ("https://www.ssfshop.com", ["/public/goods/detail/GM0000000000", "/Search?keyword=a", "/BEAKER/main"]),
             "lf": ("https://www.lfmall.co.kr", ["/p2/products/12345", "/app/product/12345", "/search?keyword=a"]),
             "handsome": ("https://www.thehandsome.com", ["/ko/PM/productDetail/A1", "/ko/s/search?text=a"]),
             "sivillage": ("https://www.sivillage.com", ["/goods/initDetailGoods.siv?goods_no=1", "/search/initSearch.siv?searchTerm=a"]),
             "wconcept": ("https://www.wconcept.co.kr", ["/Product/301234567", "/Search?keyword=a"]),
             "ssg": ("https://www.ssg.com", ["/item/itemView.ssg?itemId=1", "/search.ssg?query=a"]),
             "kurly": ("https://www.kurly.com", ["/goods/5000000", "/search?sword=a"]),
             "kurlyapi": ("https://api.kurly.com", ["/showroom/v2/goods/5000000"]),
             "lotteon": ("https://www.lotteon.com", ["/p/product/LO1", "/search/search/search.ecn?render=search&q=a"]),
             "11st": ("https://www.11st.co.kr", ["/products/1", "/browsing/BestSeller.tmall"]),
             "hmall": ("https://www.hmall.com", ["/pd/pda/itemPtc?slitmCd=1"]),
             "thehyundai": ("https://www.thehyundai.com", ["/front/pda/itemPtc.thd?slitmCd=1"]),
             "akmall": ("https://www.akmall.com", ["/goods/GoodsDetail.do?goods_id=1"]),
             "idlook": ("https://www.idlookmall.com", ["/product/1"]),
             "apckorea": ("https://www.apc-korea.com", ["/product/detail.html?product_no=1"]),
             "worksout": ("https://www.worksout.co.kr", ["/product/1"]),
             "carhartt": ("https://www.carhartt-wip.co.kr", ["/product/1"])}
    for k, (base, paths) in HOSTS.items():
        e = {}
        try:
            r = pf.requests.get(base + "/robots.txt", headers=pf.HDR, timeout=20, allow_redirects=False)
            e["rob"] = [r.status_code, len(r.content), rob_lines(r.text if r.status_code == 200 else "")]
        except Exception as ex:
            e["rob"] = [None, f"{type(ex).__name__}"]
        e["ok"] = {p: pf.robots_ok(base + p) for p in ["/"] + paths}
        o[k] = e
    # 새로 시험하는 공식몰(우리 봇 이름 · 처음 접속이라 지금 이름만)
    NEW = {"dior": "https://www.dior.com/ko_kr", "gucci": "https://www.gucci.com/kr/ko/", "ferragamo": "https://www.ferragamo.com/shop/kor/ko",
           "deus": "https://www.deuskorea.com/", "noah": "https://noahkr.com/", "sorel": "https://www.sorel.co.kr/", "dickies": "https://www.dickieskorea.com/"}
    for k, u in NEW.items():
        e = {"robots_ok": pf.robots_ok(u)}
        if e["robots_ok"][0]:
            t, fin, st = T(u)
            e["home"] = [st, fin, len(t or ""), tag(t), bot_marks(t)]
            if t:
                e["prod_links"] = list(dict.fromkeys(re.findall(r'href="([^"]*(?:/product[s]?/|/pr/|/p/|productDetail|detail\.html)[^"]{0,140})"', t)))[:8]
                e["krw"] = len(re.findall(r"[0-9]{1,3}(?:,[0-9]{3})+\s*원|₩\s*[0-9]", t))
        o["new_" + k] = e
    return o


def t2():
    U = erp_unc() or {}
    o = {"n_unc": {k: len(v) for k, v in U.items()}}
    # ---- LOWA (메드아웃도어 카페24)
    try:
        gap("medoutdoorshop.com")
        codes = U.get(H("LOWA"), [])
        links = []
        for pg in range(1, 6):
            t, fin, st = T(f"https://medoutdoorshop.com/category/%EB%A1%9C%EB%B0%94/683/?page={pg}")
            ls = list(dict.fromkeys(re.findall(r'href="(/product/[^"]+?/\d+/)(?:category/[^"]*)?"', t or "")))
            o.setdefault("lowa_lists", []).append([pg, st, len(t or ""), len(ls)])
            new = [x for x in ls if x not in links]
            if not new:
                break
            links += new
        pages = []
        for l in links[:45]:
            t, fin, st = T("https://medoutdoorshop.com" + l)
            if not t:
                pages.append({"u": l, "st": st}); continue
            name = (re.search(r'<meta\s+property="og:title"\s+content="([^"]+)"', t) or [None, ""])[1]
            six = list(dict.fromkeys(re.findall(r"(?<![0-9])(\d{6})(?![0-9])", re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S))))[:12]
            lbl = sn(t, r"(상품코드|모델명|품번|제품번호|아티클|Article|자체상품코드)", 4, 160, 20)
            try:
                full, ex = pf.cafe24_full(t); pr = [full, ex.get("cur_price")]
            except Exception as e2:
                pr = [f"{type(e2).__name__}: {str(e2)[:80]}"]
            pages.append({"u": l, "st": st, "name": name, "six": six, "lbl": lbl, "pr": pr})
        o["lowa_pages"] = pages
        allt = " ".join(json.dumps(p, ensure_ascii=False) for p in pages)
        o["lowa_hits"] = {c: [c.split("-")[0] in allt, any(c.split("-")[0] in json.dumps(p) and c.split("-")[-1] in (p.get("name") or "") for p in pages)] for c in codes}
    except Exception:
        o["lowa_err"] = traceback.format_exc()[-800:]
    # ---- SUPERGA (카페24 사이트맵 주소 끝 품번)
    try:
        gap("www.superga.co.kr"); gap("superga.co.kr")
        codes = U.get(H("SUPERGA"), [])
        idx = pf._sm_walk(["https://www.superga.co.kr/sitemap.xml"], "www.superga.co.kr", "/product/", budget=60)
        if not idx:
            idx = pf._sm_walk(["https://superga.co.kr/sitemap.xml"], "superga.co.kr", "/product/", budget=60)
        slugs = [urllib.parse.unquote(urllib.parse.urlsplit(u).path) for u in idx]
        tails = [re.findall(r"([a-z]\d{2}[a-z0-9]{4,6})([a-z0-9]{2,4})/\d+/?$", s, re.I) for s in slugs]
        o["superga"] = {"n": len(slugs), "partial": idx.partial, "samp": slugs[:6], "tails": [t[0] if t else None for t in tails[:20]],
                        "n_tail": sum(1 for t in tails if t), "hits": {c: [KEY(c) in KEY(" ".join(slugs)), KEY(c.split("-")[0]) in KEY(" ".join(slugs))] for c in codes}}
        if slugs:
            t, fin, st = T("https://www.superga.co.kr" + urllib.parse.quote(slugs[0]))
            try:
                full, ex = pf.cafe24_full(t or ""); o["superga"]["pr0"] = [full, ex.get("cur_price")]
            except Exception as e2:
                o["superga"]["pr0"] = [st, f"{type(e2).__name__}: {str(e2)[:80]}"]
            o["superga"]["code_lbl"] = sn(t, r"(상품코드|모델명|품번|자체상품코드|스타일)", 4, 160, 20)
    except Exception:
        o["superga_err"] = traceback.format_exc()[-800:]
    # ---- DEUTER (카페24 모델 검색 · 한 페이지 여러 색상)
    try:
        gap("www.deuterkorea.co.kr")
        codes = U.get(H("DEUTER"), [])
        dd = []
        for c in codes:
            mdl = c.split("-")[0]
            r = pf.get(f"https://www.deuterkorea.co.kr/product/search.html?banner_action=&keyword={mdl}")
            ls = list(dict.fromkeys(re.findall(r'href="(/product/[^"]+?/\d+/)', r.text or "")))
            e = {"st": r.status_code, "n": len(ls), "empty": pf._cafe24_empty(r)}
            for l in ls[:3]:
                t, fin, st = T("https://www.deuterkorea.co.kr" + l)
                opts = re.findall(r"<option[^>]*>([^<]{1,80})</option>", t or "")
                try:
                    full, ex = pf.cafe24_full(t or ""); pr = [full, ex.get("cur_price"), ex.get("lst")]
                except Exception as e2:
                    pr = [f"{type(e2).__name__}: {str(e2)[:100]}"]
                e.setdefault("pages", []).append({"u": l, "st": st, "title": tag(t), "opts": opts[:20], "col_in_opts": any(c.split("-")[-1] in x for x in opts),
                                                  "col_in_page": c.split("-")[-1] in (t or ""), "mdl_in_title": mdl in tag(t), "pr": pr,
                                                  "lbl": sn(t, r"(소비자가|판매가|상품코드|모델)", 5, 140, 10)})
            dd.append(e)
        o["deuter"] = dd
    except Exception:
        o["deuter_err"] = traceback.format_exc()[-800:]
    # ---- ALTRA (카페24 사이트맵 상품 페이지 전부 — 글로벌 품번 AL0A… 찾기)
    try:
        gap("www.altra.co.kr")
        codes = U.get(H("ALTRA"), [])
        idx = pf._sm_walk(["https://www.altra.co.kr/sitemap.xml"], "www.altra.co.kr", "/product/", budget=40)
        al, pgs = collections.Counter(), []
        for u in list(idx)[:70]:
            if time.time() > T_END - 300:
                break
            t, fin, st = T(u)
            g = re.findall(r"\bAL0A[0-9A-Z]{4,}\b", t or "", re.I)
            al.update(set(x.upper() for x in g))
            pgs.append([st, len(t or ""), len(set(g)), [c for c in codes if KEY(c) in KEY(t or "") or KEY(c.split("-")[0]) in KEY(t or "")][:3]])
        o["altra"] = {"n_idx": len(idx), "partial": idx.partial, "n_read": len(pgs), "n_with_al0a": sum(1 for p in pgs if p[2]),
                      "al0a_samp": list(al)[:15], "hits": [p for p in pgs if p[3]], "erp_shapes": sorted(set(re.sub(r"[0-9]", "9", re.sub(r"[A-Z]", "A", c)) for c in codes))}
    except Exception:
        o["altra_err"] = traceback.format_exc()[-800:]
    # ---- PXG (의류 목록 화면 JSON-LD sku)
    try:
        gap("www.pxg.co.kr")
        codes = U.get(H("PXG"), [])
        idx = pf._sm_walk(["https://www.pxg.co.kr/sitemap.xml"], "www.pxg.co.kr", "/", budget=30)
        lists = [u for u in idx if "list.asp" in u]
        skus, pl = collections.Counter(), []
        for u in lists[:20]:
            ok = pf.robots_ok(u)
            if not ok[0]:
                pl.append([u[-40:], "robots"]); continue
            t, fin, st = T(u)
            s = re.findall(r'"sku"\s*:\s*"([^"]+)"', t or "")
            skus.update(s)
            pl.append([u[-40:], st, len(s), s[:4]])
        o["pxg"] = {"n_idx": len(idx), "lists": pl, "sku_shapes": collections.Counter(re.sub(r"[0-9]", "9", re.sub(r"[A-Z]", "A", x.upper())) for x in skus).most_common(8),
                    "hits": {c: [KEY(c) in KEY(" ".join(skus)), KEY(c.split("-")[0]) in KEY(" ".join(skus))] for c in codes},
                    "erp_shapes": sorted(set(re.sub(r"[0-9]", "9", re.sub(r"[A-Z]", "A", c)) for c in codes))}
    except Exception:
        o["pxg_err"] = traceback.format_exc()[-800:]
    # ---- 새 공식몰 품번 꼴(디올·구찌·페라가모 — 목록 품번 한 개씩 직접 주소)
    try:
        for b, fmt in (("CHRISTIAN DIOR", "https://www.dior.com/ko_kr/fashion/products/{}"), ("GUCCI", "https://www.gucci.com/kr/ko/pr/x-p-{}"),
                       ("SALVATORE FERRAGAMO", "https://www.ferragamo.com/shop/kor/ko/search?q={}"), ("DEUS EX MACHINA", "https://www.deuskorea.com/product/search.html?keyword={}"),
                       ("NOAH", "https://noahkr.com/product/search.html?keyword={}")):
            codes = U.get(H(b), [])
            e = {"n": len(codes), "shapes": sorted(set(re.sub(r"[0-9]", "9", re.sub(r"[A-Z]", "A", c)) for c in codes))}
            for c in codes[:2]:
                u = fmt.format(urllib.parse.quote(c))
                ok = pf.robots_ok(u)
                if not ok[0]:
                    e.setdefault("q", []).append(["robots", ok[1][:60]]); continue
                t, fin, st = T(u)
                e.setdefault("q", []).append([st, (fin or "")[-90:], len(t or ""), tag(t), bot_marks(t), KEY(c) in KEY(t or ""),
                                              KEY(c)[:6] in KEY(t or ""), len(re.findall(r"[0-9]{1,3}(?:,[0-9]{3})+\s*원|₩\s*[0-9]", t or ""))])
            o["n_" + H(b)] = e
    except Exception:
        o["new_err"] = traceback.format_exc()[-800:]
    return o


def main():
    t0 = time.time()
    o = t1() if TASK == "t1" else t2()
    o["task"], o["secs"] = TASK, int(time.time() - t0)
    enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
