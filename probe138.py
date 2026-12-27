# 임시 시험(병합 안 함 · PR 전에 지움): 138차 — 수기 입력 후보용 국내 공식몰 상품 목록(이름·색상·정가·주소) + ERP 목록 품번·이름(결과는 암호화 · 대표 결정 12/27)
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


def kget(u, follow=True, gap=3.0):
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
BH = {"8bd0bb151246e909": "vw", "e1fe5804d09f3055": "ddm", "eae4fea22e827bbf": "shaka", "c5194d727d1fec8c": "popmart",
      "3d6e050c7081991c": "hk", "e84603b155e0c992": "reqins"}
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
    o["text"] = vis_text(t, 3000)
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


def main():
    stop = T0 + BUDGET - 60
    o = {"task": TASK}
    if TASK == "erp":
        raw = erp_list()
        if not isinstance(raw, list):
            enc_out({"err": "목록 못 받음"}); return
        g = collections.defaultdict(list)
        for it in raw:
            if isinstance(it, dict) and bkey(it.get("brand")):
                g[bkey(it.get("brand"))].append({"code": it.get("code"), "name": it.get("name"), "status": it.get("status"), "brand": it.get("brand"),
                                                 **{k: it.get(k) for k in it if k not in ("code", "name", "status", "brand")}})
        o["erp"] = dict(g); o["n"] = {k: len(v) for k, v in g.items()}
    elif TASK == "vw":
        base = "https://viviennewestwood.kr"
        try:
            rob = kget(base + "/robots.txt").text
            sms = [x.strip() for x in re.findall(r"(?im)^\s*sitemap:\s*(\S+)", rob)]
        except Exception as e:
            rob, sms = f"ERR {e}", []
        paths = list(dict.fromkeys(["/vww_sitemap_2025_01.xml"] + [urllib.parse.urlsplit(s).path for s in sms]))
        urls, serr = sitemap_urls(base, paths, r"product_view\?product_cd=\d+")
        items, err, cut = read_pages(urls, 600, stop)
        o.update({"robots_sitemaps": sms, "sitemap_err": serr, "n_urls": len(urls), "items": items, "err": err, "cut": cut})
    elif TASK == "kolon":
        found = []
        for hp in ("/Brands/DROLEDEMONSIEUR", "/Brands/DROLEDEMONSIEUR/Intro"):
            try:
                ht = kget(pf.KOLON + hp).text
                found += re.findall(r'/Brands/DROLEDEMONSIEUR/List/\d+', ht)
            except Exception as e:
                o.setdefault("ddm_home_err", []).append(f"{hp}: {type(e).__name__}: {str(e)[:120]}")
        found = list(dict.fromkeys(found))
        o["ddm_lists"] = found
        for key, path in ([("ddm", found[0])] if found else []) + ([("ddm2", found[1])] if len(found) > 1 else []):
            try:
                it, total, e = kolon_list(path, stop)
                o[key] = {"items": it, "total": total, "err": e}
            except Exception as e:
                o[key] = {"err": f"{type(e).__name__}: {str(e)[:160]}"}
            # 상품 페이지 몇 개(상품정보고시·이름·색상)
            pages = []
            for x in (o[key].get("items") or [])[:80]:
                try:
                    pages.append(compact(kget(x["u"]).text, x["u"]))
                except Exception as e:
                    pages.append({"u": x["u"], "err": str(e)[:100]})
            o[key]["sample_pages"] = pages
    elif TASK in ("shaka", "hk", "popmart"):
        base = {"shaka": "https://www.shakawear.co.kr", "hk": "https://helenkaminski.co.kr", "popmart": "https://popmart.co.kr"}[TASK]
        items, st = c24_catalog(base, stop)
        o.update({"items": items, "st": st})
    o["secs"] = int(time.time() - T0)
    enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
