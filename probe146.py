# 임시 시험(병합 안 함 · PR 전에 지움): 146차 — 새로 열린 국내 공식 판매처(더한섬닷컴·아이디룩몰·버켄스탁 코리아) 상품 페이지 읽기 확인(결과는 암호화)
# 우리 봇 이름(price_fetch get) · robots.txt 준수 · 봇 확인 화면이면 멈춤(우회 없음) · 결과는 암호화해서만 찍음(ERP 품번·브랜드 구성이 공개 로그에 남지 않게)
import base64, collections, json, os, re, subprocess, sys, tempfile, time, traceback, urllib.parse, urllib.request, zlib
from html import unescape
import price_fetch as pf

PUB = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe_kr13.pub")).read()
TASK = os.environ.get("PROBE_TASK", "all")
T0 = time.time()
BUDGET = float(os.environ.get("PROBE_SECS", "1500"))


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


N = lambda s: re.sub(r"[^0-9A-Z]", "", str(s or "").upper())
_LAST = {}


def kget(u, follow=True, gap=float(os.environ.get("GAP", "2.0"))):
    h = urllib.parse.urlsplit(u).netloc
    w = gap - (time.time() - _LAST.get(h, 0))
    if w > 0:
        time.sleep(w)
    _LAST[h] = time.time()
    p = urllib.parse.urlsplit(u)
    u = urllib.parse.urlunsplit((p.scheme, p.netloc, urllib.parse.quote(urllib.parse.unquote(p.path), safe="/%:@!$&'()*+,;="), p.query, ""))
    return pf.get(u, follow=follow)


def left():
    return BUDGET - (time.time() - T0)


FOOT = re.compile(r"(상호(?:명)?|법인명|회사명|대표(?:자|이사)?|사업자\s*(?:등록)?\s*번호|통신판매(?:업)?\s*(?:신고)?\s*(?:번호)?|Company|Business\s*(?:License|Registration))\s*[:：]?\s*(?:</[^>]+>\s*)*(?:<[^>]+>\s*)*([^<\n]{2,60})")
LAB = re.compile(r"(품번|모델명|품명\s*및\s*모델명|제품명\s*및\s*모델명|모델\s*번호|상품코드|자체상품코드|스타일(?:\s*(?:번호|코드))?|Style(?:\s*(?:No\.?|number|code))?|Article(?:\s*No\.?)?|Model(?:\s*No\.?)?|SKU)\s*[:：]?\s*(?:</[^>]+>\s*)*(?:<[^>]+>\s*)*([A-Za-z0-9][A-Za-z0-9 _./-]{2,40})")


def footer(t):
    out = []
    for a, b in FOOT.findall(t or ""):
        b = re.sub(r"\s+", " ", unescape(b)).strip(" |·:")
        if b and (a, b) not in out:
            out.append((a, b[:60]))
    return out[:14]


# ---------- 카페24·고도몰·아임웹 몰: 첫 화면 → 분류 목록 → 쪽 넘김 → 상품 주소 ----------
CAT_RX = re.compile(r'href="((?:https?://[^"/]+)?/(?:category/[^"?#]+/\d+/?|product/list\.html\?cate_no=\d+|goods/goods_list\.php\?cateCd=\d+)[^"#]*)"')
PROD_RX = re.compile(r'href="((?:https?://[^"/]+)?/(?:product/[^"?#]+?/\d+/(?:category/\d+/display/\d+/?)?|product/detail\.html\?product_no=\d+[^"#]*|goods/goods_view\.php\?goodsNo=\d+[^"#]*))"')


def pno(u):
    m = re.search(r"product_no=(\d+)|/product/[^/?#]+/(\d+)(?:/|$)|goodsNo=(\d+)", u)
    return next((g for g in (m.groups() if m else ()) if g), None)


