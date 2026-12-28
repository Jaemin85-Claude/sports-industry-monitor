# 임시 시험(병합 안 함 · PR 전에 지움): 145차 — 국내 공식 판매처 중 우리 봇이 못 읽던 곳 다시 확인(robots.txt · 첫 화면 — 지금 이름·11-23 전 이름 · 우회 없음 · 결과는 암호화)
import base64, json, os, re, subprocess, tempfile, time, urllib.parse, zlib
import requests
import price_fetch as pf

PUB = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe_kr13.pub")).read()
T = os.environ.get("PROBE_TASK", "a")
SITES = ["https://humanmade.jp/", "https://www.thehandsome.com/", "https://www.apc-korea.com/", "https://kr.ecco.com/", "https://www.ssfshop.com/",
         "https://www.musinsa.com/", "https://m.shinsegaev.com/", "https://www.neweracapkorea.com/", "https://rab.equipment/kr", "https://eastpak.co.kr/",
         "https://kr.maxmara.com/", "https://www.ralphlauren.co.kr/", "https://romand.co.kr/", "https://www.sivillage.com/", "https://www.skechers.co.kr/",
         "https://www.ssg.com/", "https://www.oakley.com/ko-kr", "https://www.colehaan.co.kr/", "https://kangolkorea.com/", "https://www.birkenstock.com/kr/",
         "https://www.bottegaveneta.com/ko-kr", "https://www.kurly.com/", "https://www.parajumpers.it/kr/ko/", "https://www.fjallraven.co.kr/", "https://www.ferragamo.com/ko-kr/",
         "https://www.dior.com/ko_kr", "https://kr.diesel.com/", "https://www.gucci.com/kr/ko/", "https://www.stoneisland.com/", "https://kr.toteme.com/",
         "https://www.barbour.kr/", "https://www.lfmall.co.kr/", "https://www.wconcept.co.kr/", "https://www.lotteon.com/", "https://www.hmall.com/",
         "https://www.thehyundai.com/", "https://www.galleria.co.kr/", "https://www.elandmall.co.kr/", "https://www.lotteimall.com/", "https://www.idlook.co.kr/",
         "https://www.29cm.co.kr/", "https://www.skechers.co.kr/", "https://kream.co.kr/"]
SITES = list(dict.fromkeys(SITES))
PL = re.compile(r'href="[^"]*(?:/product/|/goods/|/products/|/p/|detail\.html\?product_no=|goodsNo=|/item/|itemView)[^"]*"')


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


def main():
    half = len(SITES) // 2
    mine = SITES[:half] if T == "a" else SITES[half:]
    out = []
    for u in mine:
        r = {"u": u}
        try:
            ok, why = pf.robots_ok(u)
            r["robots"] = "ok" if ok else str(why)[:80]
        except Exception as e:
            r["robots"] = f"ERR {type(e).__name__}: {str(e)[:60]}"
        if r["robots"] != "ok":
            out.append(r); continue   # robots.txt가 막거나 못 받으면 요청 안 함
        for lab, ua in (("now", pf.UA), ("old", pf.OLD_UA)):
            try:
                x = requests.get(u, headers={"User-Agent": ua, "Accept-Language": "ko,en;q=0.8"}, timeout=25, allow_redirects=True)
                t = x.text or ""
                ttl = (re.search(r"(?is)<title[^>]*>(.*?)</title>", t) or [None, ""])[1].strip()[:60]
                r[lab] = {"st": x.status_code, "kb": len(t) // 1000, "to": urllib.parse.urlsplit(x.url).netloc + urllib.parse.urlsplit(x.url).path[:40],
                          "chal": bool(pf.CHALLENGE.search(t)), "title": ttl, "ld": "application/ld+json" in t, "krw": ("KRW" in t) or ("원" in t),
                          "plinks": len(set(PL.findall(t))), "next": "__NEXT_DATA__" in t, "nd_kb": len((re.search(r'(?s)<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t) or [None, ""])[1]) // 1000}
            except Exception as e:
                r[lab] = {"err": f"{type(e).__name__}: {str(e)[:80]}"}
            time.sleep(3)
        out.append(r)
    enc_out({"task": T, "rows": out})


if __name__ == "__main__":
    main()
