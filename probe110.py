# 임시 시험(병합 안 함 · PR 전에 지움): 110차 — 뮬라웨어·잔스포츠 국내 몰 품번 검색·상품 페이지 품번 칸 · 판매처 품번 검색 품번 대조(결과는 암호화)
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


def codes_index(codes):
    full = {N(c): c for c in codes if len(N(c)) >= 5}
    sty = collections.defaultdict(list)
    for c in codes:
        s = N(re.split(r"[-./ _]", c.strip().upper())[0])
        if len(s) >= 4:
            sty[s].append(c)
    return full, sty


def hits(text, full, sty):
    nt = N(text)
    return [c for k, c in full.items() if k in nt], [s for s in sty if s in nt]


def shape(s):
    return re.sub(r"[A-Z]", "A", re.sub(r"[0-9]", "9", str(s or "").upper()))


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


def scan_pages(prods, names, codes, max_pages=400, t_stop=None, price_fn=None):
    full, sty = codes_index(codes)
    res = {"n_codes": len(codes), "n_sty": len(sty), "read": 0, "err": collections.Counter(), "found": {}, "found_sty": {}, "labels": collections.Counter(),
           "label_shapes": collections.Counter(), "samples": []}
    for n, nm in names.items():
        f, s = hits(nm, full, sty)
        for c in f:
            res["found"].setdefault(c, {"how": "list-name", "no": n, "name": nm[:90]})
        for s_ in s:
            res["found_sty"].setdefault(s_, {"how": "list-name", "no": n, "name": nm[:90]})
    for n, u in list(prods.items())[:max_pages]:
        if (t_stop and time.time() > t_stop) or left() < 90:
            res["cut"] = True; break
        f, s = hits(urllib.parse.unquote(u), full, sty)
        for c in f:
            res["found"].setdefault(c, {"how": "url", "no": n, "u": u[-90:]})
        try:
            r = kget(u)
            t = r.text
        except Exception as e:
            res["err"][f"{type(e).__name__}: {str(e)[:70]}"] += 1
            continue
        res["read"] += 1
        labs = LAB.findall(t)
        for a, b in labs[:6]:
            res["labels"][a] += 1
            res["label_shapes"][f"{a}:{shape(b.strip())[:20]}"] += 1
        f, s = hits(t, full, sty)
        title = (re.search(r"(?is)<title[^>]*>(.*?)</title>", t) or [None, ""])[1]
        if len(res["samples"]) < 6:
            res["samples"].append({"u": u[-80:], "title": unescape(title).strip()[:80], "labs": labs[:4],
                                   "ld_sku": re.findall(r'"(?:sku|mpn|productID|model)"\s*:\s*"([^"]{2,40})"', t)[:4],
                                   "imgs": [x.rsplit("/", 1)[-1][:60] for x in re.findall(r'(?:src|ec-data-src)="([^"]+\.(?:jpg|png|gif|webp))"', t)[:40] if re.search(r"[A-Za-z]{1,4}\d{3,}", x.rsplit("/", 1)[-1])][:6]})
        for c in f + [x for s_ in s for x in sty[s_]]:
            where = []
            nc = N(c)
            for a, b in labs:
                if N(b).startswith(nc[:max(5, len(nc) - 3)]):
                    where.append(f"lab:{a}")
            if N(title).find(nc) >= 0:
                where.append("title")
            if re.search(r'"(?:sku|mpn)"\s*:\s*"[^"]*' + re.escape(c.strip()[:6]), t):
                where.append("ld")
            pr = None
            if price_fn:
                try:
                    pr = price_fn(t)
                except Exception as e:
                    pr = f"ERR {str(e)[:80]}"
            rec = {"how": "page", "no": n, "u": u[-90:], "where": where or ["text"], "title": unescape(title).strip()[:90], "price": pr,
                   "exact": c in f}
            if c in f:
                res["found"].setdefault(c, rec)
            else:
                res["found_sty"].setdefault(N(re.split(r"[-./ _]", c.strip().upper())[0]), rec)
    res["err"] = dict(res["err"]); res["labels"] = dict(res["labels"].most_common(10)); res["label_shapes"] = dict(res["label_shapes"].most_common(14))
    res["n_found"] = len(res["found"]); res["n_found_sty"] = len(res["found_sty"])
    return res


def c24_price(t):
    full, ex = pf.cafe24_full(t)
    return [full, ex.get("cur_price"), ex.get("lst")]


