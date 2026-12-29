# 임시 시험(병합 안 함 · PR 전에 지움): 161차 — 수기 입력 후보 4차 2(검색어는 시험 서버 안에서 ERP 목록으로 만듦 — 파일·로그에 안 남김): 29CM 브랜드관 상품 목록(이름·정가·지금 값·판매자·주소) + ERP 목록 품번·이름(결과는 암호화 · 대표 결정 12/27 · 12/29 29CM 후보)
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



import hashlib
_LAST = {}
def kget(u, gap=3.0):
    h = urllib.parse.urlsplit(u).netloc
    w = gap - (time.time() - _LAST.get(h, 0))
    if w > 0:
        time.sleep(w)
    _LAST[h] = time.time()
    return pf.get(u)

BH = {"079eadf888be2934": "a", "b5087df512dc656b": "b", "fb5ef5058ea488c1": "c"}
bkey = lambda b: BH.get(hashlib.sha256(re.sub(r"[^0-9A-Z]", "", str(b or "").upper()).encode()).hexdigest()[:16])
# 29CM 브랜드관 번호 · 검색어(브랜드 이름) — 브랜드관 상품만 남김
HALL = {"a": ("15815", ["KAPKA", "캅카"]), "b": ("13663", ["TROENTORP", "트렌토프", "TROENTORP CLOG"]), "c": ("11550", ["EMU", "EMU AUSTRALIA", "에뮤"])}
EXTRA = ["가방", "니트", "셔츠", "자켓", "코트", "팬츠", "스커트", "원피스", "티셔츠", "모자", "슈즈", "부츠", "샌들", "클로그", "슬리퍼", "양말"]

def left():
    return BUDGET - (time.time() - T0)

def search(kw):
    d = pf._json(pf.get(pf.R29_SEARCH.format(urllib.parse.quote(kw))))
    return d.get("data") or [], d.get("result")

def page(no):
    h = kget(f"{pf.R29_WWW}/products/{no}").text
    nodes = [n for n in pf._ld_nodes(h) if pf._types(n) & {"product", "productgroup"}]
    offers, lists = set(), set()
    for n in nodes:
        st = [n.get("offers")]
        while st:
            x = st.pop()
            if isinstance(x, list): st.extend(x); continue
            if not isinstance(x, dict): continue
            if pf.num(x.get("price")): offers.add(pf.num(x.get("price")))
            for ps in (x.get("priceSpecification") if isinstance(x.get("priceSpecification"), list) else [x.get("priceSpecification")]):
                if isinstance(ps, dict) and re.search(r"ListPrice|StrikethroughPrice", str(ps.get("priceType", ""))) and pf.num(ps.get("price")):
                    lists.add(pf.num(ps.get("price")))
            if x.get("offers"): st.append(x.get("offers"))
    sm = re.search(r'<td[^>]*data-stn-id="[^"]*_상호명"[^>]*>\s*([^<]{1,60}?)\s*<', h)
    notice = []
    for m in re.finditer(r'data-stn-id="[^"]*_([^"_]{1,30})"[^>]*>\s*([^<]{1,160}?)\s*<', h):
        if len(notice) < 24: notice.append([unescape(m.group(1)), unescape(m.group(2))])
    return {"no": no, "name": unescape(str(nodes[0].get("name") or "")) if nodes else None, "offers": sorted(offers), "lists": sorted(lists),
            "seller": sm.group(1) if sm else None, "notice": notice, "sku": [str(n.get("sku") or n.get("mpn") or "") for n in nodes][:3]}

def kws_from(rows, eng):
    out = []
    for r in rows:
        t = re.split(r"[\s/_,()\[\]-]+", str(r.get("name") or "").strip())
        t = [x for x in t if x]
        if not t: continue
        for kw in (" ".join(t[:2]), eng + " " + t[0], t[0]):
            if len(kw) >= 2 and kw not in out: out.append(kw)
    return out[:40]

def main():
    o = {"task": TASK}
    raw = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    g = collections.defaultdict(list)
    for it in raw:
        if isinstance(it, dict) and bkey(it.get("brand")):
            g[bkey(it.get("brand"))].append(it)
    for bk in ("b", "c", "a"):
        bno, kws0 = HALL[bk]
        items, qlog = {}, []
        for kw in kws_from(g.get(bk, []), kws0[0]):
            if left() < 200: break
            try:
                its, res = search(kw)
            except Exception as e:
                qlog.append([kw, "ERR " + type(e).__name__]); continue
            n_h = 0
            for it in its:
                if isinstance(it, dict) and str(it.get("frontBrandNo")) == bno and re.fullmatch(r"\d{1,12}", str(it.get("itemNo") or "")):
                    n_h += 1
                    items.setdefault(str(it["itemNo"]), {k: v for k, v in it.items() if isinstance(v, (str, int, float, bool)) or v is None})
            qlog.append([kw, res, len(its), n_h])
            time.sleep(1.5)
        o[bk] = {"qlog": qlog, "items": items}
        pages, perr = [], {}
        for no in list(items)[:120]:
            if left() < 90: o[bk]["cut"] = True; break
            try:
                pages.append(page(no))
            except Exception as e:
                perr[no] = type(e).__name__ + ": " + str(e)[:100]
                if "www.29cm.co.kr" in pf._BLOCKED: o[bk]["blocked"] = True; break
        o[bk]["pages"] = pages; o[bk]["perr"] = perr
    o["secs"] = int(time.time() - T0)
    enc_out(o)

if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
