# 임시 시험(병합 안 함 · PR 전에 지움): 177차 — 톰브라운 한국 몰 변형 품번 꼴(공개 상품 목록만)(결과는 암호화)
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
import hashlib, urllib.request, datetime, requests




def main():
    ls = pf._shop_all("https://www.thombrowne.com/ko-kr", pages=30, lim=250, stop=time.time() + 300)
    bad, pat = [], collections.Counter()
    for p in ls:
        vs = [v for v in p.get("variants") or [] if isinstance(v, dict)]
        tr = [pf._tb_var(v) for v in vs]
        if vs and not any(tr):
            bad.append({"h": str(p.get("handle"))[-50:], "opts": [o_.get("name") for o_ in p.get("options") or []],
                        "v": [(v.get("sku"), v.get("option1"), v.get("option2"), v.get("price")) for v in vs[:3]]})
            for v in vs[:1]:
                pat[re.sub(r"[0-9]", "9", re.sub(r"[A-Z]", "A", pf._sku_norm(v.get("sku"))))] += 1
    enc_out({"n": len(ls), "partial": bool(getattr(ls, "partial", False)), "bad_n": len(bad), "pat": pat.most_common(40), "bad": bad[:60]})


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
