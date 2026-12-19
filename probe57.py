# 임시 시험(병합 안 함 · PR 전에 지움): 57차 — 막혔던 국내 공식몰 다시 확인(지금 이름·11-23 전 이름 둘 다 · robots.txt 지킴 · 우회 없음 · 결과는 암호화)
import base64, json, os, re, subprocess, tempfile, time, traceback, urllib.parse, zlib
import requests
import price_fetch as pf

PUB = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe_kr13.pub")).read()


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


SITES = ["https://www.adidas.co.kr/", "https://www.nbkorea.com/", "https://www.vans.co.kr/", "https://www.thenorthfacekorea.co.kr/",
         "https://www.underarmour.co.kr/ko-kr/", "https://www.brooksrunning.co.kr/", "https://www.skechers.co.kr/", "https://www.hoka.co.kr/",
         "https://kr.ecco.com/", "https://www.lululemon.co.kr/ko-kr/", "https://www.asics.co.kr/", "https://www.ugg.com/kr/",
         "https://www.humanmade.jp/", "https://www.marni.com/ko-kr/", "https://kr.maxmara.com/", "https://www.tods.com/kr-ko/",
         "https://www.kenzo.com/ko-kr/", "https://kr.diesel.com/", "https://www.lacoste.com/kr/", "https://www.ralphlauren.co.kr/",
         "https://www.oakley.com/ko-kr", "https://www.jacquemus.com/ko/", "https://www.colehaan.co.kr/", "https://www.sivillage.com/",
         "https://www.wconcept.co.kr/", "https://www.lfmall.co.kr/", "https://www.ssfshop.com/", "https://www.thehandsome.com/",
         "https://jp.puma.com/jp/ja", "https://www.fila.co.kr/", "https://www.melissa.co.kr/", "https://www.patagonia.co.kr/"]


def one(u):
    host = urllib.parse.urlsplit(u).netloc
    o = {"u": u}
    try:
        ok, why = pf.robots_ok(u)
        o["robots"] = [ok, str(why)[:80]]
    except Exception as e:
        o["robots"] = [None, f"{type(e).__name__}: {str(e)[:80]}"]
    if o["robots"][0] is False:
        return o
    for nm, ua in (("now", pf.UA), ("old", pf.OLD_UA)):
        try:
            r = requests.get(u, headers={"User-Agent": ua, "Accept": "text/html"}, timeout=25, allow_redirects=True)
            t = r.text or ""
            tt = re.search(r"(?is)<title[^>]*>(.*?)</title>", t)
            o[nm] = {"st": r.status_code, "final": str(r.url)[:90], "len": len(r.content or b""), "chal": pf._challenge(r),
                     "title": re.sub(r"\s+", " ", tt.group(1))[:70] if tt else ""}
        except Exception as e:
            o[nm] = {"err": f"{type(e).__name__}: {str(e)[:80]}"}
        time.sleep(3)
    return o


def main():
    res = []
    for u in SITES:
        try:
            res.append(one(u))
        except Exception:
            res.append({"u": u, "err": traceback.format_exc()[-300:]})
    enc_out({"sites": res})


if __name__ == "__main__":
    main()
