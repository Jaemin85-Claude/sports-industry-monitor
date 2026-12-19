# 임시 시험(병합 안 함 · PR 전에 지움): 63차 — 멜리사 국내 공식몰 상품 페이지 전체 품번(결과는 암호화)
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


import requests
TASK = os.environ.get("PROBE_TASK", "t1")
T_END = time.time() + 33 * 60


def C(U, b):
    return sorted(set(U.get(b, [])))


def segs(c):
    return re.findall(r"[0-9A-Za-z]+", str(c or ""))


def crx(parts):
    return re.compile(r"(?<![0-9A-Za-z])" + r"[\s\-_./]?".join(re.escape(p) for p in parts) + r"(?![0-9A-Za-z])", re.I)


def scan(t, codes):
    out = {}
    for c in codes:
        ss = segs(c)
        if not ss or not t:
            continue
        if crx(ss).search(t):
            out[c] = "full"
        elif len(ss) > 1 and len(ss[0]) >= 4 and crx(ss[:1]).search(t):
            out[c] = "seg1"
    return out


def shape(c):
    return re.sub(r"[A-Za-z]", "A", re.sub(r"\d", "9", str(c)))


LBL = r"상품코드|제품코드|품번|모델명|모델번호|자체상품코드|Style\s*No|Article|스타일|품명\s*및\s*모델명|수입자|수입원|수입처|판매자|상호"
VAL = re.compile(r"(?:상품코드|제품코드|자체상품코드|품번|모델명|모델번호|Style\s*No\.?|Article\s*No\.?)\s*[:：]?\s*([0-9A-Za-z][0-9A-Za-z\-_./]{3,30})")


def pinfo(u, codes, extra_rx=None):
    t, fu, st = T(u)
    if not t:
        return {"u": u[-90:], "err": fu}
    ld = [n for n in pf._ld_nodes(t) if pf._types(n) & {"product", "productgroup"}]
    txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t))
    o = {"u": u[-90:], "st": st, "fin": str(fu)[-90:], "len": len(t), "title": sn(t, r"<title", 1, 120, 0),
         "ld": [{k: str(n.get(k))[:80] for k in ("name", "sku", "mpn", "productID", "model") if n.get(k)} for n in ld[:2]],
         "offers": [(o_.get("priceCurrency"), o_.get("price")) for n in ld[:1]
                    for o_ in (n.get("offers") if isinstance(n.get("offers"), list) else [n.get("offers")]) if isinstance(o_, dict)][:3],
         "meta": re.findall(r'(?:product:price:amount|product:sale_price:amount|og:price:amount)"\s+content="([^"]+)"', t)[:4],
         "vals": list(dict.fromkeys(VAL.findall(txt)))[:6], "lbl": sn(txt, LBL, 5, 90, 5), "hits": scan(t, codes)}
    if extra_rx:
        o["rx"] = list(dict.fromkeys(m if isinstance(m, str) else " ".join(m) for m in re.findall(extra_rx, t)))[:10]
    return o


def rob(base):
    t, fu, st = T(base + "/robots.txt")
    lines = [l.strip()[:100] for l in (t or "").splitlines() if re.match(r"(?i)\s*(sitemap|disallow|allow|user-agent|crawl)", l)]
    maps = [l.split(":", 1)[1].strip() for l in (t or "").splitlines() if l.lower().startswith("sitemap:")]
    return [st, lines[:30]], maps


