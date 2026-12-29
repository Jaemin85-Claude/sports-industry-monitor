# 임시 시험(병합 안 함 · PR 전에 지움): 164차 — 단톤 한국 경로 몰 품번·색상·정가 · 멜리사 품번 꼴(암호화)(결과는 암호화)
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



import hashlib, urllib.request, datetime


def erp_list():
    url, tok = os.environ.get(pf.SKU_ENV_URL, "").strip(), pf._sku_token()
    if not url or not tok:
        return None
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/json", "User-Agent": pf.UA})
    opener = urllib.request.build_opener(pf._NoRedirect)
    for w in (0, 15, 30, 60):
        time.sleep(w)
        try:
            with opener.open(req, timeout=40) as r:
                return json.loads(r.read()).get("items")
        except Exception:
            pass
    return None


CODE_RX = re.compile(r"\b([A-Z]{2,3}-[A-Z]?\d{3,5}[A-Z]{0,2})\b")


def strip_html(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", str(s or ""))).strip()


def danton(raw):
    o = {}
    base, pre = "https://danton.com", "/en-kr"
    t0 = time.time()
    ps = pf._shop_all(base + pre, pages=20, lim=250)
    o["n_products"], o["partial"], o["secs_list"] = len(ps), bool(ps.partial), int(time.time() - t0)
    # 통화 확인(첫 상품 .json)
    p0 = next((p for p in ps if p.get("handle")), None)
    if p0:
        try:
            d = pf._json(pf.get(f"{base}{pre}/products/{p0['handle']}.json")).get("product") or {}
            o["cur0"] = sorted({str(v.get("price_currency")) for v in d.get("variants") or [] if isinstance(v, dict)})
            o["price0"] = [(v.get("price"), v.get("compare_at_price")) for v in (d.get("variants") or [])[:3]]
            o["list0"] = [(v.get("price"), v.get("compare_at_price")) for v in (p0.get("variants") or [])[:3]]
        except Exception as e:
            o["cur0_err"] = f"{type(e).__name__}: {str(e)[:120]}"
    cat = []
    for p in ps:
        body = strip_html(p.get("body_html"))
        codes = sorted(set(CODE_RX.findall(body)) | set(CODE_RX.findall(str(p.get("title") or ""))))
        vs = p.get("variants") or []
        cat.append({"h": p.get("handle"), "t": p.get("title"), "ty": p.get("product_type"), "tags": (p.get("tags") or [])[:12],
                    "codes": codes, "opts": [(x.get("name"), x.get("values")) for x in p.get("options") or [] if isinstance(x, dict)],
                    "vs": [(v.get("option1"), v.get("option2"), v.get("option3"), v.get("price"), v.get("compare_at_price"), v.get("available"), v.get("sku")) for v in vs if isinstance(v, dict)],
                    "body": body[:400]})
    o["n_with_code"] = sum(1 for c in cat if c["codes"])
    o["cat"] = cat
    er = [it for it in raw if isinstance(it, dict) and str(it.get("brand") or "").strip().upper() == "DANTON"]
    o["erp"] = [{"c": it.get("code"), "n": it.get("name"), "st": it.get("status")} for it in er]
    return o


def melissa(raw):
    er = [it for it in raw if isinstance(it, dict) and str(it.get("brand") or "").strip().upper() == "MELISSA"]
    return {"erp": [{"c": it.get("code"), "n": it.get("name"), "st": it.get("status")} for it in er]}


def main():
    t0 = time.time()
    raw = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    o = {"n_raw": len(raw), "today": str(datetime.date.today())}
    for nm, fn in (("danton", danton), ("melissa", melissa)):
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
