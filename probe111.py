# 임시 시험(병합 안 함 · PR 전에 지움): 111차 — 잔스포츠 국내 몰 목록 화면 품번 · 뮬라웨어 상품 페이지 가격 칸 품번 대조(결과는 암호화)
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






# ---------- 111차 ----------
JS = "https://jansport.co.kr"
CODE = re.compile(r"JS[0-9A-Z]{6,12}")


def js_lists():
    """잔스포츠 목록 화면 — 상품 칸(anchorBoxId)마다 품번 꼴 글자·사진 이름"""
    o = {"cats": {}, "blocks": {}, "samples": []}
    home = kget(JS + "/").text
    cats = list(dict.fromkeys(urllib.parse.urljoin(JS, unescape(x)) for x in CAT_RX.findall(home)))
    o["n_cats"] = len(cats)
    for c in cats[:60]:
        if left() < 200:
            o["cut"] = True; break
        seen_c = 0
        for pg in range(1, 25):
            u = c if pg == 1 else c + ("&" if "?" in c else "?") + f"page={pg}"
            try:
                t = kget(u, gap=4.0).text
            except Exception as e:
                o.setdefault("err", []).append(f"{u[-50:]} {type(e).__name__}: {str(e)[:80]}"); break
            new = 0
            for m in re.finditer(r'(?s)<li[^>]*id="anchorBoxId_(\d+)".*?(?=<li[^>]*id="anchorBoxId_|</ul>)', t):
                no, blk = m.group(1), m.group(0)
                cs = sorted(set(CODE.findall(blk.upper())))
                if no not in o["blocks"]:
                    new += 1
                    o["blocks"][no] = cs
                    if len(o["samples"]) < 4:
                        o["samples"].append(re.sub(r"\s+", " ", blk)[:1800])
            seen_c += new
            if not new:
                break
        o["cats"][c[-45:]] = seen_c
    o["n_blocks"] = len(o["blocks"])
    o["with_code"] = sum(1 for v in o["blocks"].values() if v)
    o["code_shapes"] = collections.Counter(shape(x) for v in o["blocks"].values() for x in v).most_common(10)
    return o


def main():
    raw = erp_list()
    erp = collections.defaultdict(list)
    for it in (raw or []):
        if isinstance(it, dict) and str(it.get("status") or "").lower() != "planned":
            erp[N(it.get("brand"))].append(str(it.get("code") or "").strip())
    out = {"task": TASK}
    if TASK == "j1":
        o = js_lists()
        # 상품 페이지 '스타일' 칸과 목록 칸 품번 대조(12개)
        chk = []
        for no, cs in list(o["blocks"].items())[:: max(1, len(o["blocks"]) // 12)][:12]:
            try:
                t = kget(f"{JS}/product/detail.html?product_no={no}", gap=4.0).text
                st = [b.strip() for a, b in LAB.findall(t) if a.startswith("스타일")]
                chk.append({"no": no, "list": cs, "page": st, "same": bool(st) and N(st[0]) in [N(x) for x in cs]})
            except Exception as e:
                chk.append({"no": no, "err": f"{type(e).__name__}: {str(e)[:80]}"})
        o["chk"] = chk
        codes = E = sorted({c for c in erp.get("JANSPORT", []) if c})
        idx = collections.defaultdict(list)
        for no, cs in o["blocks"].items():
            for x in cs:
                idx[N(x)].append(no)
        o["erp"] = [{"c": c, "exact": idx.get(N(c), []), "style": sorted({n for k, v in idx.items() if k.startswith(N(re.split(r'[-./ _]', c)[0])) for n in v})[:12]} for c in codes]
        o["blocks"] = {k: v for k, v in list(o["blocks"].items())[:40]}
        out["js"] = o
    elif TASK == "m1":   # 뮬라웨어 — 상품 페이지 가격 칸(소비자가·판매가)·묶음 표시·품번 칸
        MU = "https://www.mulawear.co.kr"
        res = []
        for no in ("3561", "3109", "5279", "5820", "4673"):
            try:
                t = kget(f"{MU}/product/detail.html?product_no={no}").text
                blk = t[max(0, t.find('id="span_product_price_text"') - 2500): t.find('id="span_product_price_text"') + 1500]
                try:
                    pr = list(c24_price(t))
                except Exception as e:
                    pr = f"ERR {str(e)[:120]}"
                res.append({"no": no, "title": (re.search(r"(?is)<title[^>]*>(.*?)</title>", t) or [None, ""])[1][:80], "labs": LAB.findall(t)[:4],
                            "price": pr, "meta": re.findall(r'product:(?:price|sale_price):amount"\s+content="([0-9.]+)"', t),
                            "custom": re.findall(r'ec-data-custom="([^"]*)"', t)[:3], "price_blk": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", blk))[:600],
                            "opt_add": re.findall(r"<option[^>]*>[^<]*\(\s*[+\-][\d,]+\s*원?\s*\)", t)[:4]})
            except Exception as e:
                res.append({"no": no, "err": f"{type(e).__name__}: {str(e)[:100]}"})
        out["mula"] = res
    enc_out(out)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
