# 임시 시험(병합 안 함 · PR 전에 지움): 167차 — 토박스(메듀즈·멜리사 옛 품번)·더디엠·페이유에 국내 공식몰 품번 검색(암호화)(결과는 암호화)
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




MALLS = {"MEDUSE": ["https://toebox.com"], "MELISSA": ["https://toebox.com", "https://shopmelissa.kr"], "DERDM": ["https://derdm.com"], "FEIYUE": ["https://unitedlabels.co.kr"]}


def search(base, kw):
    r = pf.get(f"{base}/product/search.html?keyword={urllib.parse.quote(kw)}")
    ls = list(dict.fromkeys(re.findall(r'href="(/product/[^"?#]+?/\d+/)(?:category/\d+/display/\d+/?)?"', r.text)))
    empty = bool(re.search(r"검색결과가 없습니다|일치하는 정보가 없습니다|검색 결과가 없습니다", r.text))
    return ls, empty, len(r.text)


def page(base, l_):
    rr = pf.get(base + l_)
    t = rr.text
    o = {"u": l_, "name": pf._ld_name(t), "final": rr.url}
    o["codes"] = sorted(set(re.findall(r"\b[A-Z]{2,5}[0-9A-Z]{4,14}\b", re.sub(r"<[^>]+>", " ", t))))[:40]
    for lbl in ("상품코드", "자체상품코드", "모델명", "품번", "스타일", "상품번호"):
        m = re.search(rf"{lbl}\s*</[^>]+>\s*<[^>]+>\s*(?:<[^>]+>\s*)*([^<]{{1,60}})", t)
        if m: o[lbl] = m.group(1).strip()
    try:
        o["c24"] = pf.cafe24_full(t) if hasattr(pf, "cafe24_full") else None
    except Exception as e:
        o["c24_err"] = f"{type(e).__name__}: {str(e)[:100]}"
    o["metaprice"] = re.findall(r'product:(?:price|sale_price):amount"\s*content="([\d.]+)"', t)[:4]
    o["custom"] = re.findall(r'price_custom[^>]*>\s*([\d,]+)', t)[:4]
    return o


def main():
    t0 = time.time()
    raw = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    out = {"n_raw": len(raw)}
    for b, bases in MALLS.items():
        er = [it for it in raw if isinstance(it, dict) and str(it.get("brand") or "").strip().upper() == b]
        rows = []
        for it in er:
            c = str(it.get("code") or "").strip()
            if b == "MELISSA" and re.match(pf.ML_RX, c):
                continue   # 지금 꼴 품번은 이미 7일 확인
            row = {"c": c, "n": it.get("name"), "hits": {}}
            for base in bases:
                for kw in dict.fromkeys([c, re.split(r"[-\s]", c)[0], c[:12] if len(c) > 12 else c]):
                    if not kw or len(kw) < 4:
                        continue
                    try:
                        ls, empty, n = search(base, kw)
                        h = {"ls": ls[:6], "empty": empty, "len": n}
                        if ls:
                            h["pages"] = []
                            for l_ in ls[:3]:
                                try:
                                    h["pages"].append(page(base, l_))
                                except Exception as e:
                                    h["pages"].append({"u": l_, "err": f"{type(e).__name__}: {str(e)[:120]}"})
                        row["hits"][f"{base}|{kw}"] = h
                    except Exception as e:
                        row["hits"][f"{base}|{kw}"] = {"err": f"{type(e).__name__}: {str(e)[:150]}"}
                    if time.time() - t0 > 900:
                        break
            rows.append(row)
        out[b] = rows
    # 메듀즈 분류 목록 첫 쪽(상품 이름·품번 꼴 보기)
    try:
        r = pf.get("https://toebox.com/category/meduse/737/")
        out["meduse_list"] = {"len": len(r.text), "links": list(dict.fromkeys(re.findall(r'href="(/product/[^"?#]+?/\d+/)', r.text)))[:40],
                              "names": re.findall(r'<strong class="name">.*?<span[^>]*>([^<]{2,80})</span>', r.text, re.S)[:40]}
    except Exception as e:
        out["meduse_list"] = {"err": f"{type(e).__name__}: {str(e)[:150]}"}
    out["secs"] = int(time.time() - t0)
    enc_out(out)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
