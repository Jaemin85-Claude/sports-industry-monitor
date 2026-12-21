# 임시 시험(병합 안 함 · PR 전에 지움): 87차 — 뉴에라 국내 공식몰 사이트맵 상품 페이지의 mpn(글로벌 8자리)·가격 칸에 ERP 품번이 있는지(결과는 암호화)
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



def erp_list():
    url, tok = os.environ.get(pf.SKU_ENV_URL, "").strip(), pf._sku_token()
    if not url or not tok:
        return None, None
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/json", "User-Agent": pf.UA})
    opener = urllib.request.build_opener(pf._NoRedirect)
    for w in (0, 15, 30, 60):
        time.sleep(w)
        try:
            with opener.open(req, timeout=40) as r:
                return json.loads(r.read()).get("items"), tok
        except Exception:
            pass
    return None, tok



import hashlib, urllib.request
from html import unescape
NK = lambda s: re.sub(r"[^0-9A-Z]", "", str(s or "").upper())
_LAST = {}


def kget(u):
    h = urllib.parse.urlsplit(u).netloc
    w = 3.0 - (time.time() - _LAST.get(h, 0))
    if w > 0:
        time.sleep(w)
    _LAST[h] = time.time()
    return pf.get(u)


def main():
    t0 = time.time()
    raw, tok = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    codes = sorted({str(it.get("code") or "").strip().upper() for it in raw if isinstance(it, dict) and NK(it.get("brand")) in ("NEWERA",)
                    and str(it.get("status") or "").lower() != "planned"})
    half = int(TASK[1:])
    o = {"n_codes": len(codes), "half": half}
    t = kget("https://www.neweracapkorea.com/sitemap.xml").text
    us = [unescape(x).strip() for x in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", t)]
    o["n_sitemap"] = len(us)
    o["sm_kinds"] = collections.Counter(re.sub(r"\?.*", "", urllib.parse.urlsplit(u).path) for u in us).most_common(6)
    prods = [u for u in us if "branduid=" in u]
    o["n_prod"] = len(prods)
    o["uid_n"] = len({re.search(r"branduid=(\d+)", u).group(1) for u in prods})
    part = prods[half::2]
    mp, hits, samples, errs = {}, {}, [], 0
    for u in part:
        if time.time() > t0 + int(os.environ.get("BUDGET", "720")):
            o["cut"] = True; break
        try:
            tt = kget(u).text
        except Exception as e:
            errs += 1
            if errs > 5: o["stop"] = f"{type(e).__name__}: {str(e)[:120]}"; break
            continue
        mpn = re.findall(r'"mpn"\s*:\s*"([^"]+)"', tt)[:3]
        price = re.findall(r'"price"\s*:\s*"?([0-9.]+)', tt)[:3]
        cons = re.findall(r"(?:소비자가|정상가)[^0-9]{0,80}?([0-9]{1,3}(?:,[0-9]{3})+)", tt)[:3]
        sale = re.findall(r"(?:판매가)[^0-9]{0,80}?([0-9]{1,3}(?:,[0-9]{3})+)", tt)[:3]
        for m in mpn:
            mp.setdefault(m, 0); mp[m] += 1
        nt = NK(tt)
        for c in codes:
            if NK(c) in nt:
                hits.setdefault(c, []).append({"u": u, "mpn": mpn, "price": price, "cons": cons, "sale": sale})
        if len(samples) < 6:
            samples.append({"u": u, "mpn": mpn, "price": price, "cons": cons, "sale": sale, "title": (re.search(r"(?is)<title[^>]*>(.*?)</title>", tt) or [None, ""])[1][:60]})
    o["read"] = len(part) if not o.get("cut") else None
    o["n_mpn"] = len(mp)
    o["mpn_shapes"] = collections.Counter(re.sub(r"\d", "9", m) for m in mp).most_common(5)
    o["hits"] = hits
    o["samples"] = samples
    o["secs"] = int(time.time() - t0)
    enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
