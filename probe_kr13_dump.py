# 임시 시험(병합 안 함 · PR 전에 지움): price_fetch를 실제 목록으로 돌린 뒤 새 브랜드 SKU 상품만 암호화해서 찍음(ERP 품번이 공개 로그에 남지 않게)
import base64, collections, json, os, re, subprocess, tempfile, zlib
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


d = json.load(open("docs/prices.json"))
NEW = ("s-alessi-", "s-brooks-", "s-mizuno-", "s-converse-")
its = [it for it in d.get("items") or [] if str(it.get("id") or "").startswith(NEW)]
by = collections.Counter(it["id"].split("-")[1] for it in its)
kr = collections.Counter(it["id"].split("-")[1] for it in its if ((it.get("m") or {}).get("KR") or {}).get("p"))
enc_out({"by": by, "kr": kr, "items": [{k: it.get(k) for k in ("id", "code", "name", "kind", "kr_status")} | {"KR": (it.get("m") or {}).get("KR")} for it in its],
           "krst": {b: dict(collections.Counter(it.get("kr_status") for it in d.get("items") or [] if it.get("kind") == "sku" and it.get("brand") == b and it.get("kr_status"))) for b in ("알레시", "브룩스", "미즈노", "컨버스")},
           "n_none_tags": len((d.get("kr_none") or {}).get("tags") or []),
           "conv_29cm": sum(1 for it in its if it["id"].startswith("s-converse-") and (((it.get("m") or {}).get("KR") or {}).get("shop") == "29cm")),
           "n_sku": sum(1 for it in d.get("items") or [] if it.get("kind") == "sku"),
           "n_sku_kr": sum(1 for it in d.get("items") or [] if it.get("kind") == "sku" and ((it.get("m") or {}).get("KR") or {}).get("p"))})
