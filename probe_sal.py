# -*- coding: utf-8 -*-
# 임시 시험 2차 — 살로몬 한국 공식몰 새 쇼핑몰(상품 페이지 구조) 진단 · 브랜치 전용 · PR 전에 지움
import json, re, sys, time, urllib.robotparser
from html import unescape
import requests
sys.path.insert(0, ".")
import price_fetch as pf

B = "https://salomon.co.kr"
s = requests.Session()
HD = dict(pf.HDR)
rt = s.get(B + "/robots.txt", headers=HD, timeout=25).text
print("robots.txt 전체:\n" + rt)
rp = urllib.robotparser.RobotFileParser(); rp.parse(rt.splitlines())


def fetch(url, follow=False):
    if not (rp.can_fetch(pf.BOT, url) and rp.can_fetch("*", url)):
        print(f"  robots.txt가 막음: {url}"); return None
    time.sleep(3)
    r = s.get(url, headers=HD, timeout=25, allow_redirects=follow)
    return r


def ctx(t, pat, n=4, w=180):
    out = []
    for m in re.finditer(pat, t, re.I):
        a, b = max(0, m.start() - w), min(len(t), m.end() + w)
        out.append(re.sub(r"\s+", " ", t[a:b]))
        if len(out) >= n: break
    return out


def dump(lbl, t):
    tm = re.search(r'<title[^>]*>(.*?)</title>', t, re.S)
    print(f"  [{lbl}] {len(t)}자 · 제목 {tm.group(1).strip()[:100] if tm else '-'}")
    for i, j in enumerate(re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', t, re.S)):
        print(f"    JSON-LD {i}: {re.sub(chr(10), ' ', j.strip())[:1500]}")
    for m in re.findall(r'<meta[^>]+(?:property|name)=["\'](?:og:[^"\']*|product:[^"\']*|twitter:data[^"\']*)["\'][^>]*>', t)[:20]:
        print(f"    meta: {m[:220]}")
    for k in ["소비자가", "정상가", "판매가", "할인", "sell_prc", "normal_prc", "consumer", "org_price", "o_price", "price", "품번", "모델", "상품코드", "스타일", "style", "code"]:
        for c in ctx(t, re.escape(k), n=2, w=160):
            print(f"    '{k}' 곁: {c[:360]}")
    hid = re.findall(r'<input[^>]+type=["\']hidden["\'][^>]*>', t)
    print(f"    hidden input {len(hid)}개:")
    for h in hid[:45]:
        nm = re.search(r'name=["\']([^"\']+)', h); vl = re.search(r'value=["\']([^"\']*)', h)
        print(f"      {nm.group(1) if nm else '?'} = {(vl.group(1) if vl else '')[:80]}")
    for v in re.findall(r'(?:var|let|const)\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([^;\n]{1,160})', t)[:40]:
        if re.search(r'pr[ic]|prc|sell|normal|consumer|sale|code|pno|stock|opt', v[0], re.I):
            print(f"    변수 {v[0]} = {v[1][:160]}")


HANDLES = {"l47450600": ("L47450600", "LG9333"), "l41086600": ("L41086600", "LG4239"), "l47132900": ("L47132900", "LI3335"),
           "l41741300": ("L41741300", "LG9334"), "l49210800": ("L49210800", "LI8806")}
for h, (code, alt) in HANDLES.items():
    print(f"\n=== {h} ===")
    r = fetch(f"{B}/products/{h}")
    if r is None: continue
    loc = r.headers.get("Location")
    print(f"  /products/{h} → HTTP {r.status_code} · {loc}")
    if not loc or "detail.php" not in loc: continue
    r2 = fetch(B + loc if loc.startswith("/") else loc)
    if r2 is None: continue
    t = r2.text
    print(f"  상품 페이지 HTTP {r2.status_code} · {len(r2.content)}바이트 · 넘김 {r2.headers.get('Location')}")
    print(f"  품번 {code} 나옴 {t.count(code)}번 · 소문자 {t.lower().count(code.lower())} · 글로벌 {alt} {t.count(alt)}번")
    for c in ctx(t, code, n=4):
        print(f"    품번 곁: {c[:360]}")
    if h == "l47450600":
        dump("상품 페이지", t)
    else:
        for k in ["소비자가", "정상가", "판매가"]:
            for c in ctx(t, k, n=1, w=140):
                print(f"    '{k}' 곁: {c[:300]}")
        for i, j in enumerate(re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', t, re.S)):
            print(f"    JSON-LD {i}: {re.sub(chr(10), ' ', j.strip())[:700]}")

print("\n=== 검색 ===")
for q in ["L47450600", "L4745060", "LG9333"]:
    r = fetch(f"{B}/shop/search_result.php?search_str={q}")
    if r is None: continue
    t = r.text
    pn = sorted(set(re.findall(r'detail\.php\?pno=([0-9A-F]{32})', t)))
    RX = r'검색결과|결과가 없|총\s*[0-9]+'
    rg = ctx(t, RX, n=3, w=60)
    print(f"  {q}: HTTP {r.status_code} · {len(t)}자 · 상품 {len(pn)}개 · 품번 나옴 {t.count(q)}번 · 결과 글: {rg}")
    for c in ctx(t, q, n=3, w=220):
        print(f"    곁: {c[:440]}")

print("\n=== 분류 목록(남성 ALL) ===")
r = fetch(f"{B}/shop/big_section.php?cno1=1771")
if r is not None:
    t = r.text
    pn = re.findall(r'detail\.php\?pno=([0-9A-F]{32})', t)
    print(f"  HTTP {r.status_code} · {len(t)}자 · 상품 링크 {len(pn)}개(서로 다른 {len(set(pn))}) · 쪽 단서 {ctx(t, 'page=|paging|pageRes|더보기', n=3, w=80)}")
    i = t.find("detail.php?pno=")
    if i > 0:
        print(f"    첫 상품 카드: {re.sub(chr(10), ' ', t[max(0, i-700):i+1300])[:2000]}")
print("\n=== 사이트맵 상품 주소 ===")
r = fetch(f"{B}/sitemap.xml")
if r is not None:
    locs = re.findall(r'<loc>([^<]+)</loc>', r.text)
    print(f"  loc {len(locs)}개 · detail {sum('detail.php' in l for l in locs)}개 · 예: {locs[:3]} … {locs[-3:]}")
