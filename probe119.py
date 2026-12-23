# 임시 시험(병합 안 함 · PR 전에 지움): 119차 — 해외 정가 새 브랜드 후보 상품 정가 읽기(캠퍼·스투시·아미·클락스)
# 우리 봇 이름(price_fetch get) · robots.txt 준수 · 봇 확인 화면이면 멈춤(우회 없음) · 공개 상품 자료만(ERP 목록 안 씀)
import collections, json, os, re, sys, time, traceback, urllib.parse
from html import unescape
import price_fetch as pf

TASK = os.environ.get("PROBE_TASK", "camper")
T0 = time.time()
CCS = ("KR", "US", "GB", "DE", "JP")
CUR = {"KR": "KRW", "US": "USD", "GB": "GBP", "DE": "EUR", "JP": "JPY"}
FX = {k: (v.get("rate") if isinstance(v, dict) else v) for k, v in (json.load(open("docs/data.json")).get("fx") or {}).items()}
FX["KRW"] = 1.0
SYM = {"€": "EUR", "$": "USD", "£": "GBP", "¥": "JPY", "₩": "KRW", "円": "JPY", "원": "KRW"}


def P(*a):
    print(*a, flush=True)


def locs(txt):
    return [unescape(x) for x in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", txt)]


def ratio(row):
    kr = row.get("KR")
    if not kr:
        return ""
    out = []
    for cc in CCS[1:]:
        v = row.get(cc)
        if v and FX.get(CUR[cc]):
            out.append(f"{cc} {kr / (v * FX[CUR[cc]]):.2f}")
    return " · ".join(out)


def camper_price(html, code, cur):
    dec = json.JSONDecoder(); sheet = None
    for m in re.finditer(r'"productSheet"\s*:\s*', html):
        try:
            d, _ = dec.raw_decode(html, m.end())
        except ValueError:
            continue
        if isinstance(d, dict) and str(d.get("code") or "").upper() == code.upper():
            sheet = d; break
    if sheet is None or sheet.get("exists") is False:
        raise RuntimeError("no sheet")
    lists, curs, cset = set(), set(), set()
    for sz in sheet.get("sizes") or []:
        pr = (sz or {}).get("price") if isinstance(sz, dict) else None
        if not isinstance(pr, dict):
            continue
        cset.add(SYM.get(str(pr.get("currency")), str(pr.get("currency"))))
        c_, p_ = pf.num(pr.get("current")), pf.num(pr.get("previous"))
        if not c_:
            continue
        curs.add(c_); lists.add(p_ or c_)
    if cset != {cur}:
        raise RuntimeError(f"currency {cset}")
    if len(lists) != 1 or len(curs) != 1:
        raise RuntimeError(f"sizes lists={sorted(lists)} curs={sorted(curs)}")
    full, v = lists.pop(), curs.pop()
    return full, v, sheet.get("nameBase") or sheet.get("name")


def camper():
    L = {"KR": "ko_KR", "US": "en_US", "GB": "en_GB", "DE": "de_DE", "JP": "ja_JP"}
    want = ["K100752-001", "K100961-001", "K100249-012", "K100864-007", "K100775-014", "K100872-014", "K100633-019", "18751-048",
            "K100152-021", "K100938-001", "21595-242", "K201425-018", "K201439-005", "A500002-002", "K201640-001", "K200066-008", "K200157-022",
            "K201462-007", "K100226-017", "K200514-040"]
    idx = {}
    for cc, loc in L.items():
        r = pf.get(f"https://www.camper.com/{loc}/products.xml")
        d = {}
        for u in locs(r.text):
            m = pf.CAMPER_CODE.search(urllib.parse.urlsplit(u).path)
            if m and f"/{loc}/" in u:
                d.setdefault(m.group(1), u)
        idx[cc] = d
    for c in want:
        row, note = {}, []
        for cc in CCS:
            u = idx[cc].get(c)
            if not u:
                note.append(f"{cc} -"); continue
            try:
                r = pf.get(u)
                full, v, nm = camper_price(r.text, c, CUR[cc])
                row[cc] = full
                note.append(f"{cc} {full:g}" + (f"(now {v:g})" if v < full else ""))
            except Exception as e:
                note.append(f"{cc} ERR {type(e).__name__} {str(e)[:80]}")
        P(f"CAMPER {c} | {urllib.parse.urlsplit(idx['KR'].get(c, '') or idx['US'].get(c, '')).path} | {' | '.join(note)} | ratio {ratio(row)}")
        if c in idx["KR"]:
            P(f"  URLS {c} " + json.dumps({cc: idx[cc][c] for cc in CCS if c in idx[cc]}, ensure_ascii=False))


def shop_row(url, code, cur):
    try:
        full, extra = pf.shopify_price(url, code, cur)
        return full, extra
    except Exception as e:
        return None, f"ERR {type(e).__name__} {str(e)[:90]}"


def stussy():
    S = {"KR": "https://kr.stussy.com", "US": "https://www.stussy.com", "GB": "https://uk.stussy.com", "DE": "https://eu.stussy.com", "JP": "https://jp.stussy.com"}
    styles = ["1905000", "1905001", "1995000", "1915000GD", "1311232", "1311210", "1321020", "1321263", "1321262", "1321290", "1925103", "1140356", "1924000", "1914000", "1974000"]
    data = {cc: pf._shop_all(b, pages=90, lim=None, stop=time.time() + 280) for cc, b in S.items()}
    for cc in CCS:
        P(f"{cc} products {len(data[cc])} partial={getattr(data[cc], 'partial', False)}")
    hood = [(p.get("handle"), p.get("title")) for p in data["KR"] if re.search(r"(?i)basic.*(hood|crew|sweat)|stock.*(hood|crew)", str(p.get("title")))]
    P("KR basic hood/crew:", hood[:20])
    for st in styles:
        per = {}
        for cc in CCS:
            for p in data[cc]:
                for v in p.get("variants") or []:
                    s = str((v or {}).get("sku") or "").upper()
                    if s.split("-")[0] == st.upper():
                        col = s.split("-")[1] if "-" in s else ""
                        per.setdefault(col, {})[cc] = p.get("handle")
        cols = sorted(per, key=lambda c: (-len(per[c]), c != "BLAC", c))
        if not cols:
            P(f"STUSSY {st} none"); continue
        col = cols[0]
        P(f"STUSSY {st} colors={[(c, ''.join(x[0] for x in per[c])) for c in cols[:6]]} pick={col}")
        row, note = {}, []
        for cc, h in per[col].items():
            full, extra = shop_row(f"{S[cc]}/products/{h}.json", f"{st}-{col}", CUR[cc])
            if full:
                row[cc] = full; note.append(f"{cc} {full:g}" + (f"(now {extra.get('cur_price'):g})" if extra.get("cur_price", full) < full else ""))
            else:
                note.append(f"{cc} {extra}")
        P(f"  {st}-{col} | {per[col].get('KR')} | {' | '.join(note)} | ratio {ratio(row)}")
        P(f"  HANDLES {st}-{col} " + json.dumps(per[col]))


def ami():
    base = "https://www.amiparis.com"
    M = {"KR": "/ko-kr", "US": "/en-us", "GB": "/en-gb", "DE": "/de-de", "JP": "/ja-jp"}
    kr = pf._shop_all(base + "/ko-kr", pages=12, lim=250)
    P(f"KR products {len(kr)}")
    hs = ["white-cotton-t-shirt-ami-de-coeur-patch-uts427726185", "white-wool-cardigan-with-patch-ami-de-coeur-ukc408kn0150185",
          "black-wool-beanie-with-ami-de-coeur-ubo006018012", "black-crewneck-wool-sweater-with-ami-de-coeur-uks838018012",
          "white-zipped-sweatshirt-with-ami-de-coeur-usw813je0271185", "black-wool-scarf-with-ami-de-coeur-usf705aw0047001"]
    extra_h = [p.get("handle") for p in kr if re.search(r"(?i)(sweatshirt|hoodie|t-shirt|cap|bag|sneaker|tote)", str(p.get("handle")))
               and "coeur" in str(p.get("handle")) and re.search(r"-u[a-z]{2}\d{3}", str(p.get("handle")))]
    P("KR unisex coeur extra:", len(extra_h))
    for p in kr:
        h = str(p.get("handle"))
        if h in extra_h[:60]:
            vs = p.get("variants") or []
            P(f"  X {h} | {p.get('title')} | sku={(vs[0] or {}).get('sku') if vs else ''} | KR={max([pf.num(v.get('price')) or 0 for v in vs] or [0]):g} | tags={str(p.get('tags'))[:80]}")
    for h in hs + extra_h[:14]:
        m = re.search(r"-([a-z]{3}\d{3})([a-z]{2}\d{4}|\d{3})([a-z]?\d{3,4})$", h)
        code = f"{m.group(1)}.{m.group(2)}.{m.group(3)}".upper() if m else ""
        row, note = {}, []
        for cc, pre in M.items():
            full, extra = shop_row(f"{base}{pre}/products/{h}.json", code, CUR[cc])
            if full:
                row[cc] = full; note.append(f"{cc} {full:g}" + (f"(now {extra.get('cur_price'):g})" if extra.get("cur_price", full) < full else ""))
            else:
                note.append(f"{cc} {extra}")
        P(f"AMI {code} | {h} | {' | '.join(note)} | ratio {ratio(row)}")


def clarks():
    want = ["26155515", "26155519", "26155522", "26155545", "26179251", "26179252", "26179258", "26179259"]
    maps = pf._robots_maps("www.clarks.com")
    urls = {}
    for cc, pre in (("US", "/en-us/"), ("GB", "/en-gb/"), ("DE", "/de-de/")):
        st = [m for m in maps if pre.strip("/") in m] or maps
        for u in pf._sm_walk(st, "www.clarks.com", pre, max_maps=25, budget=200):
            m = re.search(r"(?<!\d)(\d{8})(?!\d)", urllib.parse.urlsplit(u).path)
            if m and m.group(1) in want:
                urls.setdefault(m.group(1), {})[cc] = u
    jp = pf._shop_all("https://clarks.co.jp", pages=12, lim=250)
    for p in jp:
        for v in p.get("variants") or []:
            s = str((v or {}).get("sku") or "")
            if s[:8] in want:
                urls.setdefault(s[:8], {})["JP"] = f"https://clarks.co.jp/products/{p.get('handle')}.json"
    for c in want:
        P(f"CLARKS {c} urls {json.dumps(urls.get(c, {}))}")
        for cc, u in (urls.get(c) or {}).items():
            try:
                if u.endswith(".json"):
                    j = pf._json(pf.get(u)).get("product") or {}
                    vs = [v for v in j.get("variants") or [] if str(v.get("sku") or "").startswith(c)]
                    P(f"  {cc} json price={sorted({v.get('price') for v in vs})} cmp={sorted({str(v.get('compare_at_price')) for v in vs})} cur={sorted({str(v.get('price_currency')) for v in vs})}")
                    continue
                r = pf.get(u)
                ld = [n for n in pf._ld_nodes(r.text) if "product" in pf._types(n)]
                offs = []
                for n in ld:
                    for o in (n.get("offers") if isinstance(n.get("offers"), list) else [n.get("offers")]):
                        if isinstance(o, dict):
                            offs.append({k: o.get(k) for k in ("price", "priceCurrency", "priceSpecification", "highPrice", "lowPrice", "@type")})
                was = re.findall(r'(?i)"(?:listPrice|wasPrice|originalPrice|standardPrice|regularPrice|basePrice|fullPrice)"\s*:\s*\{?[^,}]{0,80}', r.text)[:6]
                P(f"  {cc} {r.status_code} ld_sku={[n.get('sku') for n in ld][:3]} offers={json.dumps(offs, ensure_ascii=False)[:400]} was={was}")
                try:
                    full, extra = pf.page_price(r.text, c, CUR[cc], [c])
                    P(f"    page_price {full} {extra}")
                except Exception as e:
                    P(f"    page_price ERR {type(e).__name__} {str(e)[:120]}")
            except Exception as e:
                P(f"  {cc} ERR {type(e).__name__} {str(e)[:150]}")
    for c in want[:3]:
        for ch, host, shop in pf.ART_CH:
            try:
                d = pf._json(pf._art_get(pf.ART_SEARCH.format(h=host, q=c, ch=ch)))
                rows = [x for x in d.get("SEARCH") or [] if pf._sku_norm(x.get("STYLE_INFO")) == c]
                P(f"  ART {c} {shop} rows {[(x.get('PRDT_NO'), x.get('NRMAL_AMT'), x.get('PRDT_DC_PRICE'), x.get('MNFTR_NAME')) for x in rows]}")
                for x in rows[:1]:
                    r = pf._art_get(pf.ART_PAGE.format(h=host, n=x.get("PRDT_NO")))
                    P(f"    page og={re.findall(r'product:price:amount[^>]*content=.([0-9.,]+)', r.text)[:2]} id={re.findall(r'retailer_item_id[^>]*content=.([0-9]+)', r.text)[:1]}")
            except Exception as e:
                P(f"  ART {c} {shop} ERR {type(e).__name__} {str(e)[:120]}")


try:
    {"camper": camper, "stussy": stussy, "ami": ami, "clarks": clarks}[TASK]()
except Exception:
    traceback.print_exc()
P(f"done {TASK} {time.time() - T0:.0f}s")
