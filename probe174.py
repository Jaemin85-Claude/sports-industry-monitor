# 임시 시험(병합 안 함 · PR 전에 지움): 174차 — 언더아머 한국 공식몰 다시 열림 확인 · 캉골코리아 · 코오롱몰 스톤아일랜드 · 포켓몬 스토어(결과는 암호화)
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
import hashlib, urllib.request, datetime, requests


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


def prices():
    u = f"https://raw.githubusercontent.com/{os.environ.get('GITHUB_REPOSITORY')}/main/docs/prices.json"
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": pf.UA}), timeout=60) as r:
        return json.loads(r.read())


def seg(c):
    return re.split(r"[-.]", c)[0]


def gaps(P, raw):
    """읽는 브랜드 목록 품번 중 ERP 규칙 ①②③에 안 맞고 국내 상태 none도 아닌 것(kr_none 꼬리표는 못 봄 — 파일 상품 상태만)"""
    sku_c, sku_m, rep, krst = set(), set(), collections.defaultdict(list), {}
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
        elif it.get("kind") == "sku" and it.get("kr_status"):
            krst[(b, c)] = it["kr_status"]
    out = collections.defaultdict(list)
    for it in raw:
        if not isinstance(it, dict):
            continue
        b = pf._SKU_AL.get(pf._SKU_KEY(str(it.get("brand") or "")))
        c = str(it.get("code") or "").upper()
        cn = pf._sku_norm(c)
        if not b or not cn:
            continue
        if (b, c) in sku_c or (b, seg(c)) in sku_m or any(r and c.startswith(r) for r in rep.get(b, ())):
            continue
        out[b].append({"c": cn, "st": krst.get((b, cn)), "infile": any(x[1] == cn for x in krst)})
    return out




def reset(ua):
    pf.HDR["User-Agent"] = ua
    pf._ROB.clear(); pf._BLOCKED.clear(); pf._DOWN.clear(); pf._HCOUNT.clear()


def pg(u):
    try:
        r = pf.get(u)
        t = r.text
        return r, {"st": r.status_code, "final": r.url[-90:], "len": len(t), "title": (re.findall(r"<title[^>]*>([^<]{0,90})", t) or [""])[0].strip(), "ld": t.count("application/ld+json")}
    except Exception as e:
        return None, {"err": f"{type(e).__name__}: {str(e)[:160]}"}


def ua_task(raw, P):
    o = {}
    reps = [p for p in pf.PRODUCTS if p.get("brand") == "언더아머" and (p.get("urls") or {}).get("KR")]
    for nm, ua in (("new", pf.UA), ("old", pf.OLD_UA)):
        reset(ua)
        rr = []
        for p in reps:
            e = {"id": p["id"]}
            try:
                (full, ex), u = pf.fetch_one(p, "KR")
                e["v"] = [full, {k: v for k, v in (ex or {}).items() if k in ("lst", "cur_price", "by")}]
            except Exception as ex_:
                e["err"] = f"{type(ex_).__name__}: {str(ex_)[:160]}"
            rr.append(e)
        o["rep_" + nm] = rr
    reset(pf.UA)
    try:
        o["maps"] = pf._robots_maps("www.underarmour.co.kr")[:10]
    except Exception as e:
        o["maps_err"] = str(e)[:150]
    # 사이트맵 첫 파일 몇 개 — 상품 주소 꼴
    smp = []
    for sm in (o.get("maps") or [])[:3]:
        r, m = pg(sm)
        if r is not None:
            locs = re.findall(r"<loc>([^<]+)</loc>", r.text)
            m["n"] = len(locs); m["ex"] = locs[:6]
        smp.append(m)
    o["maps_ex"] = smp
    # ERP 언더아머 모델 — 한국 공식몰 모델 페이지
    models = collections.OrderedDict()
    for it in raw:
        if isinstance(it, dict) and pf._SKU_AL.get(pf._SKU_KEY(str(it.get("brand") or ""))) == "언더아머":
            c = pf._sku_norm(it.get("code"))
            if re.match(r"^\d{7}", c):
                models.setdefault(c[:7], []).append(c)
    have = {}
    for it in P.get("items") or []:
        if it.get("brand") == "언더아머":
            kr = ((it.get("m") or {}).get("KR") or {})
            have[str(it.get("code"))] = [kr.get("p"), kr.get("shop"), kr.get("src"), it.get("kind"), it.get("kr_status")]
    res = {}
    t1 = time.time()
    for mdl, cs in models.items():
        if time.time() - t1 > 900:
            res[mdl] = {"skip": "시간"}; continue
        e = {"codes": cs, "have": have.get(mdl)}
        for u in (f"https://www.underarmour.co.kr/ko-kr/p/x/{mdl}.html",):
            r, m = pg(u)
            e["pg"] = m
            if r is not None:
                t = r.text
                try:
                    full, ex = pf.page_price(t, mdl, "KRW", [mdl])
                    e["pp"] = [full, {k: v for k, v in (ex or {}).items() if k in ("lst", "cur_price", "by")}]
                except Exception as ex_:
                    e["pp_err"] = f"{type(ex_).__name__}: {str(ex_)[:150]}"
                cols = sorted(set(re.findall(rf"{mdl}-(\d{{3}})", t)))
                e["cols"] = cols[:30]
                e["erp_cols_on_page"] = {c: (c.split("-")[1] in cols if "-" in c else None) for c in cs}
                e["prices"] = sorted(set(re.findall(r'"price"\s*:\s*"?([\d.]+)', t)))[:10]
                e["strike"] = re.findall(r'class="[^"]*(?:strike-through|list)[^"]*"[^>]*>\s*(?:<[^>]+>\s*)*([\d,]+)', t)[:5]
        res[mdl] = e
    o["models"] = res
    return o