def smap(starts, n=10):
    urls, maps, seen, q = [], [], set(), list(starts)
    while q and len(maps) < n and time.time() < T_END - 300:
        u = q.pop(0)
        if u in seen:
            continue
        seen.add(u)
        t, fu, st = T(u)
        locs = [unescape(x).strip() for x in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", t or "")]
        maps.append([u[-70:], st, len(locs), bool(t and "</urlset>" in t[-300:]), bool(t and "<sitemapindex" in t[:3000])])
        if t and "<sitemapindex" in t[:3000]:
            q += sorted(locs, key=lambda x: not re.search(r"(?i)product|goods", x))
        else:
            urls += locs
    return urls, maps


def spread(lst, k):
    lst = list(lst)
    if len(lst) <= k:
        return lst
    return [lst[int(i * (len(lst) - 1) / (k - 1))] for i in range(k)]


def pno(u):
    x = re.findall(r"/(\d+)/?(?:$|[?#])", u) or re.findall(r"product_no=(\d+)", u)
    return int(x[-1]) if x else 0


def links(t, base, rx):
    out = []
    for m in re.finditer(rx, t or ""):
        h_ = unescape(m.group(1))
        out.append(h_ if h_.startswith("http") else base + h_)
    return list(dict.fromkeys(out))


def safe(o, key, fn):
    try:
        o[key] = fn()
    except Exception as e:
        o[key] = {"exc": f"{type(e).__name__}: {str(e)[:200]}", "tb": traceback.format_exc()[-600:]}


# ---------- t1: 카페24형 공식몰 ----------
def melissa(U):
    cs = C(U, "8d49db906206db23"); base = D("aHR0cHM6Ly9zaG9wbWVsaXNzYS5rcg=="); gap(urllib.parse.urlsplit(base).netloc)
    m = {"n": len(cs), "shapes": collections.Counter(shape(c) for c in cs).most_common(6)}
    m["rob"], sms = rob(base)
    urls, m["maps"] = smap(sms or [base + "/sitemap.xml"])
    pu = sorted({u for u in urls if "/product/" in u}, key=pno)
    m["n_prod"], m["pno_range"] = len(pu), [pno(pu[0]), pno(pu[-1])] if pu else None
    m["lists"] = [pinfo(u, cs, r"\bM[A-Z0-9]{12,16}\b") for u in (base + "/product/list.html?cate_no=24",)]
    pages = []
    for u in pu:
        if time.time() > T_END - 90:
            m["cut"] = True; break
        pages.append(pinfo(u, cs, r"\bM[A-Z0-9]{12,16}\b"))
    m["pages"] = pages
    m["mall_codes"] = len({x for p in pages for x in p.get("rx", [])})
    m["hit_full"] = sorted({c for p in pages for c, v in p.get("hits", {}).items() if v == "full"})
    m["hit_seg"] = sorted({c for p in pages for c, v in p.get("hits", {}).items() if v == "seg1"})
    return m


def courreges(U):
    cs = C(U, "f54e45f6aef0c58f"); base = D("aHR0cHM6Ly9jb3VycmVnZXMua3I="); gap(urllib.parse.urlsplit(base).netloc)
    m = {"n": len(cs), "shapes": collections.Counter(shape(c) for c in cs).most_common(4)}
    m["rob"], sms = rob(base)
    urls, m["maps"] = smap(sms or [base + "/sitemap.xml"])
    pu = sorted({u for u in urls if "/product/" in u}, key=pno)
    m["n_prod"] = len(pu)
    m["pages"] = [pinfo(u, cs, r"\b(?:\d{3}|PER)[A-Z]{3}\d{3}[A-Z]{2}\d{4}\b|\b\d{10}\b") for u in spread(pu, 8)]
    return m


def lowa(U):
    cs = C(U, "13f3ea2022dd0540"); base = D("aHR0cHM6Ly9tZWRvdXRkb29yc2hvcC5jb20="); gap(urllib.parse.urlsplit(base).netloc)
    m = {"n": len(cs), "shapes": collections.Counter(shape(c) for c in cs).most_common(3)}
    m["rob"], _ = rob(base)
    seen, lp, hits = set(), [], {}
    for pg in range(1, 13):
        t, fu, st = T(base + f"/product/list.html?cate_no=683&page={pg}")
        ls = links(t, base, r'href="(/product/[^"?#]+/\d+/)')
        new = [x for x in ls if x not in seen]
        seen.update(ls)
        codes = re.findall(r"\b(\d{6})[ -]?(\d{4})\b", re.sub(r"<[^>]+>", " ", t or ""))
        lp.append([pg, st, len(t or ""), len(ls), len(new), len(codes)])
        hits.update(scan(t, cs))
        if not new:
            break
    m["lists"], m["hits"], m["n_items"] = lp, hits, len(seen)
    m["pages"] = [pinfo(u, cs, r"\b\d{6}[ -]?\d{4}\b") for u in list(seen)[:3]]
    return m


def deuter(U):
    cs = C(U, "cca6d95125744d10"); base = D("aHR0cHM6Ly93d3cuZGV1dGVya29yZWEuY28ua3I="); gap(urllib.parse.urlsplit(base).netloc)
    m = {"n": len(cs), "shapes": collections.Counter(shape(c) for c in cs).most_common(3)}
    m["rob"], _ = rob(base)
    mods = sorted({mm.group(0) for c in cs for mm in [re.match(r"\d{7}", KEY(c))] if mm})
    m["q"] = []
    for md in mods[:6]:
        t, fu, st = T(base + "/product/search.html?keyword=" + md)
        ls = links(t, base, r'href="(/product/[^"?#]+/\d+/)')
        lk = [x for x in ls if md in urllib.parse.unquote(x)]
        r_ = {"st": st, "len": len(t or ""), "links": len(ls), "model_links": len(lk), "empty": "검색결과가 없습니다" in (t or "") or "검색 결과가 없습니다" in (t or ""),
              "hits": scan(t, cs)}
        if lk:
            r_["page"] = pinfo(lk[0], cs, r"\b\d{7}\b|\b\d{4}\b")
        m["q"].append(r_)
    return m


def superga(U):
    cs = C(U, "43c8283eeb216aa3"); base = D("aHR0cHM6Ly93d3cuc3VwZXJnYS5jby5rcg=="); gap(urllib.parse.urlsplit(base).netloc)
    m = {"n": len(cs), "shapes": collections.Counter(shape(c) for c in cs).most_common(3)}
    m["rob"], sms = rob(base)
    urls, m["maps"] = smap(sms or [base + "/sitemap.xml"])
    pu = [u for u in urls if "/product/" in u]
    m["n_prod"] = len(pu)
    m["sm_hits"] = [c for c in cs if any(KEY(c) in KEY(urllib.parse.unquote(u)) for u in pu)]
    m["q"] = []
    for c in cs[:3]:
        for q in dict.fromkeys([KEY(c), segs(c)[0] if segs(c) else ""]):
            if not q:
                continue
            t, fu, st = T(base + "/product/search.html?keyword=" + urllib.parse.quote(q))
            ls = links(t, base, r'href="(/product/[^"?#]+/\d+/)')
            m["q"].append({"shape": shape(q), "st": st, "links": len(ls), "hits": scan(t, cs), "empty": "검색결과가 없습니다" in (t or "")})
    sp = [u for u in pu if any(KEY(c) in KEY(urllib.parse.unquote(u)) for c in cs)][:2] or pu[:1]
    m["pages"] = [pinfo(u, cs) for u in sp]
    return m


# ---------- t2 ----------
def isabel(U):
    base = D("aHR0cHM6Ly9pbnRsLmlzYWJlbG1hcmFudC5jb20va28ta3I="); gap(urllib.parse.urlsplit(base).netloc)
    im, ie = C(U, "0790e55fca0885de"), C(U, "8bfd3719e1eedacf")
    m = {"n_im": len(im), "n_ie": len(ie), "shapes": collections.Counter(shape(c) for c in im + ie).most_common(6)}
    ps = pf._shop_all(base, pages=14, lim=250, stop=T_END - 400)
    m["n_prod"], m["partial"] = len(ps), bool(getattr(ps, "partial", False))
    corp = []
    for p in ps:
        parts = [p.get("handle") or "", p.get("title") or "", " ".join(str(v.get("sku") or "") for v in p.get("variants") or [] if isinstance(v, dict)),
                 " ".join(str(i.get("src") or "").rsplit("/", 1)[-1] for i in p.get("images") or [] if isinstance(i, dict)), " ".join(p.get("tags") or []) if isinstance(p.get("tags"), list) else str(p.get("tags") or ""),
                 p.get("vendor") or ""]
        corp.append(KEY(" ".join(parts)))
    m["samples"] = {"handles": [p.get("handle") for p in ps[:12]], "skus": [str((p.get("variants") or [{}])[0].get("sku")) for p in ps[:8] if p.get("variants")],
                    "imgs": [str((p.get("images") or [{}])[0].get("src") or "").rsplit("/", 1)[-1][:60] for p in ps[:8] if p.get("images")],
                    "vendors": collections.Counter(p.get("vendor") for p in ps).most_common(5)}
    def lv(c):
        ss = [s.upper() for s in segs(c)]
        if not ss:
            return {}
        s0 = ss[0]
        cores = [s0, s0[2:], s0[3:]] if re.match(r"\d{2}[A-Z]", s0) else [s0]
        out = {}
        for core in cores:
            for name, key in (("full", core + "".join(ss[1:])), ("sf", core + "".join(ss[1:-1])), ("style", core)):
                if len(key) >= 5 and any(key in x for x in corp):
                    out.setdefault(name, core[:0] + str(len(core)))
        return out
    m["lv_im"] = {c: lv(c) for c in im}
    m["lv_ie"] = {c: lv(c) for c in ie}
    m["cnt"] = {k: collections.Counter(n for v in m[k].values() for n in v) for k in ("lv_im", "lv_ie")}
    return m


def mlb(U):
    cs = C(U, "46a4c6b519324e36"); base = D("aHR0cHM6Ly93d3cubWxiLWtvcmVhLmNvbQ=="); gap(urllib.parse.urlsplit(base).netloc)
    m = {"n": len(cs), "shapes": collections.Counter(shape(c) for c in cs).most_common(4)}
    m["rob"], _ = rob(base)
    m["pages"] = []
    for c in cs:
        p = pinfo(base + "/product-detail/" + urllib.parse.quote(c), cs, r'"price":\{[^{}]{0,160}\}|canonical"\s+href="[^"]+"')
        p["code"] = c
        m["pages"].append(p)
    return m


def calvin(U):
    cs = C(U, "c0e9ee2a2c0d109f"); base = D("aHR0cHM6Ly93d3cuY2Fsdmlua2xlaW4uY28ua3I="); gap(urllib.parse.urlsplit(base).netloc)
    m = {"n": len(cs), "shapes": collections.Counter(shape(c) for c in cs).most_common(4)}
    m["rob"], sms = rob(base)
    urls, m["maps"] = smap(sms or [base + "/sitemap_index.xml", base + "/sitemap.xml"], n=12)
    cores = {}
    for u in urls:
        for x in re.findall(r"SEA-([0-9A-Z]+)", urllib.parse.unquote(u).upper()):
            cores.setdefault(x, u)
    m["n_urls"], m["n_cores"], m["core_samples"] = len(urls), len(cores), list(cores)[:12]
    res = {}
    for c in cs:
        k = KEY(c)
        tiers = {}
        for core in cores:
            if k.endswith(core) or k[1:].endswith(core):
                tiers.setdefault("suffix", core)
            elif len(core) >= 6 and core in k:
                tiers.setdefault("in", core)
            elif len(core) >= 8 and core[:-3] in k:
                tiers.setdefault("style", core)
        res[c] = tiers
    m["match"] = res
    hit = [cores[t] for v in res.values() for t in v.values()][:2]
    m["pages"] = [pinfo(u, cs) for u in hit]
    return m


def newera(U):
    cs = C(U, "b54829b77d6f65ea"); base = D("aHR0cHM6Ly93d3cubmV3ZXJhY2Fwa29yZWEuY29t"); gap(urllib.parse.urlsplit(base).netloc)
    m = {"n": len(cs), "shapes": collections.Counter(shape(c) for c in cs).most_common(3)}
    m["rob"], sms = rob(base)
    m["sm"] = smap(sms or [base + "/sitemap.xml"], n=3)[1]
    m["pages"] = [pinfo(base + f"/shop/shopdetail.html?branduid={b}", cs, r"\b[16]\d{7}\b") for b in (11262315, 11261967, 11258067, 3365725, 3359474)]
    lists, uids, hits = [], set(), {}
    for x in ("003", "019", "045", "076", "098", "192", "225", "256"):
        t, fu, st = T(base + f"/shop/shopbrand.html?xcode={x}&type=X")
        u_ = set(re.findall(r"branduid=(\d+)", t or ""))
        uids |= u_
        lists.append([x, st, len(t or ""), len(u_), len(set(re.findall(r"\b[16]\d{7}\b", re.sub(r"<[^>]+>", " ", t or ""))))])
        hits.update(scan(t, cs))
    m["lists"], m["n_uids"], m["list_hits"] = lists, len(uids), hits
    return m


# ---------- t3 ----------
def vw(U):
    cs = C(U, "29b1eced7cdb728b"); base = D("aHR0cHM6Ly92aXZpZW5uZXdlc3R3b29kLmty"); gap(urllib.parse.urlsplit(base).netloc)
    m = {"n": len(cs), "shapes": collections.Counter(shape(c) for c in cs).most_common(4)}
    m["rob"], sms = rob(base)
    m["sm"] = smap(sms or [base + "/sitemap.xml"], n=3)[1]
    m["pages"] = [pinfo(base + f"/shop/product/product_view?product_cd={p}", cs, r"\bV[A-Z]{3}[A-Z0-9]{6}\b|\b\d[0-9A-Z]{7}[- ]?[A-Z0-9]{5}\b") for p in (114070, 114212, 113663, 109331, 110646)]
    return m


def apc(U):
    cs = C(U, "a43915481c3b48d8"); m = {"n": len(cs), "shapes": collections.Counter(shape(c) for c in cs).most_common(4)}
    for key, base in (("apc", D("aHR0cHM6Ly93d3cuYXBjLWtvcmVhLmNvbQ==")), ("idl", D("aHR0cHM6Ly93d3cuaWRsb29rbWFsbC5jb20="))):
        gap(urllib.parse.urlsplit(base).netloc)
        s = {}
        s["rob"], sms = rob(base)
        s["sm"] = smap(sms or [base + "/sitemap.xml"], n=3)[1]
        t, fu, st = T(base + "/")
        pl = links(t, base, r'href="([^"]*productDetail[^"]*)"')
        s["home"] = [st, len(t or ""), len(pl), sn(t or "", r"__INITIAL_STATE__|__NEXT_DATA__|window\.__", 2, 80, 0)]
        rx = r"\b[A-Z]{5}-?[A-Z]\d{5}[- ]?[A-Z]{3}\b|\b[A-Z]{2}\d{2}[A-Z0-9]{7,}\b"
        cand = (pl[:4] or []) + ([base + "/product/productDetail?pcode=P000144541"] if key == "apc" else [])
        s["pages"] = [pinfo(u, cs, rx) for u in cand[:5]]
        m[key] = s
    return m


def kolon_brand(path, cs, rx, k=10):
    base = pf.KOLON; gap(urllib.parse.urlsplit(base).netloc)
    t, fu, st = T(base + path)
    pl = links(t, base, r'href="(/(?:Brands/[^"/]+/)?Product/K[0-9A-Z]+)"')
    o = {"list": [st, len(t or ""), len(pl)], "list_hits": scan(t, cs), "rx_list": list(dict.fromkeys(re.findall(rx, t or "")))[:10]}
    o["pages"] = [pinfo(u, cs, rx) for u in pl[:k]]
    return o


def reqins(U):
    cs = C(U, "e84603b155e0c992")
    m = {"n": len(cs), "shapes": collections.Counter(shape(c) for c in cs).most_common(3)}
    m["kolon"] = kolon_brand("/Brands/Reqins", cs, r"\b[A-Z]{2}\d{5}\b")
    return m


def barebones(U):
    cs = C(U, "8bc604df0589c292")
    m = {"n": len(cs), "shapes": collections.Counter(shape(c) for c in cs).most_common(3)}
    for key, base in (("liv", D("aHR0cHM6Ly9iYXJlYm9uZXNsaXZpbmcua3I=")), ("cokr", D("aHR0cHM6Ly9iYXJlYm9uZXMuY28ua3I="))):
        gap(urllib.parse.urlsplit(base).netloc)
        s = {}
        s["rob"], sms = rob(base)
        urls, s["sm"] = smap(sms or [base + "/sitemap.xml"], n=4)
        t, fu, st = T(base + "/")
        s["home"] = [st, str(fu)[-60:], len(t or ""), sn(re.sub(r"<[^>]+>", " ", t or ""), r"사업자\s*등록\s*번호|상호|통신판매업|수입", 3, 120, 40)]
        pu = [u for u in urls if re.search(r"/product/|/goods/|/shop_view|/products/", u)]
        s["n_prod"] = len(pu)
        s["pages"] = [pinfo(u, cs, r"LIV-?\d{3}") for u in spread(pu, 5)]
        m[key] = s
    m["kolon"] = kolon_brand("/Brands/barebones", cs, r"LIV-?\d{3}", k=6)
    return m


def fjall(U):
    cs = C(U, "dea594cf8078bc4d"); base = D("aHR0cHM6Ly93d3cuZmphbGxyYXZlbi5jby5rcg=="); gap(urllib.parse.urlsplit(base).netloc)
    m = {"n": len(cs), "shapes": collections.Counter(shape(c) for c in cs).most_common(3)}
    m["rob"], _ = rob(base)
    t, fu, st = T(base + "/app")
    cats = list(dict.fromkeys(re.findall(r"/app/category/lists/(\d{3,12})", t or "")))
    m["home"], m["n_cats"] = [st, len(t or "")], len(cats)
    titles, hits, lp = {}, {}, []
    for cat in cats[:30]:
        if time.time() > T_END - 300:
            m["cut"] = True; break
        t, fu, st = T(base + f"/app/category/lists/{cat}")
        tx = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t or ""))
        f5 = re.findall(r"\((\d{5}[A-Z]?)\)", tx); f8 = re.findall(r"\((\d{8})\)", tx)
        for x in f5 + f8:
            titles[x] = 1
        hits.update(scan(t, cs))
        lp.append([cat, st, len(t or ""), len(f5), len(f8), len(set(re.findall(r"/app/product/detail/(\d+)", t or "")))])
    m["lists"], m["n_models"], m["hits"] = lp, len(titles), hits
    m["model_hits"] = [c for c in cs if any(segs(c) and segs(c)[0][:5] == x[:5] for x in titles)]
    return m


