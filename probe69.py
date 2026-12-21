# 임시 시험(병합 안 함 · PR 전에 지움): 69차 — AK몰(백화점몰)·칼하트 WIP·데우스·노아 국내 몰 품번 찾기(결과는 암호화)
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

AKB = ["ECCO", "SKECHERS", "FITFLOP", "CALVIN KLEIN", "LACOSTE", "TOMMY HILFIGER", "J.LINDEBERG", "BARBOUR", "PAUL SMITH", "NEW ERA", "OUR LEGACY", "KENZO",
       "DIESEL", "CARHARTT", "FILA", "HELEN KAMINSKI", "POLO RALPH LAUREN", "MAX MARA", "TOD'S", "VIVIENNE WESTWOOD", "APC", "MARNI", "CRYSTAL HAZE", "AURALEE",
       "JACQUEMUS", "AUTRY", "COMME DES GARCONS", "HUMAN MADE", "DANTON", "COURREGES", "SPORTY AND RICH", "HYDROFLASK", "PATAGONIA", "OAKLEY", "MAISON MARGIELA"]


def cards(t, host_rx):
    """검색 결과의 상품 주소와 둘레 글(앞뒤 600자)"""
    out = []
    for m in re.finditer(host_rx, t or ""):
        a, b = max(0, m.start() - 600), m.end() + 600
        out.append((m.group(1), re.sub(r"<[^>]+>", " ", t[a:b])))
    return out


def t1():
    U = erp_unc() or {}
    o = {"n_unc": len(U)}
    gap("www.akmall.com")
    t, fin, st = T("https://www.akmall.com/")
    o["home"] = [st, fin, len(t or ""), tag(t), bot_marks(t)]
    o["home_search"] = list(dict.fromkeys(re.findall(r'(?:action|href|url)\s*[=:]\s*["\']([^"\']*[Ss]earch[^"\']{0,120})', t or "")))[:25]
    PAT = ["https://www.akmall.com/search/SearchMain.do?keyword={}", "https://www.akmall.com/search/searchMain.do?keyword={}",
           "https://www.akmall.com/search/SearchMain.do?searchTerm={}", "https://www.akmall.com/search/totalSearch.do?keyword={}"]
    good = None
    for p in PAT:
        u = p.format("ECCO")
        ok = pf.robots_ok(u)
        if not ok[0]:
            o.setdefault("pat", []).append([p, "robots", ok[1][:50]]); continue
        tt, ff, ss = T(u)
        n = len(set(re.findall(r"goods_id=(\d+)", tt or "")))
        o.setdefault("pat", []).append([p, ss, (ff or "")[-80:], len(tt or ""), n, tag(tt), bot_marks(tt)])
        if n and not good:
            good = p
    o["good"] = good
    if good:
        res = {}
        for b in AKB:
            codes = U.get(H(b), [])[:3]
            e = []
            for c in codes:
                if time.time() > T_END - 240:
                    break
                tt, ff, ss = T(good.format(urllib.parse.quote(c)))
                cs = cards(tt, r'goods_id=(\d+)')
                gids = list(dict.fromkeys(g for g, _ in cs))
                hit = [g for g, txt in cs if KEY(c) in KEY(txt)]
                hitm = [g for g, txt in cs if KEY(re.split(r"[-_. ]", c)[0]) in KEY(txt)]
                ee = {"st": ss, "n": len(gids), "hit": hit[:3], "hitm": hitm[:3], "empty": bool(re.search(r"검색\s*결과가\s*없|결과가 없습니다|일치하는 상품이 없", tt or ""))}
                if hit or hitm:
                    g = (hit or hitm)[0]
                    pt, pfn, pst = T(f"https://www.akmall.com/goods/GoodsDetail.do?goods_id={g}")
                    ee["page"] = {"st": pst, "len": len(pt or ""), "title": tag(pt), "code_in": KEY(c) in KEY(pt or ""),
                                  "lbl": sn(pt, r"(모델명|품번|상품코드|스타일|제조사|판매자|브랜드|정상가|판매가|할인가|최대혜택가|소비자가)", 10, 140, 10),
                                  "ld": re.findall(r'"(?:sku|mpn|price|priceCurrency|seller)"\s*:\s*"?([^",}]{1,60})', pt or "")[:12],
                                  "meta": re.findall(r'<meta\s+property="(?:product:price:amount|og:title)"\s+content="([^"]{0,100})"', pt or "")[:4]}
                e.append(ee)
            res[H(b)] = {"n": len(U.get(H(b), [])), "q": e}
        o["ak"] = res
    return o


