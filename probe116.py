# 임시 시험(병합 안 함 · PR 전에 지움): 116차 — 국내 정가를 읽는 브랜드의 해외 공식몰(미국·영국·독일·일본) 첫 화면 접속(우리 봇 · robots.txt 준수 · 우회 없음) — 공개 주소만
import os, time, json, re, urllib.parse
import requests
import price_fetch as pf
T = os.environ.get("PROBE_TASK", "a")
S = {
 "뉴발란스": ["https://www.newbalance.com/", "https://www.newbalance.co.uk/", "https://www.newbalance.de/", "https://shop.newbalance.jp/"],
 "아디다스": ["https://www.adidas.com/us", "https://www.adidas.co.uk/", "https://www.adidas.de/", "https://www.adidas.jp/"],
 "반스": ["https://www.vans.com/", "https://www.vans.co.uk/", "https://www.vans.de/", "https://www.vans.co.jp/"],
 "노스페이스": ["https://www.thenorthface.com/", "https://www.thenorthface.co.uk/", "https://www.thenorthface.de/", "https://www.goldwin.co.jp/tnf/"],
 "어그": ["https://www.ugg.com/", "https://www.ugg.com/uk/", "https://www.ugg.com/de/", "https://www.ugg.com/jp/"],
 "호카": ["https://www.hoka.com/en/us/", "https://www.hoka.com/en/gb/", "https://www.hoka.com/de/de/", "https://www.hoka.com/jp/"],
 "아식스": ["https://www.asics.com/us/en-us/", "https://www.asics.com/gb/en-gb/", "https://www.asics.com/de/de-de/", "https://www.asics.com/jp/ja-jp/"],
 "컨버스": ["https://www.converse.com/", "https://www.converse.com/uk/", "https://www.converse.com/de/", "https://converse.co.jp/"],
 "락포트": ["https://www.rockport.com/", "https://www.rockport.co.uk/", "https://www.rockport.de/", "https://www.rockport.jp/"],
 "리바이스": ["https://www.levi.com/US/en_US/", "https://www.levi.com/GB/en_GB/", "https://www.levi.com/DE/de_DE/", "https://levi.jp/"],
 "젠틀몬스터": ["https://www.gentlemonster.com/us/en", "https://www.gentlemonster.com/gb/en", "https://www.gentlemonster.com/de/en", "https://www.gentlemonster.com/jp/ja"],
 "스투시": ["https://www.stussy.com/", "https://uk.stussy.com/", "https://eu.stussy.com/", "https://jp.stussy.com/"],
 "아미": ["https://www.amiparis.com/en-us", "https://www.amiparis.com/en-gb", "https://www.amiparis.com/de-de", "https://www.amiparis.com/ja-jp"],
 "가니": ["https://www.ganni.com/en-us/", "https://www.ganni.com/en-gb/", "https://www.ganni.com/de-de/", "https://www.ganni.com/ja-jp/"],
 "메종키츠네": ["https://maisonkitsune.com/us/", "https://maisonkitsune.com/uk/", "https://maisonkitsune.com/de/", "https://maisonkitsune.com/jp/"],
 "캠퍼": ["https://www.camper.com/en_US", "https://www.camper.com/en_GB", "https://www.camper.com/de_DE", "https://www.camper.com/ja_JP"],
 "팀버랜드": ["https://www.timberland.com/", "https://www.timberland.co.uk/", "https://www.timberland.de/", "https://www.timberland.co.jp/"],
 "클락스": ["https://www.clarks.com/en-us", "https://www.clarks.com/en-gb", "https://www.clarks.com/de-de", "https://www.clarks.co.jp/"],
 "알레시": ["https://alessi.com/en-us/", "https://alessi.com/en-gb/", "https://alessi.com/de-de/", "https://alessi.jp/"],
 "이자벨마랑": ["https://www.isabelmarant.com/us/", "https://www.isabelmarant.com/gb/", "https://www.isabelmarant.com/de/", "https://www.isabelmarant.com/jp/"],
 "파타고니아": ["https://www.patagonia.com/home/", "https://eu.patagonia.com/gb/en/home/", "https://eu.patagonia.com/de/de/home/", "https://www.patagonia.jp/"],
 "라코스테": ["https://www.lacoste.com/us/", "https://www.lacoste.com/gb/", "https://www.lacoste.com/de/", "https://www.lacoste.jp/"],
 "도이터": ["https://www.deuter.com/us-en/", "https://www.deuter.com/gb-en/", "https://www.deuter.com/de-de/", "https://www.deuter.jp/"],
 "멜리사": ["https://www.melissa.com.br/", "https://www.melissashoes.com/", "https://www.melissa.co.uk/", "https://www.melissa.de/"],
 "수부": ["https://subu.jp/", "https://subu-shop.com/"],
 "팔로마울": ["https://palomawool.com/"],
}
names = sorted(S)
half = len(names) // 2
mine = names[:half] if T == "a" else names[half:]
out = {}
for b in mine:
    rows = []
    for u in S[b]:
        r = {"u": u}
        try:
            ok, why = pf.robots_ok(u)
            r["robots"] = "ok" if ok else why[:60]
        except Exception as e:
            r["robots"] = f"ERR {type(e).__name__}"
        if r.get("robots") != "ok":
            rows.append(r); continue   # robots.txt가 막거나 못 받으면 요청 안 함
        for lab, ua in (("now", pf.UA), ("old", pf.OLD_UA)):
            try:
                x = requests.get(u, headers={"User-Agent": ua, "Accept-Language": "en,ko;q=0.8"}, timeout=20, allow_redirects=True)
                t = x.text or ""
                ttl = (re.search(r"(?is)<title[^>]*>(.*?)</title>", t) or [None, ""])[1].strip()[:50]
                r[lab] = [x.status_code, len(t) // 1000, urllib.parse.urlsplit(x.url).netloc + urllib.parse.urlsplit(x.url).path[:30], bool(pf.CHALLENGE.search(t)), ttl,
                          ("json-ld" if "application/ld+json" in t else ""), ("KRW" if "KRW" in t else "")]
            except Exception as e:
                r[lab] = [type(e).__name__, str(e)[:60]]
            time.sleep(3)
        rows.append(r)
    out[b] = rows
for b, rows in out.items():
    for r in rows:
        print("RES", b, json.dumps(r, ensure_ascii=False))