def patagonia(U):
    cs = C(U, "228014d540dcf2cf"); base = D("aHR0cHM6Ly93d3cucGF0YWdvbmlhLmNvLmty"); gap(urllib.parse.urlsplit(base).netloc)
    m = {"n": len(cs), "shapes": collections.Counter(shape(c) for c in cs).most_common(3)}
    m["rob"], _ = rob(base)
    try:
        r = requests.get(base + "/robots.txt", headers={"User-Agent": pf.OLD_UA}, timeout=25)
        m["rob_old"] = [r.status_code, [l.strip()[:100] for l in r.text.splitlines() if re.match(r"(?i)\s*(disallow|allow|user-agent)", l)][:30]]
    except Exception as e:
        m["rob_old"] = f"{type(e).__name__}"
    ids = ["0000003177", "0000002776?color=INBK", "0000002612", "0000003095", "0000003344?color=BLK", "0000003528"]
    m["pages"] = [pinfo(base + "/shop/goodsView/" + i, cs, r"Style No\.\s*\d{5}[A-Z]\d|\(\d{5}[A-Z]\d\)") for i in ids]
    return m


# ---------- t4: 국내 판매처(승인된 품번 검색 주소) — 품번으로만 ----------
SWEEP = ["5c37fa92010f1c58", "f03b11a9bb110a8a", "e59e0fa326868422", "270841ea96d513bc", "07c7a5269ef3138f", "516a266f1abaff85", "d15cbc5944ef17a1", "eb467da6aaa26bc4", "fb5ef5058ea488c1", "e6ff52810809a38f",
         "e047e8b6ae118241", "cf461d79a9b13410", "b5087df512dc656b", "1e28b2651a6d1b24", "5793d9e66ff66b65", "7e73381bfe6a02f9", "4167b30fb46bd6cc", "dae2928050707d95", "8d49db906206db23"]
