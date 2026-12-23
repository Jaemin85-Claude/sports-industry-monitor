# 임시 시험(병합 안 함 · PR 전에 지움): 118차 — 해외 정가 새 브랜드 후보(캠퍼·스투시·아미·클락스) 나라별 공식몰 상품 목록 대조
# 우리 봇 이름(price_fetch get) · robots.txt 준수 · 봇 확인 화면이면 멈춤(우회 없음) · 공개 상품 자료만(ERP 목록 안 씀)
import collections, json, os, re, sys, time, traceback, urllib.parse
from html import unescape
import price_fetch as pf

TASK = os.environ.get("PROBE_TASK", "camper")
T0 = time.time()
CCS = ("KR", "US", "GB", "DE", "JP")


def P(*a):
    print(*a, flush=True)


def locs(txt):
    return [unescape(x) for x in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", txt)]


def camper():
    try:
        P("robots sitemaps:", pf._robots_maps("www.camper.com")[:12])
    except Exception as e:
        P("robots maps err", type(e).__name__, str(e)[:200])
    L = {"KR": "ko_KR", "US": "en_US", "GB": "en_GB", "DE": "de_DE", "JP": "ja_JP"}
    idx = {}
    for cc, loc in L.items():
        try:
            r = pf.get(f"https://www.camper.com/{loc}/products.xml")
            us = [u for u in locs(r.text) if f"/{loc}/" in u]
            d = {}
            for u in us:
                m = pf.CAMPER_CODE.search(urllib.parse.urlsplit(u).path)
                if m:
                    d.setdefault(m.group(1), u)
            idx[cc] = d
            P(f"{cc}: urls {len(us)} codes {len(d)} end={'</urlset>' in r.text[-2000:]} sample={us[:2]}")
        except Exception as e:
            P(cc, "ERR", type(e).__name__, str(e)[:200]); idx[cc] = {}
    kr = idx.get("KR") or {}
    by = collections.defaultdict(list)
    for c, u in kr.items():
        n = sum(1 for cc in CCS[1:] if c in idx.get(cc, {}))
        if n >= 2:
            seg = urllib.parse.urlsplit(u).path.split("/")
            by["/".join(seg[2:-1])].append((c, n, "".join(cc[0] for cc in CCS[1:] if c in idx.get(cc, {}))))
    P(f"KR codes in >=2 others: {sum(len(v) for v in by.values())} · models {len(by)}")
    for k in sorted(by, key=lambda k: -len(by[k])):
        v = by[k]
        P(f"  M {k} | {len(v)} | " + " ".join(f"{c}:{s}" for c, n, s in v[:8]))
    # 정가 읽기 시험 — 4개 나라 모두에 있는 품번 3개, 나라마다 productSheet 사이즈 값
    allc = [c for c in kr if all(c in idx.get(cc, {}) for cc in CCS[1:])][:3]
    for c in allc:
        for cc in CCS:
            u = idx[cc][c]
            try:
                r = pf.get(u)
                dec = json.JSONDecoder(); sheet = None
                for m in re.finditer(r'"productSheet"\s*:\s*', r.text):
                    try:
                        d, _ = dec.raw_decode(r.text, m.end())
                    except ValueError:
                        continue
                    if isinstance(d, dict) and str(d.get("code") or "").upper() == c.upper():
                        sheet = d; break
                if not sheet:
                    P(f"  PS {c} {cc} no sheet · final {r.url} · {r.status_code} · len {len(r.text)}"); continue
                ps = collections.Counter()
                for sz in sheet.get("sizes") or []:
                    pr = (sz or {}).get("price") if isinstance(sz, dict) else None
                    if isinstance(pr, dict):
                        ps[(pr.get("currency"), pr.get("current"), pr.get("previous"))] += 1
                ld = [n for n in pf._ld_nodes(r.text) if "product" in pf._types(n)]
                lo = [(o.get("priceCurrency"), o.get("price")) for n in ld for o in (n.get("offers") if isinstance(n.get("offers"), list) else [n.get("offers")]) if isinstance(o, dict)][:3]
                P(f"  PS {c} {cc} name={sheet.get('nameBase') or sheet.get('name')} sizes={dict(ps)} ld={lo}")
            except Exception as e:
                P(f"  PS {c} {cc} ERR {type(e).__name__} {str(e)[:160]}")


def shop_rows(base, lim, secs):
    lst = pf._shop_all(base, pages=90, lim=lim, stop=time.time() + secs)
    return lst, getattr(lst, "partial", False)


def vsum(p):
    vs = [v for v in p.get("variants") or [] if isinstance(v, dict)]
    pr = max([pf.num(v.get("price")) or 0 for v in vs] or [0])
    ca = max([pf.num(v.get("compare_at_price")) or 0 for v in vs] or [0])
    return vs, pr, ca


def stussy():
    S = {"KR": "https://kr.stussy.com", "US": "https://www.stussy.com", "GB": "https://uk.stussy.com", "DE": "https://eu.stussy.com", "JP": "https://jp.stussy.com"}
    data = {}
    for cc, b in S.items():
        try:
            lst, part = shop_rows(b, None, 280)
            data[cc] = lst
            smp = [(p.get("handle"), [v.get("sku") for v in (p.get("variants") or [])[:2]]) for p in lst[:3]]
            P(f"{cc}: products {len(lst)} partial={part} sample={smp}")
        except Exception as e:
            P(cc, "ERR", type(e).__name__, str(e)[:200]); data[cc] = []
    def key(p):
        ks = set()
        for v in p.get("variants") or []:
            s = str((v or {}).get("sku") or "").strip().upper()
            if s:
                ks.add(re.split(r"[-_. ]", s)[0])
        return ks
    ix = {cc: {} for cc in CCS}
    for cc in CCS:
        for p in data.get(cc, []):
            for k in key(p):
                ix[cc].setdefault(k, p)
    rows = []
    for k, p in ix["KR"].items():
        oth = [cc for cc in CCS[1:] if k in ix[cc]]
        if len(oth) >= 2:
            rows.append((k, p, oth))
    P(f"KR styles {len(ix['KR'])} · in >=2 others {len(rows)}")
    for k, p, oth in rows[:260]:
        vs, pr, ca = vsum(p)
        o = " ".join(f"{cc}={vsum(ix[cc][k])[1]:g}/{vsum(ix[cc][k])[2]:g}" for cc in oth)
        P(f"  S {k} | {p.get('product_type')} | {p.get('title')} | {p.get('handle')} | KR={pr:g}/{ca:g} | {o}")
    for k, p, oth in rows[:1]:
        for cc in ("KR",) + tuple(oth):
            h = ix[cc][k].get("handle")
            try:
                j = pf._json(pf.get(f"{S[cc]}/products/{h}.json")).get("product") or {}
                v = (j.get("variants") or [{}])[0]
                P(f"  CUR {cc} {h} price={v.get('price')} cur={v.get('price_currency')} cmp={v.get('compare_at_price')} sku={v.get('sku')}")
            except Exception as e:
                P(f"  CUR {cc} ERR {type(e).__name__} {str(e)[:160]}")


def ami():
    base = "https://www.amiparis.com"
    M = {"KR": "/ko-kr", "US": "/en-us", "GB": "/en-gb", "DE": "/de-de", "JP": "/ja-jp"}
    data = {}
    for cc, pre in M.items():
        try:
            lst, part = shop_rows(base + pre, 250, 240)
            data[cc] = {p.get("handle"): p for p in lst}
            smp = [(p.get("handle"), [v.get("sku") for v in (p.get("variants") or [])[:2]], vsum(p)[1]) for p in lst[:3]]
            P(f"{cc}: products {len(lst)} partial={part} sample={smp}")
        except Exception as e:
            P(cc, "ERR", type(e).__name__, str(e)[:200]); data[cc] = {}
    kr = data.get("KR") or {}
    both = [h for h in kr if sum(1 for cc in CCS[1:] if h in data.get(cc, {})) >= 2]
    P(f"KR handles {len(kr)} · in >=2 others {len(both)}")
    pick = [h for h in both if "coeur" in str(kr[h].get("title", "")).lower() or "coeur" in h] + [h for h in both if "coeur" not in h][:120]
    for h in pick[:220]:
        p = kr[h]; vs, pr, ca = vsum(p)
        sk = sorted({re.sub(r"[.\-_][^.\-_]*$", "", str(v.get("sku") or "")) for v in vs})[:2]
        o = " ".join(f"{cc}={vsum(data[cc][h])[1]:g}/{vsum(data[cc][h])[2]:g}" for cc in CCS[1:] if h in data.get(cc, {}))
        P(f"  A {h} | {p.get('product_type')} | {p.get('title')} | sku={sk} | KR={pr:g}/{ca:g} | {o}")
    for h in pick[:2]:
        for cc, pre in M.items():
            if h not in data.get(cc, {}):
                continue
            try:
                j = pf._json(pf.get(f"{base}{pre}/products/{h}.json")).get("product") or {}
                v = (j.get("variants") or [{}])[0]
                P(f"  CUR {cc} {h} price={v.get('price')} cur={v.get('price_currency')} cmp={v.get('compare_at_price')} sku={v.get('sku')}")
            except Exception as e:
                P(f"  CUR {cc} ERR {type(e).__name__} {str(e)[:160]}")


def clarks():
    codes = {}
    try:
        maps = pf._robots_maps("www.clarks.com")
        P("robots sitemaps:", maps[:15])
    except Exception as e:
        maps = []; P("robots maps err", type(e).__name__, str(e)[:200])
    for cc, pre in (("US", "/en-us/"), ("GB", "/en-gb/"), ("DE", "/de-de/")):
        try:
            st = [m for m in maps if pre.strip("/") in m] or maps
            out = pf._sm_walk(st, "www.clarks.com", pre, max_maps=25, budget=200)
            d = {}
            for u in out:
                m = re.search(r"(?<!\d)(\d{8})(?!\d)", urllib.parse.urlsplit(u).path)
                if m:
                    d.setdefault(m.group(1), u)
            codes[cc] = d
            P(f"{cc}: urls {len(out)} partial={out.partial} codes {len(d)} sample={list(out)[:3]}")
        except Exception as e:
            P(cc, "ERR", type(e).__name__, str(e)[:200]); codes[cc] = {}
    try:
        lst, part = shop_rows("https://clarks.co.jp", 250, 200)
        d = {}
        for p in lst:
            for v in p.get("variants") or []:
                m = re.search(r"(?<!\d)(\d{8})(?!\d)", str((v or {}).get("sku") or "") + " " + str(p.get("handle")))
                if m:
                    d.setdefault(m.group(1), p)
        codes["JP"] = d
        P(f"JP: products {len(lst)} partial={part} codes {len(d)} sample={[(p.get('handle'), [v.get('sku') for v in (p.get('variants') or [])[:2]]) for p in lst[:3]]}")
    except Exception as e:
        P("JP ERR", type(e).__name__, str(e)[:200]); codes["JP"] = {}
    art = {}
    for q in ("clarks", "클락스", "왈라비", "데저트 부츠", "데저트 트렉", "데저트"):
        for ch, host, shop in pf.ART_CH:
            for pg in (1, 2, 3):
                u = pf.ART_SEARCH.format(h=host, q=urllib.parse.quote(q), ch=ch).replace("page=1&", f"page={pg}&")
                try:
                    d = pf._json(pf._art_get(u))
                except Exception as e:
                    P(f"art {shop} {q} p{pg} ERR {type(e).__name__} {str(e)[:120]}"); break
                rows = d.get("SEARCH") if isinstance(d.get("SEARCH"), list) else []
                if pg == 1:
                    P(f"art {shop} {q}: count {d.get('SEARCH_COUNT')} rows {len(rows)}")
                for x in rows:
                    if str(x.get("BRAND_EN_NAME") or "").strip().upper() == "CLARKS":
                        art.setdefault(pf._sku_norm(x.get("STYLE_INFO")), []).append((shop, x.get("PRDT_NO"), x.get("PRDT_NAME"), x.get("NRMAL_AMT"), x.get("PRDT_DC_PRICE")))
                if len(rows) < 30:
                    break
    P(f"a-rt CLARKS styles {len(art)}")
    for k, v in art.items():
        oth = "".join(cc[0] for cc in ("US", "GB", "DE", "JP") if k in codes.get(cc, {}))
        P(f"  C {k} | {oth or '-'} | {v[0][2]} | 정상가 {v[0][3]} | 판매가 {v[0][4]} | {[(s, n) for s, n, *_ in v][:3]}")


try:
    {"camper": camper, "stussy": stussy, "ami": ami, "clarks": clarks}[TASK]()
except Exception:
    traceback.print_exc()
P(f"done {TASK} {time.time() - T0:.0f}s blocked={sorted(pf._BLOCKED) if hasattr(pf, '_BLOCKED') else '-'}")