# ---------- 29CM 브랜드관: 브랜드 이름 검색 → 그 브랜드관 상품 → 상품 페이지(판매자·고시 칸·품번) ----------
def r29_hall(kws, codes, want=None, max_items=60):
    full, sty = codes_index(codes)
    o = {"halls": collections.Counter(), "items": {}, "pages": [], "found": {}, "found_sty": {}, "paging": {}}
    for kw in kws:
        for pg in (1, 2, 3):
            u = pf.R29_SEARCH.format(urllib.parse.quote(kw)) + (f"&page={pg}" if pg > 1 else "")
            try:
                d = pf._json(kget(u, gap=2.0))
            except Exception as e:
                o.setdefault("err", []).append(f"{kw} p{pg}: {type(e).__name__}: {str(e)[:100]}"); break
            its = [it for it in (d.get("data") or []) if isinstance(it, dict)]
            o["paging"][f"{kw}|{pg}"] = [len(its), (its[0].get("itemNo") if its else None)]
            o["halls"].update(f"{it.get('frontBrandNameEng')}|{it.get('frontBrandNo')}" for it in its)
            new = 0
            for it in its:
                key = f"{it.get('frontBrandNameEng')}|{it.get('frontBrandNo')}"
                if want and not any(w.upper() in key.upper() for w in want):
                    continue
                if str(it.get("itemNo")) not in o["items"]:
                    o["items"][str(it.get("itemNo"))] = [str(it.get("itemName") or "")[:100], it.get("consumerPrice"), it.get("sellPrice"), key]; new += 1
                f, s = hits(it.get("itemName"), full, sty)
                for c in f:
                    o["found"].setdefault(c, {"how": "name", "no": it.get("itemNo"), "name": str(it.get("itemName"))[:90], "cp": it.get("consumerPrice")})
                for s_ in s:
                    o["found_sty"].setdefault(s_, {"how": "name", "no": it.get("itemNo"), "name": str(it.get("itemName"))[:90]})
            if len(its) < pf.R29_PAGE or not new:
                break
    o["halls"] = o["halls"].most_common(10)
    o["n_items"] = len(o["items"])
    for no in list(o["items"])[:max_items]:
        if left() < 90:
            o["cut"] = True; break
        try:
            h = kget(f"{pf.R29_WWW}/products/{no}", gap=2.0).text
        except Exception as e:
            o["pages"].append({"no": no, "err": f"{type(e).__name__}: {str(e)[:100]}"}); continue
        sm = re.search(r'<td[^>]*data-stn-id="[^"]*_상호명"[^>]*>\s*([^<]{1,60}?)\s*<', h)
        notice = re.findall(r'data-stn-id="[^"]*_([^"]{1,30})"[^>]*>\s*([^<]{1,80}?)\s*<', h)[:30]
        f, s = hits(h, full, sty)
        rec = {"no": no, "seller": sm.group(1) if sm else None, "notice_keys": [a for a, _ in notice][:20],
               "model_fields": [(a, b) for a, b in notice if re.search(r"모델|품번|코드|품명", a)][:4],
               "hit_full": f[:4], "hit_sty": s[:4], "name": o["items"][no][0]}
        o["pages"].append(rec)
        for c in f:
            o["found"].setdefault(c, {"how": "page", "no": no, "seller": rec["seller"], "fields": rec["model_fields"]})
        for s_ in s:
            o["found_sty"].setdefault(s_, {"how": "page", "no": no, "seller": rec["seller"]})
    o["sellers"] = collections.Counter(p.get("seller") for p in o["pages"]).most_common(6)
    o["n_found"] = len(o["found"]); o["n_found_sty"] = len(o["found_sty"])
    return o






# ---------- 110차 ----------
def c24_search(base, q, max_pages=4, own=None):
    """카페24 search.html?keyword= → 결과 상품 주소 · 결과 페이지마다 품번 칸(모델명·스타일)·이름·카페24 가격"""
    o = {"q": q}
    try:
        r = kget(f"{base}/product/search.html?keyword={urllib.parse.quote(q)}")
    except Exception as e:
        o["err"] = f"{type(e).__name__}: {str(e)[:120]}"; return o
    ls = list(dict.fromkeys(re.findall(r'href="(/product/[^"?#]+?/\d+/)(?:category/\d+/display/\d+/?)?"', r.text)))
    o["n"] = len(ls); o["empty"] = bool(pf._cafe24_empty(r)) if hasattr(pf, "_cafe24_empty") else None
    o["kb"] = len(r.text) // 1000
    o["pages"] = []
    for l_ in ls[:max_pages]:
        try:
            t = kget(base + l_).text
        except Exception as e:
            o["pages"].append({"u": l_[-60:], "err": f"{type(e).__name__}: {str(e)[:80]}"}); continue
        labs = [(a, b.strip()) for a, b in LAB.findall(t)][:6]
        title = (re.search(r"(?is)<title[^>]*>(.*?)</title>", t) or [None, ""])[1]
        try:
            pr = list(c24_price(t))
        except Exception as e:
            pr = f"ERR {str(e)[:80]}"
        o["pages"].append({"u": urllib.parse.unquote(l_)[-70:], "title": unescape(title).strip()[:90], "labs": labs, "price": pr,
                           "match": [b for a, b in labs if N(b) == N(q) or (own and N(b) == N(own))],
                           "ld": [(str(n.get("name") or "")[:60], str(n.get("sku") or "")[:40]) for n in pf._ld_nodes(t) if "product" in pf._types(n)][:2]})
    return o


