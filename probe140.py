# 임시 시험(병합 안 함 · PR 전에 지움): 140차 — 수기 입력 후보 2차 보충: 캘빈클라인 코리아 상품 사이트맵(.html 상품 주소) 중 속옷·다운 상품 페이지(결과는 암호화 · 대표 결정 12/27)
# 우리 봇 이름(price_fetch get) · robots.txt 준수 · 봇 확인 화면이면 멈춤(우회 없음) · 결과는 암호화해서만 찍음
import os, re, time, urllib.parse
import probe139 as P

BASE = "https://www.calvinklein.co.kr"
TERMS = ("트렁크", "브리프", "드로즈", "박서", "언더웨어", "팩", "다운", "패딩", "봄버", "trunk", "brief", "boxer", "down")


def main():
    stop = P.T0 + P.BUDGET - 60
    o = {"task": "ck2"}
    urls, err = P.sitemap_urls(BASE, ["/sitemap_index.xml"], r"\.html$")
    o["sitemap_n"], o["sitemap_err"] = len(urls), err[:6]
    pick = []
    for u in urls:
        slug = urllib.parse.unquote(urllib.parse.urlsplit(u).path).lower()
        if any(t in slug for t in TERMS):
            pick.append(u)
    o["picked"] = len(pick)
    items, e2, cut = P.read_pages(pick, 450, stop)
    o.update({"items": items, "err": e2, "cut": cut, "secs": int(time.time() - P.T0)})
    P.enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        P.enc_out({"err": traceback.format_exc()[-1500:]})
