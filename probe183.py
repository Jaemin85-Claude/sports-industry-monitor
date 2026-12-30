# 임시 시험(병합 안 함 · PR 전에 지움): 183차 — 단톤 세일·꼴 다른 품번, 수페르가 1품번 국내 공식몰 확인(결과는 암호화)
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




import hashlib, hmac, urllib.request, datetime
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




def dt_task(raw):
    codes = sorted({str(it.get("code") or "").strip().upper() for it in raw if isinstance(it, dict) and NK(it.get("brand")) == "DANTON"})
    base, pre = pf.DT_KR
    ps = pf._shop_all(base + pre, pages=pf.DT_PAGES, lim=250)
    o = {"n_codes": len(codes), "n_products": len(ps), "partial": bool(getattr(ps, "partial", False))}
    def prod(p):
        tg = p.get("tags") if isinstance(p.get("tags"), list) else str(p.get("tags") or "").split(",")
        txt = re.sub(r"<[^>]+>", " ", str(p.get("body_html") or ""))
        return {"h": p.get("handle"), "t": p.get("title"), "ty": p.get("product_type"), "tags": [str(t).strip() for t in tg][:12],
                "codes": sorted(set(pf.DT_RX.findall((txt + " " + str(p.get("title") or "")).upper()))),
                "opts": [o_.get("name") for o_ in p.get("options") or [] if isinstance(o_, dict)],
                "v": [[v.get("option1"), v.get("option2"), v.get("price"), v.get("compare_at_price"), v.get("available")] for v in (p.get("variants") or [])[:30] if isinstance(v, dict)],
                "pub": p.get("published_at"), "upd": p.get("updated_at"), "body": re.sub(r"\s+", " ", txt)[:400]}
    per = {}
    for c in codes:
        st = "-".join(c.split("-")[:2]) if c.startswith("DT-") else c
        if pf.DT_RX.fullmatch("#" + st) or re.fullmatch(r"(?:DT-[A-Z]|JD-)\d{4}", st):
            hits = [prod(p) for p in ps if st in " ".join(pf.DT_RX.findall((re.sub(r"<[^>]+>", " ", str(p.get("body_html") or "")) + " " + str(p.get("title") or "")).upper()))]
            per[c] = {"kind": "style", "st": st, "hits": hits[:6]}
        else:
            kws = [w for w in re.split(r"[-_ ]", c) if len(w) >= 3 and not w.isdigit()]
            kws2 = [re.sub(r"\d+$", "", w) for w in kws]
            hits = []
            for p in ps:
                blob = (str(p.get("title") or "") + " " + str(p.get("handle") or "") + " " + re.sub(r"<[^>]+>", " ", str(p.get("body_html") or ""))).upper()
                if any(k and k in blob for k in kws2) or NK(c)[:8] in NK(blob):
                    hits.append(prod(p))
            per[c] = {"kind": "shape", "kws": kws2, "hits": hits[:6]}
    o["per"] = per
    return o


def sg_task(raw):
    codes = sorted({str(it.get("code") or "").strip().upper() for it in raw if isinstance(it, dict) and NK(it.get("brand")) == "SUPERGA"})
    o = {"codes": codes}
    rb = kget("https://superga.co.kr/robots.txt").text
    maps = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", rb)[:5] or ["https://superga.co.kr/sitemap.xml"]
    us = []
    for m in maps[:3]:
        try:
            t = kget(m).text
            ls = [unescape(x).strip() for x in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", t)]
            if "<sitemapindex" in t[:2000]:
                for mm in ls[:8]:
                    t2 = kget(mm).text
                    us += [unescape(x).strip() for x in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", t2)]
            else:
                us += ls
        except Exception as e:
            o.setdefault("sm_err", []).append(f"{type(e).__name__}: {str(e)[:120]}")
    o["n_urls"] = len(us)
    pages = []
    for c in codes:
        st = re.split(r"[-./ _]", c)[0]
        exact = [u for u in us if NK(c) in NK(urllib.parse.unquote(u))]
        same = [u for u in us if NK(st) in NK(urllib.parse.unquote(u))]
        o.setdefault("hits", {})[c] = {"exact": len(exact), "style": len(same)}
        for u in (exact + [x for x in same if x not in exact])[:24]:
            try:
                t = kget(u).text
                rec = {"c": c, "exact": u in exact, "u": urllib.parse.unquote(u)[-90:]}
                try:
                    full, ex = pf.cafe24_full(t)
                    rec["full"] = full; rec["cur"] = ex.get("cur_price"); rec["lst"] = ex.get("lst")
                except Exception as e:
                    rec["c24err"] = f"{type(e).__name__}: {str(e)[:100]}"
                rec["meta_p"] = re.findall(r'product:price:amount"\s+content="([0-9.,]+)"', t)[:2]
                rec["title"] = (re.search(r"(?is)<title[^>]*>(.*?)</title>", t) or [None, ""])[1].strip()[:90]
                rec["soldout"] = bool(re.search(r"품절|SOLD ?OUT", t[:200000]))
                pages.append(rec)
            except Exception as e:
                pages.append({"c": c, "u": urllib.parse.unquote(u)[-90:], "err": f"{type(e).__name__}: {str(e)[:120]}"})
    o["pages"] = pages
    return o


def main():
    t0 = time.time()
    raw, tok = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    o = {"today": str(datetime.date.today())}
    for nm, fn in (("dt", dt_task), ("sg", sg_task)):
        try:
            o[nm] = fn(raw)
        except Exception:
            o[nm] = {"err": traceback.format_exc()[-1500:]}
    o["secs"] = int(time.time() - t0)
    enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
