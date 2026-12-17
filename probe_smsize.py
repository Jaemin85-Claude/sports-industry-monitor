# 임시 시험(PR 전에 지움) — 국내 공식몰 사이트맵 색인 크기·덜 끝남 여부(공개 자료만) · 3차: 온러닝 해외·닥터마틴 미국·영국(v1.60 끝 잘림 확인 영향)
import time, datetime
import price_fetch as pf
pf._SKU_DAY[0] = datetime.date.today()
for cc in ("US", "GB", "DE", "JP"):
    t = time.time()
    try:
        ix = pf._sku_index("온러닝", cc, None, time.time() + 170)
        print(f"온러닝 {cc}: 열쇠 {len(ix)} · partial {ix.partial} · {time.time()-t:.0f}초")
    except Exception as e:
        print(f"온러닝 {cc}: 오류 {type(e).__name__}: {str(e)[:120]}")
t = time.time()
try:
    w = pf._sku_idx_web()
    for cc, ix in w.items():
        print(f"닥터마틴 {cc}: 열쇠 {len(ix)} · partial {getattr(ix, 'partial', None)} · {time.time()-t:.0f}초")
except Exception as e:
    print(f"닥터마틴 web: 오류 {type(e).__name__}: {str(e)[:120]}")
