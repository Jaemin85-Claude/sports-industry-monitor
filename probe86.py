# 임시 시험(병합 안 함 · PR 전에 지움): 86차 — 아직 못 읽는 브랜드의 ERP 품번을 스타일(첫 칸)로 29CM·그랜드스테이지·ABC마트 검색 — 판매자·브랜드관(결과는 암호화)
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
NK = lambda s: re.sub(r"[^0-9A-Z]", "", str(s or "").upper())
HB = lambda b: hashlib.sha256(("r86|" + re.sub(r"[^0-9A-Z]", "", str(b or "").upper())).encode()).hexdigest()[:20]
D_H = set(json.loads(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe86_h.json")).read())["d"])
ART_H = set(json.loads(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe86_h.json")).read())["a"])
_LAST = {}


def kget(u):
    h = urllib.parse.urlsplit(u).netloc
    w = 3.0 - (time.time() - _LAST.get(h, 0))
    if w > 0:
        time.sleep(w)
    _LAST[h] = time.time()
    return pf.get(u)


def styles(codes):
    out = []
    for c in codes:
        c = c.strip().upper()
        seg = re.split(r"[-./ _]", c)[0]
        for q in [seg] + ([re.match(r"^(\d{5,})[A-Z]{2,5}$", seg).group(1)] if re.match(r"^(\d{5,})[A-Z]{2,5}$", seg) else []):
            if len(NK(q)) >= 4 and q not in out:
                out.append(q)
    return out


def hit_in(name, q):
    n = str(name or "").upper()
    if len(NK(q)) >= 6:
        return NK(q) in NK(n)
    return bool(re.search(r"(?<![0-9A-Z])" + re.escape(q) + r"(?![0-9])", n))


def sweep(raw, grp, t_end):
    by = collections.defaultdict(list)
    for it in raw:
        if not isinstance(it, dict) or str(it.get("status") or "").lower() == "planned":
            continue
        b = str(it.get("brand") or "").strip().upper()
        if HB(b) in D_H and int(hashlib.sha1(NK(b).encode()).hexdigest(), 16) % 4 == grp:
            by[b].append(str(it.get("code") or "").strip().upper())
    out = {}
    for b in sorted(by):
        codes = sorted(set(by[b]))
        qs = styles(codes)
        rec = {"n_codes": len(codes), "n_styles": len(qs), "dropped": max(0, len(qs) - 12), "r29": {}, "art": {}, "halls": {}}
        for q in qs[:12]:
            if time.time() > t_end:
                rec["cut"] = True; break
            try:
                d = json.loads(kget(pf.R29_SEARCH.format(urllib.parse.quote(q))).text)
                its = [x for x in (d.get("data") or []) if isinstance(x, dict)]
                hs = [{"nm": x.get("itemName"), "h": f"{x.get('frontBrandNameEng')}#{x.get('frontBrandNo')}", "cp": x.get("consumerPrice"), "no": x.get("itemNo")}
                      for x in its if hit_in(x.get("itemName"), q)]
                rec["r29"][q] = {"n": len(its), "hits": hs[:8]}
                for h in hs:
                    rec["halls"].setdefault(h["h"], {"n": 0, "no": h["no"]})["n"] += 1
            except Exception as e:
                rec["r29"][q] = {"err": f"{type(e).__name__}: {str(e)[:120]}"}
            if HB(b) in ART_H:
                for ch, host, shop in pf.ART_CH[:1]:
                    try:
                        d = json.loads(kget(pf.ART_SEARCH.format(h=host, q=urllib.parse.quote(q), ch=ch)).text)
                        rows = d.get("SEARCH") if isinstance(d.get("SEARCH"), list) else []
                        rec["art"][q] = {"n": d.get("SEARCH_COUNT"), "grp": d.get("GROUP_COUNT_CHNNL_NO"),
                                         "rows": [{k: x.get(k) for k in ("STYLE_INFO", "BRAND_EN_NAME", "NRMAL_AMT", "PRDT_DC_PRICE", "PRDT_NAME", "MNFTR_NAME")}
                                                  for x in rows if isinstance(x, dict) and (hit_in(x.get("STYLE_INFO"), q) or hit_in(x.get("PRDT_NAME"), q))][:6]}
                    except Exception as e:
                        rec["art"][q] = {"err": f"{type(e).__name__}: {str(e)[:120]}"}
        for h, v in sorted(rec["halls"].items(), key=lambda kv: -kv[1]["n"])[:3]:
            if time.time() > t_end:
                break
            try:
                t = kget(f"{pf.R29_WWW}/products/{v['no']}").text
                sm = re.search(r'<td[^>]*data-stn-id="[^"]*_상호명"[^>]*>\s*([^<]{1,60}?)\s*<', t)
                im = re.findall(r'<td[^>]*data-stn-id="([^"]*(?:수입|제조)[^"]*)"[^>]*>\s*([^<]{1,80}?)\s*<', t)
                v["seller"] = sm.group(1) if sm else None
                v["imp"] = im[:3]
            except Exception as e:
                v["seller_err"] = f"{type(e).__name__}: {str(e)[:100]}"
        out[b] = rec
    return out


def main():
    t0 = time.time()
    raw, tok = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    grp = int(TASK[1:])
    o = {"grp": grp}
    try:
        o["sweep"] = sweep(raw, grp, t0 + int(os.environ.get("BUDGET", "720")))
    except Exception:
        o["err"] = traceback.format_exc()[-1500:]
    o["secs"] = int(time.time() - t0)
    enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
