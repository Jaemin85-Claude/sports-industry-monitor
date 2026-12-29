# 임시 시험(병합 안 함 · PR 전에 지움): 165차 — 아크테릭스 한국 공식몰 페이지 한국 품번·정가(공개 상품 번호)(암호화)(결과는 암호화)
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



import datetime

VIDS = [686350, 685286, 686349, 686345, 686721, 686702, 684502, 686939]


def main():
    out = []
    for vid in VIDS:
        u = pf.ARC_KR_VIEW.format(vid)
        row = {"vid": vid}
        try:
            r = pf.get(u)
            ks = sorted({str(n.get("sku") or "").upper() for n in pf._ld_nodes(r.text) if pf._types(n) & {"product", "productgroup"}})
            row["skus"] = ks; row["name"] = pf._ld_name(r.text); row["season"] = pf._arc_season(r.text); row["final"] = r.url
            for k in ks:
                try:
                    full, ex = pf.page_price(r.text, k, "KRW", [k.lower()])
                    row.setdefault("price", {})[k] = [full, ex.get("lst"), ex.get("sale") if isinstance(ex, dict) else None]
                except Exception as e:
                    row.setdefault("perr", {})[k] = f"{type(e).__name__}: {str(e)[:120]}"
            row["models"] = sorted(set(re.findall(r"X0000(\d{4,5})", r.text)))[:20]
        except Exception as e:
            row["err"] = f"{type(e).__name__}: {str(e)[:150]}"
        out.append(row)
    enc_out({"arc": out, "today": str(datetime.date.today())})


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