CAP = 20


def art(q):
    out = []
    for ch, host, shop in pf.ART_CH:
        gap(host)
        try:
            d = pf._json(pf._art_get(pf.ART_SEARCH.format(h=host, q=urllib.parse.quote(q), ch=ch)))
        except Exception as e:
            out.append([shop, f"ERR {type(e).__name__}: {str(e)[:60]}"]); continue
        rows = d.get("SEARCH") if isinstance(d.get("SEARCH"), list) else []
        out.append([shop, d.get("SEARCH_COUNT"), [[x.get("BRAND_EN_NAME"), x.get("STYLE_INFO"), x.get("NRMAL_AMT"), x.get("PRDT_DC_PRICE"), x.get("MNFTR_NAME"),
                                                   x.get("PRDT_NO"), str(x.get("PRDT_NAME") or "")[:50]] for x in rows[:5] if isinstance(x, dict)]])
    return out


def smk(q):
    gap(pf.SMK_HOST)
    t, fu, st = T(pf.SMK_SEARCH.format(q=urllib.parse.quote(q)))
    if not t:
        return ["ERR", fu]
    mm = re.search(r'search_rec_cnt"[^>]*>\s*([\d,]+)', t)
    cards = [[pc, unescape(br).strip(), unescape(nm).strip()[:50]] for pc, br, nm in pf._SMK_CARD.findall(t)][:5]
    return [mm.group(1) if mm else ("0" if "검색 결과가 없습니다" in t else None), cards]


