# 임시 시험(PR 전에 지움) — 국내 공식몰 사이트맵 색인 크기·덜 끝남 여부(공개 자료만) · 2차: v1.60 끝 잘림 확인 포함
import time, datetime
import price_fetch as pf
pf._SKU_DAY[0] = datetime.date.today()
for b in ("가니", "메종키츠네", "캠퍼", "젠틀몬스터", "온러닝"):
    t = time.time()
    try:
        ix = pf._sku_index(b, "KR", None, time.time() + 170)
        n = len(ix); part = getattr(ix, "partial", None)
        extra = f" · ents {len(ix.ents)}" if hasattr(ix, "ents") else ""
        vals = sum(len(v) if isinstance(v, list) else 1 for v in ix.values())
        print(f"{b}: 열쇠 {n} · 주소 {vals}{extra} · partial {part} · {time.time()-t:.0f}초")
    except Exception as e:
        print(f"{b}: 오류 {type(e).__name__}: {str(e)[:120]} · {time.time()-t:.0f}초")