def kangol_task(raw):
    reset(pf.UA)
    o = {"codes": [str(it.get("code")) for it in raw if isinstance(it, dict) and re.sub(r"[^a-z]", "", str(it.get("brand") or "").lower()) == "kangol"]}
    base = "https://kangolkorea.com"
    r, m = pg(base + "/")
    o["home"] = m
    if r is not None:
        t = r.text
        links = list(dict.fromkeys(re.findall(r'href="(/product/[^"]+?/\d+/[^"]*)"', t)))[:5]
        o["links"] = links
        try:
            o["maps"] = pf._robots_maps("kangolkorea.com")[:5]
        except Exception as e:
            o["maps_err"] = str(e)[:120]
        pp = []
        for l_ in links[:3]:
            r2, m2 = pg(base + l_)
            if r2 is not None:
                t2 = r2.text
                m2["name"] = pf._ld_name(t2)
                m2["sku"] = re.findall(r'"sku"\s*:\s*"([^"]+)"', t2)[:3]
                m2["mpn"] = re.findall(r'"mpn"\s*:\s*"([^"]+)"', t2)[:3]
                i = t2.find("infoArea")
                m2["info"] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t2[i:i + 5000]))[:700] if i >= 0 else ""
                m2["codes_in"] = re.findall(r"\bK\d{4}[A-Z]{0,3}\b", t2)[:10]
            pp.append(m2)
        o["pages"] = pp
        # ERP 품번 검색(카페24 검색 주소)
        srch = {}
        for c in o["codes"][:3]:
            r3, m3 = pg(base + "/product/search.html?keyword=" + urllib.parse.quote(c.split("-")[0]))
            if r3 is not None:
                m3["hits"] = list(dict.fromkeys(re.findall(r'href="(/product/[^"]+?/\d+/[^"]*)"', r3.text)))[:5]
            srch[c] = m3
        o["search"] = srch
    return o


def stone_task(raw):
    reset(pf.UA)
    o = {"codes": [[str(it.get("code")), str(it.get("name") or "")[:60]] for it in raw if isinstance(it, dict) and re.sub(r"[^a-z]", "", str(it.get("brand") or "").lower()) == "stoneisland"]}
    u = pf.KOLON + "/Brands/STONEISLAND"
    r, m = pg(u)
    o["brand_pg"] = m
    if r is not None:
        t = r.text.replace('\\"', '"')
        dec = json.JSONDecoder()
        for mm in re.finditer(r'"productSearchCodes":\s*', t):
            try:
                d, _ = dec.raw_decode(t, mm.end())
            except ValueError:
                continue
            if isinstance(d, dict) and isinstance(d.get("results"), list):
                o["total"] = (d.get("page") or {}).get("totalCount")
                o["items"] = [{"code": x.get("code"), "name": str(x.get("name"))[:90], "sbn": x.get("supplierBrandName"), "price": (x.get("price") or {}).get("price"),
                               "wish": (x.get("price") or {}).get("wishPrice"), "color": x.get("color")} for x in d["results"][:40]]
                break
        o["list_links"] = list(dict.fromkeys(re.findall(r'href="(/Brands/STONEISLAND/List/\d+)"', t)))[:5]
        if o.get("items"):
            k = o["items"][0]["code"]
            r2, m2 = pg(pf.KOLON + f"/Product/{k}")
            if r2 is not None:
                t2 = r2.text
                i = t2.find("수입")
                m2["imp"] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t2[max(0, i - 400):i + 600]))[:600] if i >= 0 else ""
                m2["mfr"] = re.findall(r"(?:제조자|수입자|제조사|수입원)[^<]{0,10}</[^>]+>\s*<[^>]+>([^<]{0,80})", t2)[:4]
            o["page"] = m2
    return o


def pokemon_task(raw):
    reset(pf.UA)
    o = {"codes": [[str(it.get("code")), str(it.get("name") or "")[:60]] for it in raw if isinstance(it, dict) and "pokemon" in re.sub(r"[^a-z]", "", str(it.get("brand") or "").lower())]}
    for u in ("https://www.pokemonstore.co.kr/", "https://m.pokemonstore.co.kr/pages/product/product-list.html?categoryNo=488339&depth=1", "https://pokemoncard.co.kr/card/category/info1"):
        r, m = pg(u)
        if r is not None:
            t = r.text
            m["prod_links"] = list(dict.fromkeys(re.findall(r'(product-detail\.html\?productNo=\d+|/card/\d+)', t)))[:8]
            m["krw"] = re.findall(r"\d{1,3}(?:,\d{3})+\s*원", t)[:6]
            m["scripts"] = re.findall(r'<script[^>]+src="([^"]+)"', t)[:6]
        o[u] = m
    return o


def main():
    t0 = time.time()
    raw = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    P = prices()
    out = {"n_raw": len(raw)}
    jobs = (("ua", lambda: ua_task(raw, P)),) if TASK == "ua" else (("kangol", lambda: kangol_task(raw)), ("stone", lambda: stone_task(raw)), ("pokemon", lambda: pokemon_task(raw)))
    for nm, fn in jobs:
        try:
            out[nm] = fn()
        except Exception:
            out[nm] = {"err": traceback.format_exc()[-1500:]}
    out["secs"] = int(time.time() - t0)
    enc_out(out)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