def r29(q):
    for h_ in pf.R29_HOSTS:
        gap(h_)
    try:
        d = pf._json(pf._r29_get(pf.R29_SEARCH.format(urllib.parse.quote(q))))
    except Exception as e:
        return ["ERR", f"{type(e).__name__}: {str(e)[:60]}"]
    its = d.get("data") or []
    kq = KEY(q)
    hs = [[x.get("frontBrandNameEng"), x.get("frontBrandNo"), x.get("itemNo"), str(x.get("itemName") or "")[:70], x.get("consumerPrice"), x.get("sellPrice") or x.get("lastSalePrice")]
          for x in its if isinstance(x, dict) and kq and kq in KEY(x.get("itemName"))]
    return [len(its), hs[:4]]


def r29_page(no):
    t, fu, st = T(f"{pf.R29_WWW}/products/{no}")
    rows = re.findall(r'<td[^>]*data-stn-id="([^"]*)"[^>]*>\s*([^<]{0,160}?)\s*<', t or "")
    return {"st": st, "seller": [[a.rsplit("_", 1)[-1][:24], unescape(b)[:90]] for a, b in rows if re.search(r"(?i)상호|제조|수입|판매|A/S|보증", a + b)][:8],
            "direct": sn(re.sub(r"<[^>]+>", " ", t or ""), r"직수입|병행수입|구매대행|해외\s*배송|A/S\s*불가", 2, 100, 40),
            "ld": [{k: str(n.get(k))[:80] for k in ("name", "sku", "mpn") if n.get(k)} for n in pf._ld_nodes(t or "") if pf._types(n) & {"product"}][:1],
            "offers": [(o_.get("price"), o_.get("priceSpecification")) for n in pf._ld_nodes(t or "") if pf._types(n) & {"product"}
                       for o_ in (n.get("offers") if isinstance(n.get("offers"), list) else [n.get("offers")]) if isinstance(o_, dict)][:2]}


