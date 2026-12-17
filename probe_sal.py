# -*- coding: utf-8 -*-
# 임시 시험 3차 — 살로몬 한국 새 쇼핑몰: 할인 상품 정가 표시·옛 주소 넘김·검색·상품 가격 칸 · 브랜치 전용 · PR 전에 지움
import json, re, sys, time, urllib.robotparser
import requests
sys.path.insert(0, ".")
import price_fetch as pf

B = "https://salomon.co.kr"
s = requests.Session()
HD = dict(pf.HDR)
rp = urllib.robotparser.RobotFileParser(); rp.parse(s.get(B + "/robots.txt", headers=HD, timeout=25).text.splitlines())
N = [0]


def fetch(url, follow=False):
    if not (rp.can_fetch(pf.BOT, url) and rp.can_fetch("*", url)):
        print(f"  robots.txt가 막음: {url}"); return None
    time.sleep(3); N[0] += 1
    return s.get(url, headers=HD, timeout=25, allow_redirects=follow)


def sq(x, n):
    return re.sub(r"\s+", " ", x)[:n]


def price_area(t, lbl):
    """상품 이름(h2·h3·prd_name) 곁 가격 칸 — 클래스 이름에 price·prc·consumer·sale·discount·dc 가 든 요소"""
    print(f"  [{lbl}] 가격 칸 후보:")
    seen = set()
    for m in re.finditer(r'<(?:div|span|p|strong|del|em|dd|dt|li|s|strike)[^>]*class="([^"]*(?:pri|prc|consumer|sale|discount|dc|percent|origin|normal|sell)[^"]*)"[^>]*>(.{0,260})', t, re.I | re.S):
        k = (m.group(1), sq(m.group(2), 120))
        if k in seen: continue
        seen.add(k)
        print(f"    .{m.group(1)} → {sq(m.group(2), 220)}")
        if len(seen) >= 30: break
    for m in re.finditer(r'<del[^>]*>(.{0,120})', t, re.S):
        print(f"    <del> {sq(m.group(1), 120)}")
    for v in ("normal_prc", "consumer_prc", "sell_prc", "m_sell_prc", "org_prc", "prd_prc", "milage", "dc_rate", "sale_rate", "event_prc", "timesale"):
        for m in list(re.finditer(re.escape(v), t))[:2]:
            print(f"    '{v}' 곁: {sq(t[max(0, m.start()-120):m.end()+160], 300)}")
    dl = re.search(r"dataLayer\.push\(\{\s*event:\s*'view_item'.{0,900}", t, re.S)
    if dl: print(f"    dataLayer: {sq(dl.group(0), 900)}")
    for i, j in enumerate(re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', t, re.S)):
        if '"Product"' in j: print(f"    JSON-LD Product: {sq(j, 600)}")


print("=== 사이트맵 분류(주석 포함) ===")
r = fetch(B + "/sitemap.xml")
cats = []
for cm, loc in re.findall(r'<!--\s*([^>]*?)\s*-->\s*<url><loc>([^<]+)</loc>', r.text):
    print(f"  {cm} → {loc}")
    cats.append((cm, loc))

print("\n=== 옛 쇼피파이 주소 넘김(SKU·없는 주소) ===")
for h in ["l41252900", "l47762000", "lc2182600", "lc2182900", "lc2183200", "l99999900", "l4745060", "L47450600"]:
    r = fetch(f"{B}/products/{h}")
    print(f"  /products/{h} → HTTP {r.status_code} · {r.headers.get('Location')}")

print("\n=== 분류 목록에서 할인 상품 찾기 ===")
disc = []
look = [loc for cm, loc in cats if re.search(r"sale|세일|outlet|아울렛|할인|best|신제품|ALL", cm, re.I)][:6]
for loc in look:
    r = fetch(loc)
    t = r.text
    cards = re.split(r'(?=<li[^>]*class="[^"]*(?:prd|item|box)[^"]*")', t)
    pn = re.findall(r'detail\.php\?pno=([0-9A-F]{32})', t)
    print(f"  {loc} · HTTP {r.status_code} · 상품 {len(set(pn))}개 · 조각 {len(cards)}")
    shown = 0
    for c in cards:
        pm = re.search(r'detail\.php\?pno=([0-9A-F]{32})', c)
        if not pm: continue
        nums = re.findall(r'([0-9]{1,3}(?:,[0-9]{3})+)\s*(?:원|<)', c)
        isd = len(set(nums)) >= 2 or re.search(r'<del|consumer|strike|%', c)
        if shown < 1 or (isd and len(disc) < 4):
            print(f"    카드({'할인?' if isd else '보통'}) {pm.group(1)}: {sq(re.sub(r'<(?:img|svg|path)[^>]*>', '', c), 1400)}")
            shown += 1
        if isd and pm.group(1) not in disc and len(disc) < 4:
            disc.append(pm.group(1))
print(f"  할인 후보 {disc}")

print("\n=== 할인 후보 상품 페이지 ===")
for p in disc[:3]:
    r = fetch(f"{B}/shop/detail.php?pno={p}")
    print(f"  pno {p} · HTTP {r.status_code} · {len(r.content)}바이트")
    price_area(r.text, p)

print("\n=== 보통 상품 페이지 가격 칸(XT-6 GTX) ===")
r = fetch(f"{B}/shop/detail.php?pno=C4F796AFBC6267501964B46427B3F6BA")
price_area(r.text, "XT-6 GTX")
i = r.text.find('class="wrap_prd"')
print(f"  wrap_prd 앞부분: {sq(re.sub(r'<(?:img|svg|path)[^>]*>', '', r.text[i:i+6000]), 3000)}")

print("\n=== 검색 결과 카드(L47450600) ===")
r = fetch(f"{B}/shop/search_result.php?search_str=L47450600")
t = r.text
for m in list(re.finditer("L47450600", t))[:9]:
    print(f"    품번 곁: {sq(t[max(0, m.start()-150):m.end()+100], 260)}")
i = t.find("detail.php?pno=", t.find("search_str=L47450600") + 2000)
print(f"  첫 카드 곁: {sq(re.sub(r'<(?:img|svg|path)[^>]*>', '', t[max(0, i-500):i+1500]), 1500)}")
print(f"\n요청 {N[0]}번")
