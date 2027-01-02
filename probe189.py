# 임시 시험(병합 안 함 · PR 전에 지움): 189차 — 호카 새 국내 공식몰 상품 목록 전체(수기 입력 후보용) · 29CM·a-rt 뉴발란스 상품 확인(결과는 암호화)
# 우리 봇 이름(price_fetch get) · robots.txt 준수(/api 등 막힌 곳 안 감) · 봇 확인 화면이면 멈춤(우회 없음) · 번호 훑기 없음(사이트맵·목록 화면에 나온 상품만)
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
    parts = []
    for m in re.finditer(r'self\.__next_f\.push\(\[\d+,\s*"((?:[^"\\]|\\.)*)"\]\)', html):
        try:
            parts.append(json.loads('"' + m.group(1) + '"'))
        except ValueError:
            pass
    return "".join(parts)


def objs_after(s, key, n=6):
    """'"key":{' 뒤 균형 맞는 JSON 묶음들"""
    out = []
    for m in re.finditer(re.escape(f'"{key}":') + r"\s*\{", s):
        i = m.end() - 1; dep = 0; ins = False; esc = False
        for j in range(i, min(len(s), i + 200000)):
            ch = s[j]
            if ins:
                if esc: esc = False
                elif ch == "\\": esc = True
                elif ch == '"': ins = False
                continue
            if ch == '"': ins = True
            elif ch == "{": dep += 1
            elif ch == "}":
                dep -= 1
                if dep == 0:
                    try:
                        out.append(json.loads(s[i:j + 1]))
                    except ValueError:
                        pass
                    break
        if len(out) >= n:
            break
    return out


def hoka(raw):
    erp = [{"code": str(it.get("code") or "").strip(), "name": str(it.get("name") or "")[:120], "status": it.get("status")}
           for it in raw or [] if isinstance(it, dict) and pf._SKU_AL.get(pf._SKU_KEY(str(it.get("brand") or ""))) == "호카"]
    o = {"erp": erp}
    us = list(pf._sm_walk([HK + "/sitemap.xml"], "hokakorea.co.kr", "/", max_maps=5, budget=60))
    ids = [m.group(1) for u in us for m in [re.fullmatch(r"https://hokakorea\.co\.kr/products/(\d+)", u)] if m]
    lists = [u for u in us if "/products?" in u or "/featured/" in u]
    o["n_sm_ids"], o["n_lists"] = len(ids), len(lists)
    seen = set(ids)
    extra = []
    for u in lists[:40]:   # 목록 화면(사이트맵에 적힌 것만)에 나온 상품 번호 — 사이트맵 밖 상품 찾기
        try:
            h = pf.get(u).text
        except Exception as e:
            o.setdefault("list_err", []).append(str(e)[:120]); continue
        full = h + rsc_text(h)
        for x in re.findall(r'/products/(\d{10})', full) + re.findall(r'"itemNo":"(\d{10})"', full):
            if x not in seen:
                seen.add(x); extra.append(x)
    o["n_extra_ids"] = len(extra)
    cat = []
    t0 = time.time()
    for pid in ids + extra:
        if time.time() - t0 > 780:
            o["cut"] = pid; break
        u = f"{HK}/products/{pid}"
        try:
            r = pf.get(u)
        except Exception as e:
            cat.append({"id": pid, "err": str(e)[:160]}); continue
        rs = rsc_text(r.text)
        prods = [x for x in objs_after(rs, "product", n=8) if str(x.get("id") or x.get("itemNo") or "") == pid or x.get("styleCode")]
        ga = re.search(r'"item_id":"([^"]{1,40})"[^{}]{0,800}?"item_price_type":"([^"]{1,30})","price":(\d+)', rs)
        title = re.search(r"(?is)<title[^>]*>(.*?)</title>", r.text)
        cat.append({"id": pid, "title": title.group(1).strip()[:160] if title else None,
                    "prods": [{k: x.get(k) for k in ("id", "itemNo", "styleCode", "name", "category", "categoryName", "gender", "color", "colors", "colorOptions",
                                                      "price", "originalPrice", "discountLabel", "promotion", "soldOut", "sizes") if k in x} for x in prods[:3]],
                    "ga": ga.groups() if ga else None})
    o["cat"] = cat
    return o


def nb():
    P = json.load(open("docs/prices.json"))
    its = [it for it in P.get("items") or [] if it.get("brand") == "뉴발란스"]
    by = collections.defaultdict(list)
    for it in its:
        kr = (it.get("m") or {}).get("KR") or {}
        by[kr.get("shop")].append(it.get("code"))
    o = {"shops": {k: len(v) for k, v in by.items()}}
    qs = (by.get("29cm") or [])[:4] + (by.get("grandstage") or [])[:2] + (by.get("abcmart") or [])[:2]
    for q in qs:
        e = {"q": q}
        try:
            hit, single = pf._r29_search("뉴발란스", q)
            e["r29_hit"] = [(it.get("itemNo"), it.get("frontBrandNameEng"), it.get("frontBrandNo"), str(it.get("itemName"))[:60], it.get("consumerPrice"), it.get("lastSalePrice") or it.get("sellPrice")) for it in hit][:4]
            e["r29_full"], e["r29_near"] = bool(getattr(hit, "full", False)), bool(getattr(hit, "near", False))
            if hit:
                h = pf.get(f"{pf.R29_WWW}/products/{hit[0]['itemNo']}").text
                sm = re.search(r'<td[^>]*data-stn-id="[^"]*_상호명"[^>]*>\s*([^<]{1,60}?)\s*<', h)
                e["r29_seller"] = sm.group(1) if sm else None
        except Exception as ex:
            e["r29_err"] = str(ex)[:160]
        try:
            rows, cerr = pf._art_search("뉴발란스", q)
            e["art"] = [(str(rw.get("PRDT_NO")), rw.get("NRMAL_AMT"), rw.get("PRDT_DC_PRICE"), shop) for rw, _u, shop in rows][:4]
        except Exception as ex:
            e["art_err"] = str(ex)[:160]
        o.setdefault("q", []).append(e)
    return o


def main():
    t0 = time.time()
    res = {"task": TASK}
    try:
        if TASK in ("all", "hoka"):
            res["hoka"] = hoka(erp_list())
        if TASK in ("all", "nb"):
            res["nb"] = nb()
    except Exception:
        res["err"] = traceback.format_exc()[-1500:]
    res["secs"] = round(time.time() - t0)
    print(f"끝 · {res['secs']}초")
    enc_out(res)


if __name__ == "__main__":
    main()
