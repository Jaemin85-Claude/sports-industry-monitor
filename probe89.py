# 임시 시험(병합 안 함 · PR 전에 지움): 89차 — 수페르가 국내 공식몰(superga.co.kr) 같은 스타일 상품 페이지 정가 vs 29CM 값(결과는 암호화)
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
    codes = sorted({str(it.get("code") or "").strip().upper() for it in raw if isinstance(it, dict) and NK(it.get("brand")) == "SUPERGA"
                    and str(it.get("status") or "").lower() != "planned"})
    sty = sorted({re.split(r"[-./ _]", c)[0] for c in codes})
    o = {"codes": codes, "sty": sty}
    rb = kget("https://superga.co.kr/robots.txt").text
    o["robots_sm"] = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", rb)[:5]
    maps = o["robots_sm"] or ["https://superga.co.kr/sitemap.xml"]
    us = []
    for m in maps[:3]:
        try:
            t = kget(m).text
            ls = [unescape(x).strip() for x in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", t)]
            if "<sitemapindex" in t[:2000]:
                for mm in ls[:6]:
                    t2 = kget(mm).text
                    us += [unescape(x).strip() for x in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", t2)]
            else:
                us += ls
        except Exception as e:
            o.setdefault("sm_err", []).append(f"{type(e).__name__}: {str(e)[:120]}")
    o["n_urls"] = len(us)
    pages = []
    for s in sty:
        hits = [u for u in us if NK(s) in NK(urllib.parse.unquote(u))]
        o.setdefault("hits", {})[s] = len(hits)
        for u in hits[:8]:
            try:
                t = kget(u).text
                rec = {"u": urllib.parse.unquote(u)[-80:]}
                try:
                    full, ex = pf.cafe24_full(t)
                    rec["full"] = full; rec["cur"] = ex.get("cur_price"); rec["lst"] = ex.get("lst")
                except Exception as e:
                    rec["c24err"] = f"{type(e).__name__}: {str(e)[:100]}"
                rec["meta_p"] = re.findall(r'product:price:amount"\s+content="([0-9.,]+)"', t)[:2]
                rec["title"] = (re.search(r"(?is)<title[^>]*>(.*?)</title>", t) or [None, ""])[1].strip()[:80]
                rec["custom"] = re.findall(r'span_product_price_custom[^>]*>\s*(?:<[^>]+>\s*)*([0-9,]+)', t)[:2]
                pages.append(rec)
            except Exception as e:
                pages.append({"u": urllib.parse.unquote(u)[-80:], "err": f"{type(e).__name__}: {str(e)[:120]}"})
    o["pages"] = pages
    o["secs"] = int(time.time() - t0)
    enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