def t2():
    U = erp_unc() or {}
    o = {}
    # ---- 칼하트 WIP 국내 공식몰(웍스아웃)
    try:
        codes = U.get(H("CARHARTT"), [])
        o["carhartt_shapes"] = sorted(set(re.sub(r"[0-9]", "9", re.sub(r"[A-Z]", "A", c)) for c in codes))
        for host in ("www.carhartt-wip.co.kr", "www.worksout.co.kr"):
            gap(host)
            t, fin, st = T(f"https://{host}/")
            e = {"home": [st, (fin or "")[-60:], len(t or ""), tag(t), bot_marks(t)],
                 "search_links": list(dict.fromkeys(re.findall(r'(?:action|href)\s*=\s*["\']([^"\']*(?:search|Search)[^"\']{0,100})', t or "")))[:10],
                 "prod_links": list(dict.fromkeys(re.findall(r'href="([^"]*(?:/product[s]?/|/goods/|/p/)[^"]{0,100})"', t or "")))[:8]}
            try:
                r = pf.requests.get(f"https://{host}/robots.txt", headers=pf.HDR, timeout=20)
                e["rob"] = rob_lines(r.text)[:25]
            except Exception as ex:
                e["rob"] = str(ex)[:80]
            for c in codes[:3]:
                for q in (f"https://{host}/search?keyword={urllib.parse.quote(c)}", f"https://{host}/search?q={urllib.parse.quote(c)}"):
                    ok = pf.robots_ok(q)
                    if not ok[0]:
                        e.setdefault("q", []).append(["robots"]); continue
                    tt, ff, ss = T(q)
                    e.setdefault("q", []).append([ss, (ff or "")[-60:], len(tt or ""), tt.count(c) if tt else 0, KEY(re.split(r"[-_ ]", c)[0]) in KEY(tt or "")])
            o[host] = e
    except Exception:
        o["carhartt_err"] = traceback.format_exc()[-800:]
    # ---- 데우스·노아 국내 공식몰(카페24) 검색 결과 상품 → 상품 페이지 품번
    for b, base in (("DEUS EX MACHINA", "https://www.deuskorea.com"), ("NOAH", "https://noahkr.com")):
        try:
            gap(urllib.parse.urlsplit(base).netloc)
            codes = U.get(H(b), [])
            e = []
            for c in codes[:2]:
                r = pf.get(f"{base}/product/search.html?banner_action=&keyword={urllib.parse.quote(c)}")
                ls = list(dict.fromkeys(re.findall(r'href="(/product/[^"]+?/\d+/)', r.text or "")))
                ee = {"st": r.status_code, "n": len(ls), "empty": pf._cafe24_empty(r)}
                for l in ls[:2]:
                    t, fin, st = T(base + l)
                    try:
                        full, ex = pf.cafe24_full(t or ""); pr = [full, ex.get("cur_price")]
                    except Exception as e2:
                        pr = [f"{type(e2).__name__}: {str(e2)[:80]}"]
                    ee.setdefault("pages", []).append({"st": st, "title": tag(t), "code_in": KEY(c) in KEY(t or ""), "mdl_in": KEY(re.split(r"[-_ ]", c)[0]) in KEY(t or ""),
                                                       "pr": pr, "lbl": sn(t, r"(상품코드|모델|품번|스타일|자체상품코드|Style)", 4, 140, 10)})
                e.append(ee)
            # 카테고리 목록 1쪽 상품 몇 개의 품번 칸(품번 꼴 확인)
            t, fin, st = T(base + "/")
            cat = list(dict.fromkeys(re.findall(r'href="(/product/list\.html\?cate_no=\d+)"', t or "")))[:1]
            samp = []
            for cl in cat:
                tt, ff, ss = T(base + cl)
                for l in list(dict.fromkeys(re.findall(r'href="(/product/[^"]+?/\d+/)', tt or "")))[:3]:
                    pt, pfn, pst = T(base + l)
                    samp.append({"title": tag(pt), "lbl": sn(pt, r"(상품코드|모델|품번|스타일|자체상품코드|Style|자체 상품코드)", 4, 140, 10),
                                 "codes": list(dict.fromkeys(re.findall(r"\b[A-Z]{2,4}\d{4,6}[A-Z]?(?:-[A-Z]{2,4})?\b", re.sub(r"<script.*?</script>", " ", pt or "", flags=re.S))))[:8]})
            o[H(b)] = {"q": e, "samp": samp}
        except Exception:
            o[H(b) + "_err"] = traceback.format_exc()[-800:]
    # ---- 알트라(사이트맵 주소 다시 — www 없는 주소)
    try:
        codes = U.get(H("ALTRA"), [])
        gap("www.altra.co.kr"); gap("altra.co.kr")
        r = pf.requests.get("https://www.altra.co.kr/robots.txt", headers=pf.HDR, timeout=20)
        o["altra_rob"] = rob_lines(r.text)[:20]
        sm = re.findall(r"(?im)^sitemap:\s*(\S+)", r.text or "")
        idx = pf._IdxL()
        for s in (sm or ["https://www.altra.co.kr/sitemap.xml", "https://altra.co.kr/sitemap.xml"]):
            h = urllib.parse.urlsplit(s).netloc
            idx = pf._sm_walk([s], h, "/product/", budget=40)
            if idx:
                break
        al, pgs = collections.Counter(), []
        for u in list(idx)[:70]:
            if time.time() > T_END - 200:
                break
            t, fin, st = T(u)
            g = re.findall(r"\bAL0A[0-9A-Z]{4,}\b", t or "", re.I)
            al.update(set(x.upper() for x in g))
            pgs.append([st, len(set(g)), [c for c in codes if KEY(c) in KEY(t or "") or KEY(c)[:7] in KEY(t or "")][:3]])
        o["altra"] = {"sm": sm, "n_idx": len(idx), "partial": getattr(idx, "partial", None), "n_read": len(pgs), "n_with_al0a": sum(1 for p in pgs if p[1]),
                      "al0a_samp": list(al)[:15], "hits": [p for p in pgs if p[2]]}
    except Exception:
        o["altra_err"] = traceback.format_exc()[-800:]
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