def crawl(base, home_paths=("/",), extra_cats=(), max_cat=60, max_pg=25, t_stop=None):
    st = {"cats": 0, "list_pages": 0, "err": []}
    prods, cats = {}, list(extra_cats)
    names = {}
    for hp in home_paths:
        try:
            t = kget(base.rstrip("/") + hp).text
            st.setdefault("home_kb", []).append(len(t) // 1000)
            st["footer"] = st.get("footer") or footer(t)
            cats += [urllib.parse.urljoin(base, unescape(x)) for x in CAT_RX.findall(t)]
            for x in PROD_RX.findall(t):
                u = urllib.parse.urljoin(base, unescape(x)); n = pno(u)
                if n: prods.setdefault(n, u)
        except Exception as e:
            st["err"].append(f"home {hp}: {type(e).__name__}: {str(e)[:120]}")
    cats = list(dict.fromkeys(c.split("#")[0] for c in cats if urllib.parse.urlsplit(c).netloc == urllib.parse.urlsplit(base).netloc))
    st["cat_urls"] = len(cats)
    for c in cats[:max_cat]:
        if (t_stop and time.time() > t_stop) or left() < 120:
            st["cut"] = True; break
        st["cats"] += 1
        for pg in range(1, max_pg + 1):
            u = c if pg == 1 else c + ("&" if "?" in c else "?") + f"page={pg}"
            try:
                t = kget(u).text
            except Exception as e:
                st["err"].append(f"{u[-70:]}: {type(e).__name__}: {str(e)[:100]}"); break
            st["list_pages"] += 1
            new = 0
            for x in PROD_RX.findall(t):
                uu = urllib.parse.urljoin(base, unescape(x)); n = pno(uu)
                if n and n not in prods:
                    prods[n] = uu; new += 1
            for m in re.finditer(r'(?s)<li[^>]*id="anchorBoxId_(\d+)".{0,4000}?</li>', t):   # 카페24 목록 상품 칸 이름(코드가 이름 끝에 붙는 몰)
                nm = re.search(r'(?s)class="name".{0,400}?>([^<]{3,160})</', m.group(0))
                if nm:
                    names.setdefault(m.group(1), unescape(nm.group(1)).strip())
            if not new:
                break
    st["n_prod"] = len(prods)
    st["names_n"] = len(names)
    return prods, names, st




# ERP 브랜드 이름은 해시로만(공개 코드에 브랜드 구성이 드러나지 않게)
BH = {"55150d538a69b745": "danton", "870d029e54d613c0": "jlind", "760439c91f7c7fc9": "hydro", "e8d9e40a15909c1b": "ck", "dae2928050707d95": "fila",
      "8bc604df0589c292": "barebones", "a898b7fd3aab39ce": "barbour", "6150a0ecd36532ee": "pyrenex", "6950b31f20100d92": "altra", "9f36f7aa22b8ac09": "bearpaw",
      "382249df0558fe44": "pxg", "07c7a5269ef3138f": "jansport", "7dcc856832b55912": "deus", "8d248b627eceb9bd": "gfore", "13f3ea2022dd0540": "lowa", "a1177fb23b3d2d87": "carhartt"}
import hashlib
bkey = lambda b: BH.get(hashlib.sha256(re.sub(r"[^0-9A-Z]", "", str(b or "").upper()).encode()).hexdigest()[:16])


def vis_text(t, n=2500):
    t = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", unescape(t)).strip()[:n]


def compact(t, u):
    o = {"u": u}
    o["title"] = unescape((re.search(r"(?is)<title[^>]*>(.*?)</title>", t) or [None, ""])[1]).strip()[:200]
    o["meta"] = {k: unescape(v)[:300] for k, v in re.findall(r'<meta\s+(?:property|name)="((?:og|product):[a-z:_]+)"\s+content="([^"]*)"', t)[:30]}
    o["ld"] = [{k: n.get(k) for k in ("name", "sku", "mpn", "color", "offers", "description") if k in n} for n in pf._ld_nodes(t) if "product" in pf._types(n)][:3]
    o["opts"] = list(dict.fromkeys(re.sub(r"\s+", " ", unescape(x)).strip() for x in re.findall(r"(?s)<option[^>]*>(.*?)</option>", t)))[:80]
    o["labs"] = [(a, b.strip()) for a, b in LAB.findall(t)][:10]
    lines = [m.group(0) for m in re.finditer(r"[^<>\n]{0,60}(?:판매가|소비자가|정상가|할인가|정가|원가|가격)[^<>\n]{0,60}", t)][:20]
    o["price_lines"] = [re.sub(r"\s+", " ", unescape(x)).strip()[:140] for x in lines]
    o["won"] = list(dict.fromkeys(re.findall(r"([0-9]{1,3}(?:,[0-9]{3})+)\s*원", vis_text(t, 20000))))[:20]
    try:
        f, ex = pf.cafe24_full(t)
        o["c24"] = [f, ex.get("cur_price"), ex.get("lst")]
    except Exception as e:
        o["c24_err"] = str(e)[:80]
    o["imgs"] = list(dict.fromkeys(x.rsplit("/", 1)[-1][:80] for x in re.findall(r'(?:src|ec-data-src|data-src)="([^"]+\.(?:jpg|jpeg|png|webp))"', t)))[:25]
    o["text"] = vis_text(t, int(os.environ.get("TEXT_N", "1500")))
    vt = vis_text(t, 80000)
    i = vt.find("상품코드")
    if i < 0:
        m = re.search(r"판매가|소비자가|정상가", vt[2000:])
        i = (m.start() + 2000) if m else -1
    o["around"] = vt[max(0, i - 1600): i + 900] if i >= 0 else ""
    o["heads"] = [re.sub(r"\s+", " ", unescape(re.sub(r"(?s)<[^>]+>", " ", x))).strip()[:160] for x in re.findall(r"(?is)<h[1-3][^>]*>(.*?)</h[1-3]>", t)][:12]
    o["named"] = [re.sub(r"\s+", " ", unescape(re.sub(r"(?s)<[^>]+>", " ", x))).strip()[:160]
                  for x in re.findall(r'(?is)<(?:p|div|span|strong|em|dd|li)[^>]+class="[^"]*(?:name|tit|title|price|cost|color|code)[^"]*"[^>]*>(.{1,400}?)</(?:p|div|span|strong|em|dd|li)>', t)][:40]
    return o


def sitemap_urls(base, paths, pat):
    out, err = [], []
    for p in paths:
        try:
            t = kget(base.rstrip("/") + p).text
        except Exception as e:
            err.append(f"{p}: {type(e).__name__}: {str(e)[:100]}"); continue
        locs = [unescape(x).strip() for x in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", t)]
        subs = [x for x in locs if x.endswith(".xml")]
        out += [x for x in locs if re.search(pat, x)]
        for s in subs[:20]:
            try:
                tt = kget(s).text
                out += [unescape(x).strip() for x in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", tt) if re.search(pat, x)]
            except Exception as e:
                err.append(f"{s[-60:]}: {type(e).__name__}: {str(e)[:80]}")
    return list(dict.fromkeys(out)), err


def read_pages(urls, max_n, stop):
    items, err = [], collections.Counter()
    for u in urls[:max_n]:
        if time.time() > stop:
            return items, dict(err), True
        try:
            r = kget(u)
            items.append(compact(r.text, getattr(r, "url", u) or u))
        except Exception as e:
            err[f"{type(e).__name__}: {str(e)[:80]}"] += 1
    return items, dict(err), len(urls) > max_n


def kolon_list(path, stop):
    out, total, dec, seen = [], None, json.JSONDecoder(), set()
    for page in range(1, 15):
        if time.time() > stop:
            break
        t = kget(pf.KOLON + path + (f"?page={page}" if page > 1 else "")).text.replace('\\"', '"')
        res = None
        for mm in re.finditer(r'"productSearchCodes":\s*', t):
            try:
                d, _ = dec.raw_decode(t, mm.end())
            except ValueError:
                continue
            if isinstance(d, dict) and isinstance(d.get("results"), list):
                res = d; break
        if res is None:
            return out, total, "목록 화면에 상품 자료 없음"
        total = (res.get("page") or {}).get("totalCount", total)
        new = 0
        for r_ in res["results"]:
            k = str((r_ or {}).get("code") or "")
            if not k or k in seen:
                continue
            seen.add(k); new += 1
            pr = r_.get("price") or {}
            out.append({"k": k, "u": pf.KOLON + "/Product/" + k, "name": r_.get("name"), "color": r_.get("color"), "brand": r_.get("supplierBrandName"),
                        "price": pr.get("price"), "list": pr.get("wishPrice"), "cur": pr.get("currencyIso"),
                        "extra": {kk: r_.get(kk) for kk in ("baseProductCode", "season", "category", "categoryName", "productType") if kk in (r_ or {})}})
        if not new or (total and len(seen) >= int(total)):
            break
    return out, total, None


def c24_catalog(base, stop, max_pages=500):
    urls, serr = sitemap_urls(base, ["/sitemap.xml"], r"/product/")
    st = {"sitemap_n": len(urls), "sitemap_err": serr}
    prods = {}
    for u in urls:
        n = pno(u)
        if n: prods.setdefault(n, u)
    if len(prods) < 20:
        p2, names, cst = crawl(base, t_stop=stop - 600)
        st["crawl"] = {k: v for k, v in cst.items() if k != "footer"}
        for n, u in p2.items():
            prods.setdefault(n, u)
        st["list_names"] = dict(list(names.items())[:600])
    st["n_prod"] = len(prods)
    items, err, cut = read_pages(list(prods.values()), max_pages, stop)
    st.update({"read": len(items), "err": err, "cut": cut})
    return items, st



PROD_PAT = r"/product/|goods_view|detail\.html|/products/|/Product/|shop_view|[?&]idx=\d+|/p/|product_view|/goods/"


def shop_list(base, stop, pages=120):
    """쇼피파이 products.json 쪽 넘김(목록 값 — 이름·변형 품번·값)"""
    out, err = [], None
    for pg in range(1, pages + 1):
        if time.time() > stop:
            err = "시간"; break
        try:
            d = pf._json(kget(f"{base}/products.json?page={pg}"))
        except Exception as e:
            err = f"{type(e).__name__}: {str(e)[:120]}"; break
        ps = d.get("products") or []
        if not ps:
            break
        for p in ps:
            out.append({"title": p.get("title"), "handle": p.get("handle"), "type": p.get("product_type"), "tags": (p.get("tags") or [])[:20] if isinstance(p.get("tags"), list) else str(p.get("tags"))[:300],
                        "variants": [{k: v.get(k) for k in ("sku", "price", "compare_at_price", "option1", "option2", "option3", "available")} for v in (p.get("variants") or [])[:40]],
                        "url": f"{base}/products/{p.get('handle')}"})
    return out, err


def kolon_find(names, stop):
    """코오롱몰 브랜드 목록 주소 찾기(브랜드 첫 화면의 List 주소)"""
    found = []
    for nm in names:
        for hp in (f"/Brands/{nm}", f"/Brands/{nm}/Intro"):
            try:
                ht = kget(pf.KOLON + hp).text
                found += re.findall(r'/Brands/' + re.escape(nm) + r'/List/\d+', ht)
            except Exception:
                pass
    return list(dict.fromkeys(found))


def site_catalog(base, stop, max_pages, extra_sm=(), home=("/",)):
    st = {}
    try:
        rob = kget(base.rstrip("/") + "/robots.txt").text
        sms = [urllib.parse.urlsplit(x.strip()).path for x in re.findall(r"(?im)^\s*sitemap:\s*(\S+)", rob)]
    except Exception as e:
        sms = []; st["robots_err"] = str(e)[:120]
    paths = list(dict.fromkeys(list(extra_sm) + sms + ["/sitemap.xml"]))
    urls, serr = sitemap_urls(base, paths, PROD_PAT)
    st.update({"sitemaps": paths, "sitemap_n": len(urls), "sitemap_err": serr[:6]})
    prods = {}
    for u in urls:
        prods.setdefault(pno(u) or u, u)
    if len(prods) < 20:
        p2, names, cst = crawl(base, home_paths=home, t_stop=stop - 300)
        st["crawl"] = {k: v for k, v in cst.items() if k != "footer"}
        for n, u in p2.items():
            prods.setdefault(n, u)
    st["n_prod"] = len(prods)
    items, err, cut = read_pages(list(prods.values()), max_pages, stop)
    st.update({"read": len(items), "err": err, "cut": cut})
    return items, st


SITES = {
    "hydro": ("https://hydro-flask.co.kr", 600, ()), "barbour": ("https://www.barbour.kr", 600, ()), "pyrenex": ("https://pyrenex-fashion.kr", 600, ()),
    "altra": ("https://www.altra.co.kr", 600, ()), "bearpaw": ("https://bearpaw.co.kr", 600, ()), "pxg": ("https://www.pxg.co.kr", 400, ()),
    "jansport": ("https://www.jansport.co.kr", 700, ()), "deus": ("https://deuskorea.com", 600, ()), "gfore": ("https://www.gfore.kr", 600, ()),
    "lowa": ("https://www.lowakorea.com", 500, ()), "ck": ("https://www.calvinklein.co.kr", 1200, ("/sitemap_index.xml",)),
    "carhartt": ("https://www.carhartt-wip.co.kr", 1700, ()),
}


def page(u, keep=0):
    try:
        r = kget(u)
        t = r.text
        o = compact(t, getattr(r, "url", u) or u)
        o["st"], o["kb"] = 200, len(t) // 1000
        o["robots_sm"] = None
        nd = re.search(r'(?s)<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t)
        o["nd_kb"] = len(nd.group(1)) // 1000 if nd else 0
        o["links"] = list(dict.fromkeys(re.findall(r'href="([^"#]*(?:productDetail|/PM/|/DP/|/product/|\.html)[^"#]*)"', t)))[:80]
        if keep:
            o["raw"] = t[:keep]
        return o
    except Exception as e:
        return {"u": u, "err": f"{type(e).__name__}: {str(e)[:160]}"}


def robots(base):
    try:
        return kget(base + "/robots.txt").text[:3000]
    except Exception as e:
        return f"ERR {type(e).__name__}: {str(e)[:120]}"


def main():
    o = {"task": TASK}
    if TASK == "handsome":
        o["robots_www"] = robots("https://www.thehandsome.com"); o["robots_m"] = robots("https://m.thehandsome.com")
        o["p"] = [page(u) for u in ("https://www.thehandsome.com/ko/DP/brandMain/BR64", "https://m.thehandsome.com/ko/DP/brandMain/BR64",
                                     "https://www.thehandsome.com/ko/PM/productDetail/OL2G9WSH002M", "https://m.thehandsome.com/ko/PM/productDetail/OL2G9WSH002M")]
        sms = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", o["robots_www"] or "")
        o["sm"] = []
        for sm in sms[:4]:
            try:
                t = kget(sm).text
                o["sm"].append({"u": sm, "kb": len(t) // 1000, "locs": re.findall(r"<loc>\s*([^<]+?)\s*</loc>", t)[:30], "n": len(re.findall(r"<loc>", t))})
            except Exception as e:
                o["sm"].append({"u": sm, "err": str(e)[:120]})
    elif TASK == "idlook":
        o["robots"] = robots("https://www.idlookmall.com")
        o["p"] = [page(u) for u in ("https://www.idlookmall.com/brandHome?bDispCtgrNo=31287", "https://www.idlookmall.com/product/productDetail?pcode=P000143663")]
        sms = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", o["robots"] or "")
        o["sm"] = []
        for sm in (sms or ["https://www.idlookmall.com/sitemap.xml"])[:4]:
            try:
                t = kget(sm).text
                o["sm"].append({"u": sm, "kb": len(t) // 1000, "locs": re.findall(r"<loc>\s*([^<]+?)\s*</loc>", t)[:30], "n": len(re.findall(r"<loc>", t))})
            except Exception as e:
                o["sm"].append({"u": sm, "err": str(e)[:120]})
    elif TASK == "birk":
        o["robots"] = robots("https://www.birkenstock.com")
        hp = page("https://www.birkenstock.com/kr/")
        o["p"] = [hp]
        prods = [l for l in hp.get("links", []) if re.search(r"/kr/[^\"]+\.html", l)][:4]
        for l in prods:
            o["p"].append(page(urllib.parse.urljoin("https://www.birkenstock.com/kr/", l)))
    o["secs"] = int(time.time() - T0)
    enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