def t4(U, o):
    for b in SWEEP:
        cs = C(U, b)
        if not cs:
            continue
        if time.time() > T_END - 120:
            o["cut_at"] = b; break
        rb = {"n": len(cs), "shapes": collections.Counter(shape(c) for c in cs).most_common(4), "codes": {}}
        for c in cs[:CAP]:
            if time.time() > T_END - 120:
                rb["cut"] = True; break
            qs = list(dict.fromkeys([c, KEY(c)]))
            r_ = {"art": art(c), "smk": smk(c), "r29": [r29(q) for q in qs]}
            if len(qs) > 1:
                r_["art2"] = art(qs[1])
            rb["codes"][c] = r_
        hit29 = [h_[2] for r_ in rb["codes"].values() for x in r_["r29"] if isinstance(x, list) and len(x) > 1 and isinstance(x[1], list) for h_ in x[1]]
        if hit29:
            rb["r29_page"] = r29_page(hit29[0])
        o[b] = rb


def main():
    U = erp_unc() or {}
    o = {"task": TASK, "n_brands": len(U)}
    if TASK == "m":
        safe(o, "melissa", lambda: melissa(U))
        mm = o.get("melissa") or {}
        allc = C(U, "8d49db906206db23")
        o["by_shape"] = {s: [sum(1 for c in allc if shape(c) == s), sum(1 for c in mm.get("hit_full", []) if shape(c) == s), sum(1 for c in mm.get("hit_seg", []) if shape(c) == s)] for s in {shape(c) for c in allc}}
        o["mall_shapes"] = collections.Counter(shape(x) for p in mm.get("pages", []) for x in p.get("rx", [])).most_common(6)
        for p in mm.get("pages", []):
            p.pop("lbl", None); p.pop("title", None)
    elif TASK == "t1":
        for k, f in (("melissa", melissa), ("courreges", courreges), ("lowa", lowa), ("deuter", deuter), ("superga", superga)):
            safe(o, k, lambda f=f: f(U))
    elif TASK == "t2":
        for k, f in (("isabel", isabel), ("mlb", mlb), ("calvin", calvin), ("newera", newera)):
            safe(o, k, lambda f=f: f(U))
    elif TASK == "t3":
        for k, f in (("vw", vw), ("apc", apc), ("reqins", reqins), ("barebones", barebones), ("fjall", fjall), ("patagonia", patagonia)):
            safe(o, k, lambda f=f: f(U))
    elif TASK == "t4":
        safe(o, "sweep", lambda: t4(U, o))
    enc_out(o)


if __name__ == "__main__":
    main()