def art_q(q):
    o = {"q": q, "ch": {}}
    for ch, host, shop in pf.ART_CH:
        try:
            d = pf._json(kget(pf.ART_SEARCH.format(h=host, q=urllib.parse.quote(q), ch=ch)))
        except Exception as e:
            o["ch"][shop] = f"ERR {type(e).__name__}: {str(e)[:100]}"; continue
        rows = []
        st = [d]
        while st:
            x = st.pop()
            if isinstance(x, list): st.extend(x); continue
            if not isinstance(x, dict): continue
            if "STYLE_INFO" in x:
                rows.append(x); continue
            st.extend(v for v in x.values() if isinstance(v, (list, dict)))
        o["ch"][shop] = {"n": len(rows), "rows": [{k: r_.get(k) for k in ("STYLE_INFO", "BRAND_EN_NAME", "NRMAL_AMT", "PRDT_DC_PRICE", "PRDT_NO", "PRDT_NAME", "MNFTR_NAME")} for r_ in rows[:6]]}
    return o


def smk_q(q):
    try:
        t = kget(pf.SMK_SEARCH.format(q=urllib.parse.quote(q))).text
    except Exception as e:
        return {"q": q, "err": f"{type(e).__name__}: {str(e)[:100]}"}
    codes = re.findall(r"ProductCode=(\d+)", t)
    nm = [unescape(x).strip()[:70] for x in re.findall(r'class="[^"]*(?:item-name|prd-name|name)[^"]*"[^>]*>\s*([^<]{3,120})<', t)][:6]
    return {"q": q, "n": len(set(codes)), "names": nm, "in_page": N(q) in N(t), "kb": len(t) // 1000}


def main():
    raw = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    erp = collections.defaultdict(list)
    for it in raw:
        if isinstance(it, dict) and str(it.get("status") or "").lower() != "planned":
            erp[N(it.get("brand"))].append(str(it.get("code") or "").strip())
    E = lambda *bs: sorted({c for b in bs for c in erp.get(N(b), []) if c})
    out = {"task": TASK}
    if TASK == "s1":   # 카페24 품번 검색 — 뮬라웨어·잔스포츠·하이드로플라스크(액세서리 꼴)
        MU, JS, HF = "https://www.mulawear.co.kr", "https://jansport.co.kr", "https://hydro-flask.co.kr"
        out["mula_ctrl"] = c24_search(MU, "AWWEBR002")
        out["mula"] = [c24_search(MU, c) for c in E("MULAWEAR")]
        out["js_ctrl"] = [c24_search(JS, "JS0A3C4JA9X"), c24_search(JS, "JS0A3C4J")]
        out["js"] = []
        for c in E("JANSPORT"):
            out["js"].append(c24_search(JS, c))
            out["js"].append(c24_search(JS, N(c)))
            out["js"].append(c24_search(JS, re.split(r"[-./ _]", c)[0]))
        out["hf"] = [c24_search(HF, c) for c in E("HYDROFLASK", "HYDRO FLASK") if re.fullmatch(r"[A-Z]{3,5}\d{0,3}", c)]
        try:
            t = kget(HF + "/product/detail.html?product_no=33").text
            ctx = []
            for c in E("HYDROFLASK", "HYDRO FLASK"):
                for m in re.finditer(re.escape(c), t):
                    ctx.append([c, re.sub(r"\s+", " ", t[max(0, m.start() - 160): m.end() + 80])])
            out["hf33"] = ctx[:4]
        except Exception as e:
            out["hf33"] = f"ERR {e}"
    elif TASK == "s2":   # 판매처 검색 — 그랜드스테이지·ABC마트·슈마커 플러스
        bs = ["BEARPAW", "CHAMPION", "EMU", "TROENTORP", "DICKIES", "JANSPORT", "KANGOL", "MULAWEAR"]
        res = {}
        for b in bs:
            res[b] = []
            seen = set()
            for c in E(b):
                for q in (c, re.split(r"[-./ _]", c)[0]):
                    if q in seen or len(N(q)) < 4:
                        continue
                    seen.add(q)
                    res[b].append({"art": art_q(q), "smk": smk_q(q)})
                    if left() < 90: break
        out["retail"] = res
    elif TASK in ("s3", "s4"):   # 잔스포츠 국내 몰 상품 페이지 전체(반씩) — '스타일' 칸에 ERP 품번이 있는지
        prods, names, st = crawl("https://jansport.co.kr", t_stop=time.time() + 300)
        half = {k: v for i, (k, v) in enumerate(sorted(prods.items())) if i % 2 == (0 if TASK == "s3" else 1)}
        out["crawl"] = st
        out["scan"] = scan_pages(half, {}, E("JANSPORT"), 400, None, c24_price)
    elif TASK == "s5":   # 뮬라웨어 국내 몰 상품 페이지 전체
        prods, names, st = crawl("https://www.mulawear.co.kr", t_stop=time.time() + 300)
        out["crawl"] = st
        out["scan"] = scan_pages(prods, {}, E("MULAWEAR"), 400, None, c24_price)
    enc_out(out)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
