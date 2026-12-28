# -*- coding: utf-8 -*-
"""
sports-industry-monitor — Phase 10: 물류 (운임·운송기간)
v1.14: (대표 지시 2026-12-28 'PortWatch 429 원인 확인' → '건너뛰기로 고치기') 원인 = PortWatch(IMF ArcGIS Online)의 분당 요청 한도 — 서버 답
      'API calls quota exceeded (6191 request units)! maximum allowed request units (6000) per Minute. Retry after 60 sec.'(임시 시험 151차 · GitHub 서버 3대 · 12/28 08:38 UTC:
      분당 6,147~12,778단위 · 우리 값 질의는 3단위 · IP와 상관없이 IMF 계정 전체 이용자가 함께 쓰는 한도) — 우리 요청 탓이 아님 · 지난 30일 세 번(12/15 · 12/21~22 · 12/28~) ·
      앞의 두 번은 새 주간 자료(화 14:00 UTC — 한국 화 23:00)가 올라오며 풀림 · 레이어 정보·건수 질의(가벼운 요청)는 그동안에도 받음 →
      ① 실행마다 먼저 두 층(해협 Daily_Chokepoints_Data · 항만 Daily_Ports_Data)의 레이어 정보(…/FeatureServer/0?f=json)로 원본 마지막 갱신 시각
         editingInfo.dataLastEditDate만 읽음(PW_SRC · 로그 '[PortWatch 원본 갱신] 해협 12-22 23:13 · 항만·거점 12-22 23:11(한국 시각)')
      ② 받아 둔 항목이 원본과 같으면 값 질의 없이 그대로 '최신'(이전 값 표시 없음 · pw_fresh) — 조건: 항목 값을 실제로 받은 시각 got(UTC · 값 질의가 성공한 때 ·
         건너뛴 날은 안 옮김 · 없는 옛 항목은 마지막으로 받은 날 00:00 한국 시각으로 조심스럽게)이 원본 갱신 시각 + 1시간(레이어 정보·응답 캐시 max-age 3600) 뒤 ·
         질의 꼴 q(조건·칸·전쟁 전 기간·판 PW_SIG_V — 항만 번호·기간을 바꾸면 다시 물음 · 옛 항목은 블록 칸·기준 기간이 같을 때만)가 같음 ·
         건수 질의(returnCountOnly — 분당 한도에도 받음)로 본 원본 행 수가 받을 때 수(cnt)와 같음(못 받으면 갱신 시각만으로 · 연결 안 됨·요청 제한이면 그 실행은 건수 확인 그만) ·
         로그 '원본이 m-d 갱신 뒤로 그대로 — n곳은 받아 둔 값이 최신(다시 묻지 않음)' · 그 밖(원본 새로 갱신·행 수 달라짐·이전 값 항목·레이어 정보를 못 읽음)은 예전처럼 물음(429면 예전 규칙)
      ③ 원본 갱신 멈춤(PortWatch 공지: 2027년 초 AIS 공급사 교체로 갱신 잠시 멈춤): 층 원본(레이어 정보 갱신 시각)이 10일(PW_SRC_DAYS — 평소 주 1회) 넘게 그대로면
         그 층의 받아 둔 항목을 값 질의 없이 이전 값으로 표시(조용한 줄 '원본 갱신 멈춤' · 층 단위라 해협·항만이 같은 날 · 이전 값 날짜 = 멈춤으로 본 전날) →
         v1.9 규칙대로 7일 넘는 날 한 번만 '오래된 이전 값' 실패 표시(까닭 'PortWatch 원본 갱신 멈춤(최신 날짜 m-d)' — 그 항목이 멈춤일 때만 · 블록들이 한 실행에 함께),
         그 뒤 값이 돌아올 때까지 조용히(블록 줄도 '(PortWatch 원본 갱신 멈춤)') · 다시 물어도(레이어 정보를 못 읽은 날·건수가 달라진 날·LOGI_PW_FORCE) 받아 둔 멈춤 값과 같은
         옛 날짜이고 원본이 그사이 갱신되지 않았으면 멈춤을 이어 감(pw_frozen) · 층은 갱신되는데 한 항목만 새 날짜가 없으면 멈춤이 아님 — v1.13대로 30일 넘으면 '실패'(PwOld) ·
         못 쓴 답을 받은 시각 chk·행 수를 남겨 원본이 그 뒤로 그대로면 다음 실행은 묻지 않고 같은 '실패' 줄(pw_fresh 'same' — 이미 알렸으면 조용히) ·
         원본 갱신 멈춤·이미 알린 항목뿐인 PortWatch 블록은 '물류 자료 8개 중 4개 못 받음' 셈에서 뺌(블록 pw_quiet · 알림 끝 '원본 갱신 멈춤·이미 알린 PortWatch n개 뺌' · 항목 freeze = 최신 날짜)
      ④ 값 질의를 거의 안 하는 날도 'PortWatch 질의 n번 모두 못 받음'(질의·주소 바뀜 의심) 경고가 잘못 나지 않게 받아 둔 값을 쓴 항목이 있으면 실행 전체 규칙은 빼고 층 규칙만
      ⑤ 환경 변수 LOGI_PW_FORCE=1이면 원본 갱신 확인 없이 모두 물음(브랜치 시험용) · 레이어 정보는 5·10초 제한(앞 층이 연결 안 되면 다음 층은 건너뜀) ·
         남은 시간이 PW_RESERVE + 20초 밑이면 레이어 정보, PW_RESERVE 밑이면 건수 확인을 안 함(뒤 자료 시간) · 값 질의가 주 1회 수준으로 줄어듦 ·
         Hub CSV 통째 내려받기는 IMF 이용약관(허락 없는 자동 대량 내려받기 금지)이라 쓰지 않음
v1.13: (대표 지시 2026-12-28 '요청 방식·주소를 바꿔 진단해서 원인 확인 · 해수부 장애면 PortWatch·관세청처럼 한 번만') 부산 입항 선박(해수부 PORT-MIS 15006353)이
      12/23부터 매일 RemoteDisconnected로 못 받음(새 서버 2대도 같음 · 같은 apis.data.go.kr의 관세청 오픈 API는 정상) → 임시 시험 147~150차(GitHub 서버 ·
      인증키 가림): 주소(1192000/VsslEtrynd5/Info5 — 포털 목록 그대로 · 폐지 안내 없음)·요청 모양(Connection: close · _type=json · 인자 순서 · http)·
      요청 간격(0.2~30초)과 상관없이 해수부 서버가 요청의 약 25~40%를 약 10초 뒤 응답 없이 끊음(받은 요청은 1~4초 · 결과 코드 00) — 우리 요청 방식 문제가 아니라
      해수부 서버 쪽 간헐 장애. 한 실행에 최근 7일만 약 15쪽이라 쪽마다 2번(5초 쉬고)이면 거의 매일 한 쪽은 두 번 다 끊겨 그 기관 남은 자료를 건너뜀(DGK_DOWN)
      ① 해수부 선박입출항 쪽은 빨리 끊긴 요청(연결 끊김이 20초 안)이면 6번까지(PM_TRIES · 2초 쉬고) · 시간 초과·5xx·느린 끊김은 예전처럼 2번까지 · 읽기 시간 초과 30초
         (전에는 90초 — 받은 쪽은 1~4초) · 응답 중 끊김(ChunkedEncodingError)도 다시 요청 · 쪽 사이 1초(전에는 0.2초) · 로그 '해수부 서버가 끊은 요청 n번 — 다시 요청해 받음' ·
         PortWatch 처음 받기가 남기는 시간 PW_RESERVE 150 → 240초(부산 최근 7일이 끊김을 다시 요청하며 약 1~3분 — 12/28 임시 시험 150차 실측 약 200초)
      ② 그래도 마지막 차례까지 연결 오류로 못 받고, 같은 포털의 관세청 오픈 API(국가별 물동량)는 연결 오류 없이 답했고, 다른 공공데이터포털 자료는 연결 오류가 없고,
         모든 서버가 연결 시험에서 막힌 날이 아니면 해수부 서버 쪽 장애로 보고 한 장애에 한 번만 — 기록 logistics.json dgk_conn.mof {since: 이 장애에서 처음 마지막 차례까지
         못 받은 날, at: 알린 날}: 첫날은 조용히('내일도 못 받으면 한 번 알림') · 둘째 날 한 번 '공공데이터포털 연결 오류 n일째 … 해수부 서버 쪽 문제로 보임 …' 실패 표시 ·
         그 뒤 받을 때까지 조용히('… m-d에 알린 장애 그대로') — 이 장애 동안은 부산 입항 선박 '오래된 이전 값·값 없음' 실패 표시도 없음 · 항목 줄([WARN])은 알릴지 정한 뒤
         실행 끝에(MOF_ERR) · 부산 입항 선박을 물어 받았거나 연결 오류가 아니면 기록을 지움(새 장애는 다시 한 번) · 그 밖(포털 쪽·모두 막힘)은 예전처럼 매일 ·
         지난 날 채우기의 연결 오류 줄은 오류 원문 대신 갈래만(12:23 점검이 …Error 낱말을 알림으로 읽음)
v1.12: (대표 지시 2026-11-23 '봇 이름에서 저장소 주소 빼주세요' · '봇 이름도 일반 이름으로 바꿔주세요') 접속 이름(User-Agent)을 'market-monitor logistics'로 — 저장소 주소·저장소 이름을 뺌.
v1.11: (대표 지시 2026-11-11 '추천 순서대로' 3번) 관세청 운송비용 파일 3개 — 공공데이터포털 화면 개편(KRDS · 10/29 무렵)으로 화면에 내려받기 번호(FILE_…)가 없고
      내려받기는 화면 스크립트 함수(fileDetailObj.fn_fileDataDown)로만 됨 → 화면 내부 스크립트는 쓰지 않고 공식 오픈 API(파일데이터 자동변환 — 명세
      https://infuser.odcloud.kr/oas/docs?namespace={번호}/v1 · 키 없이 읽힘, 자료 https://api.odcloud.kr/api/{번호}/v1/uddi:… · 인증키 DATA_GO_KR_API_KEY)로 받음(kcs_api_csv —
      명세에서 가장 최근 파일 경로·칸 순서 → 1,000행씩 전부 → CSV로 바꿔 parse_kcs_csv 검사 그대로 · 기간 '202609'·'2026.09'도 '2026-09'로) · 화면에 번호가 다시 생기면 예전처럼 파일 ·
      로그 끝 '· 오픈 API' · 블록 via(file/api). 11/11 GitHub 서버 시험: 명세 3개 모두 읽힘(칸 = 기간·미국·유럽연합·중국·일본·베트남 — 해상은 미국서부·미국동부) ·
      자료 요청은 HTTP 401 '등록되지 않은 인증키' → 데이터마다 활용신청 필요(15116806 해상 수입 · 15116850 해상 수출 · 15116807 항공 수입) — 그동안은
      '오픈 API 활용신청 필요(등록되지 않은 인증키) — …' 줄(‘인증키 오류’로 시작하지 않아 v1.10 관세청 한 번만 알림 그대로 · 11/09에 이미 알림). 받아 둔 값은 9월분(파일 20260930 ·
      차기 등록 예정 11/18 — 10월분부터 못 받음)
v1.10: (대표 지시 2026-11-09 '관세청 한 번만') 관세청 운송비용 파일 3개가 10/29부터 화면에서 내려받기 번호(FILE_…)를 못 찾아 이전 값(공공데이터포털
      활용신청 전) → 11/09부터 매일 '오래된 이전 값' 실패 표시(빨간 X · 머리 단추 '조치 필요' · 12:23 점검 알림)였고 그 전에도 매일 [WARN] 줄 →
      관세청 자료(ONCE_KEYS = 운송비용 파일 3 · 국가별 물동량 2)는 PortWatch(v1.9)처럼 한 기간에 한 번만:
      ① 이전 값이 기준일(10일) 안이면 항목 줄을 '[WARN] … 실패' 대신 '이번 실행 못 받음 — … · 이전 값(10-29 받은 값 · 기준 10일 안)'(오류 원문의
         …Error·'실패' 낱말은 '오류'·'못 받음'으로 — 12:23 점검이 매일 읽지 않게)
      ② 기준일을 넘는 날 한 번 '[WARN] … 실패' 줄 + '오래된 이전 값' 실패 표시 → 알린 기록 gap_told {"블록:": {"since", "at"}}(PortWatch와 같은 칸 ·
         항목 없이 '블록:') — 그 뒤 같은 since면 값이 돌아올 때까지 조용히('… · 이전 값(10-29 받은 값 · 기준 10일 넘음 · 11-09에 알림)' · 실패 표시에서 뺌)
      ③ 이전 값도 없는 값 없음은 첫날 '[WARN] … 실패 … 값 없음' 줄이 알림 — 그날 기록, 그 뒤 조용히(PortWatch와 같게 기준일 넘는 날 실패 표시 없음) ·
         기록은 그 줄을 실제로 쓴 날만(ONCE_WARNED — 막힌 첫날 조용한 연결 오류 줄(NET_QUIET)인 날은 기록 안 함 → 다음 실패 날 [WARN] 줄 · 검토 반영)
      ④ '절반 이상'(8개 중 4개) 셈에서 기록이 있는(이미 알렸거나 오늘 알리는) 관세청 자료는 뺌(분모 8 그대로 — 연결 시험에서 막힌 파일과 같게) ·
         그 실패 표시 끝에 '이미 알린 관세청 자료 n개 뺌'
      ⑤ 기록 표시 logistics.json told_customs: true — 표시가 없는 v1.9 파일에서 처음 넘어오는 실행만 지난 실행 날 이미 기준일을 넘은 것은 그 실행이
         알린 것으로(11/09 아침 실행이 알림 → 병합 뒤 실행부터 조용히) · 새 값을 받거나 since가 바뀌면 기록을 지움(새 기간은 다시 한 번) ·
         표시는 늘 쓰고, 이 차례가 판단하지 않는 관세청 자료(다시 받기로 넘김)는 옛 파일 추정분까지 기록으로 넘김 — 다시 받기 차례는 기록으로만(검토 반영)
      그대로: 공공데이터포털 연결 오류 줄·'연결 안 됨 n일째'·인증키 오류(바로 실패 표시)·KCCI·정시율·부산 입항 선박·PortWatch 규칙 · 화면(물류 맺음 줄
      '이전 값 3' · 수집 상태 '못 받음 n곳')은 그대로
v1.9: (대표 지시 2026-11-02 '상하이도 매일 말고 한 번만 알리게 해주세요') v1.8은 원본 자료 없음만 한 번 알리고, 다른 까닭(상하이 — port1188
      행 질의가 계속 400 'Cannot perform query'·'Invalid URL' · 10/28부터 이전 값)으로 7일을 넘은 PortWatch 항목은 11/05부터 매일 '실패' 줄 +
      '오래된 이전 값' 실패 표시 → PortWatch(해협·항만·거점)의 오래된 이전 값·값 없음은 까닭(원본 자료 없음·서버 오류·시간 초과·연결 안 됨 등)과
      상관없이 한 기간에 한 번만:
      ① 알린 기록 gap_told(칸 이름은 그대로 — 뜻은 'PortWatch 오래된 이전 값·값 없음 알린 기록')에 7일을 넘어 알린 항목을 모두 기록 · 이전 값이
         없는 항목은 첫날 '실패 … 값 없음' 줄(블록째는 [WARN] 줄)이 알림이라 그날 기록(원본 자료 없음이 아니어도 — 8일째 실패 표시 없음)
      ② 기록이 있으면(같은 since) 까닭이 바뀌어도(400 → 원본 자료 없음 · 반대도) 값이 돌아올 때까지 조용히(항목 줄 '이번 실행 못 받음 — … ·
         이전 값(10-28 받은 값 · 기준 7일 넘음 · 11-05에 알림)' — PW_TOLD · 알린 날은 v1.8처럼 '실패' 줄) — v1.8의 '매일 그 밖으로 알리던 항목이
         원본 자료 없음이 되면 까닭과 함께 한 번 더'는 없앰 · 새 값을 받거나 since가 바뀌면 지움(새 기간은 다시 한 번)
      ③ 실패 표시 문구: 원본 자료 없음은 'PortWatch 원본에 자료 없음: …', 그 밖은 '이전 값: 상하이'(원본 자료 없음과 섞이면 '그 밖 이전 값: …' —
         전에는 그 밖만 있으면 이름이 없었음) · 이미 알린 항목은 빼고 '이미 알린 n곳 뺌'(까닭이 여럿이라 '원본 자료 없음' 낱말을 뺌)
      ④ 기록 표시 logistics.json told_all: true(PortWatch를 판단한 실행이 씀 · 다시 받기 차례는 지난 값 그대로) — 표시가 없는 v1.8·v1.7 파일에서
         처음 넘어오는 실행만: 지난 실행 날 이미 기준일을 넘은 이전 값·값 없음은 그 실행이 알린 것(v1.7은 모두 · v1.8은 그 밖을 매일)으로 기록하고
         조용히 — 11/05 뒤에 병합돼도 상하이를 다시 알리지 않음(pw_told_at). 다른 물류 자료(관세청·KCCI·정시율·물동량·부산 선박)·'PortWatch …
         질의 n번 모두 못 받음'·'절반 이상'·기준일 안의 연결 안 됨·요청 제한 '실패' 줄은 그대로
      ⑤ (검토 반영) 알린 뒤 조용한 항목 줄은 연결 안 됨이면 오류 원문(ConnectionError: HTTPSConnectionPool …) 대신 'PortWatch 연결 안 됨'
         (12:23 점검이 오류로 읽지 않게 — v1.3 갈래만 규칙) · 블록째 '이번 실행 모두 못 받음(…)'의 까닭은 그 실행을 그만둔 까닭(PW_DOWN '호르무즈
         해협에서 연결 안 됨'·'요청 제한·권한 오류' · 그 층 PW_LAYER_STOP)을 먼저, 없으면 전처럼 '서버 오류'·'원본에 자료 없음'
v1.8: (대표 지시 2026-11-02 '한 번만 알리게 바꿔주세요') v1.7은 PortWatch 원본에 자료 없는 8곳(부산·홍콩·앤트워프·싱가포르·닝보·LA/롱비치·
      포트클랑·함부르크)이 11/05부터 원본이 돌아올 때까지 매일 '실패' 줄 + '오래된 이전 값' 실패 표시(빨간 X → 12:23 점검 알림) →
      ① 알린 기록 logistics.json gap_told {"블록:항목": {"since": 이전 값(값 없음)이 시작된 날, "at": 알린 날}}(블록째 값 없음은 "블록:") — 다음 실행이
         읽어 이어 감 · PortWatch 블록(해협·항만·거점)만
      ② 기준일(7일)을 넘은 원본 자료 없음 항목은 처음 넘은 날 한 번만 v1.7처럼 '실패' 줄 + 실패 표시(까닭 포함)에 넣고 기록 — 그 뒤 같은 since면
         실패 표시에서 빼고(블록에 남은 게 없으면 블록째 뺌) 항목 줄은 '이번 실행 못 받음 — … · 이전 값(10-28 받은 값 · 기준 7일 넘음 · 11-05에
         알림)'('실패'·[WARN] 없음 · 판단은 지난 실행 기록으로 — PW_TOLD · 알린 날에는 '실패'). 그 뒤 이번 실행에 원본 자료 없음으로 못 가렸어도
         (건수 질의 오류 + 행 질의 400 등) 새 값을 못 받았으니 그대로 뺌 · 블록이 이 항목들과 서버 오류(7일 안)만으로 모두 이전 값이면 '이번 실행
         모두 못 받음'(PwKept · [WARN] 없음). 이전 값이 없는 원본 자료 없음 항목은 v1.7대로 첫날 '실패 … 값 없음' 줄이 알림 — 그날 기록해 그 뒤
         조용히(블록째 값 없음은 모든 항목이 원본 자료 없음일 때만)
      ③ 알리는 날 원본 자료 없음 판단 = 이번 이전 값(값 없음) 기간에 한 번이라도 원본 자료 없음으로 가려진 항목(LA/롱비치는 행 질의가 4번 다
         400인 날이 약 24% — 며칠 이어 못 가려도) · 기록 logistics.json gap_seen {"블록:항목": since}(이번 실행 gap + 지난 실행 블록 gap + since가
         같은 지난 기록 · 새 값을 받거나 since가 바뀌면 지움). 알린 기록 칸(gap_told)이 없는 v1.7 파일에서 처음 넘어오는 실행만: 지난 실행 날(블록
         fetched 중 가장 늦은 날 · 날짜가 아닌 값·오늘보다 늦은 날은 뺌) 이미 기준일을 넘었던 원본 자료 없음은 그 실행 실패 표시에
         있었으니('그 밖 이전 값'·v1.7 실행) 그날 알린 것으로 기록하고 조용히 — 11/05 뒤에 병합돼도 v1.7이 알린 것을 다시 알리지 않음
         (v1.8끼리는 gap_told로만 — 매일 '그 밖 이전 값'으로 알리던 항목이 원본 자료 없음이 되면 그날 까닭과 함께 한 번 · 검토 반영)
      ④ 새 값을 받거나 항목·블록이 없어지거나 since가 바뀌면(새로 못 받기 시작) 기록을 지움 — 다시 기준일을 넘으면 한 번 더 알림.
         원본 자료 없음이 아닌 이전 값·값 없음은 v1.7대로 매일 알림(이미 알린 항목과 섞이면 '그 밖 이전 값: …' · '이미 알린 … n곳 뺌')
      ⑤ 공공데이터포털 다시 받기 차례(LOGI_ATTEMPT 2·3 — PortWatch를 판단하지 않음)는 기록을 그대로 넘김 · 화면·상태 줄은 그대로
         (실패 표시를 이제 파일 저장 전에 셈 — 기록을 함께 저장, 로그 순서는 그대로)
v1.7: (대표 지시 2026-11-02 '점검 이상 확인해줘') PortWatch 항만·거점 9곳이 10/28부터 계속 이전 값(11/05에 7일 기준을 넘어 매일 빨간 X 예정) —
      원인: 항만 일별 표(Daily_Ports_Data)가 10/28 21:35 UTC에 다시 만들어지며 9곳이 빠짐. 11/02 GitHub 서버 시험(색인 칸 portid만으로 건수 —
      34번 모두 0.2초 안에 받음): 부산 port1065·홍콩 port474·앤트워프 port57·싱가포르 port1201·닝보 port824·포트클랑 port960·함부르크 port446·
      상하이 양산 port2027 = 0건, LA/롱비치 port664 = 1,716건이지만 2025년부터 0건, 나머지 항만 2,853건 · 해협 2,855건(2019-01-01~2026-10-23).
      이 항만들은 행 질의가 받혀도 0행이라 v1.6이 '빈 응답(서버 오류)'으로 보고 실행마다 다시 받기 시간(약 180~240초)을 거의 다 씀 →
      ① 행 질의 전에 같은 층에 portid 조건만으로 건수를 먼저 물음(pw_count · returnCountOnly · (층, portid)마다 실행에 한 번 — PW_COUNT ·
         pw_get을 거쳐 시간 한도·PW_FLOOR·연결 안 됨·요청 제한·요청 수 규칙 그대로 · 건수 질의가 오류·시간 초과·모양 다름이면 그 항목은 v1.6대로
         행 질의 — 건수는 한 실행 PW_CNT_TRIES번까지 물음 · 한 실행에 건수를 PW_CNT_STOP번 못 받고 하나도 못 받았으면 그 실행은 건수 없이)
      ② 0건이면 행 질의 없이, 건수는 있는데 행 질의가 오류 없이 60행 미만이면 'PortWatch 원본에 자료 없음'(PwGap) — 그 실행에서 다시 묻지 않음
         (PW_GAP · 다시 받기 시간은 서버 오류 항목에) · 이전 값·stale_since·값 없음(failed_since) 규칙 그대로. 건수를 모르면 v1.6처럼
         60행 미만 = 빈 응답(PwBusy · 다시 받기)
      ③ 로그(12:23 점검이 '실패'·[WARN] 줄로 알림): 이전 값이 기준일(7일) 안이면 블록 기록 때 한 번 '이번 실행 못 받음 — PortWatch 원본에 이 항만
         자료 없음(port…) · 이전 값(m-d 받은 값)', 기준일을 넘었거나 이전 값이 없으면 '실패 — …' · 다시 받기 뒤 '  PortWatch 원본에 자료 없음 n곳: …' ·
         기준일을 넘은 '오래된 이전 값' 실패 표시에 까닭('PortWatch 원본에 자료 없음: 홍콩·…' — 블록 gap 목록, 이번 실행 기준 · 그 밖에 기준일을
         넘은 항목은 ' · 그 밖 이전 값: 로테르담' · 이전 값이 아예 없는 블록의 '값 없음' 줄에도 — PW_BLK_GAP) · 블록 항목이 모두
         이전 값이고 모두 7일 안(서버 오류·자료 없음)이면 v1.6처럼 '이번 실행 모두 못 받음' · 행 질의가 오류 없이 답한 자료 없음(LA/롱비치 —
         PW_GAP_ROW)만 층 '모두 못 받음'([WARN] · PW_ALLBAD)에서 받은 것으로 셈(건수 0건은 행 질의를 안 해 받은 것으로 안 셈 — 행 질의가 모두
         막히면 v1.6처럼 첫날 [WARN] · 그 판단의 질의 수는 행 질의만 — 건수 질의는 뺌 PW_NCNT_L) · 다시 받기 머리 줄이 없으면 자료 없음 줄 앞에
         '[PortWatch 원본에 자료 없음]'(앞 자료 머리 밑에 붙지 않게)
      ④ 더하는 항만(상하이 port1188 + 양산 port2027 · 선전 옌톈 + 서커우)은 한쪽만 원본에 없으면 나머지 항만만으로(항목 partial: ["port2027"] ·
         로그 '  상하이: port2027 PortWatch 원본에 자료 없음 — 나머지 항만(port1188)만 씀') · 모두 없으면 자료 없음 · 한쪽이 서버 오류면 v1.6처럼
         다시 받기 · 원본에 다시 생기면 다음 실행부터 원래대로 더함(항목을 새로 만들어 partial 없음)
v1.6: (대표 지시 2026-10-29 '1번부터 진행') IMF PortWatch가 10/28부터 질의를 자주 거절 — 10/29 아침 20곳 중 14곳 실패(400 'Cannot
      perform query'·'Invalid URL'·빈 응답(0행)·가끔 504). 브랜치 시험(10/29 GitHub 서버 · 질의 105번): 질의마다 약 60~70% 실패, 질의 모양
      (정렬 빼기·날짜 조건·최근 70일·건수만)을 바꿔도 같음, 같은 질의를 다시 하면 20~40% 받음(서버 쪽 문제 · 질의마다 거의 따로 실패) →
      ① 서버 오류(오류 응답·빈 응답·60행 미만·5xx·읽기 시간 초과·응답 중 끊김 — PwBusy)는 연결 안 됨과 나눔: 연결 안 됨(연결 거부·연결 시간
         초과·주소 못 찾음·프록시·TLS — pw_down)만 5초 뒤 한 번 더 해 보고 그 실행의 남은 PortWatch를 건너뜀(PW_DOWN) — 전에는 느린 질의의
         504·읽기 시간 초과도 '연결 안 됨'으로 봐 남은 항목을 다 건너뛸 수 있었음 · 요청 제한(HTTP 403·429, 오류 응답 429 — PwStop)이면 그 실행은
         그만, 오류 응답 403·498·499(그 층에 권한·토큰 필요)는 그 층(해협·항만 표)만 그만 · 이번 실행 시간을 다 써 못 물은 것도 PwBusy
      ② 처음 한 번씩 받은 뒤(자리 그대로 · 남은 시간이 PW_RESERVE초 밑이면 남은 항목은 묻지 않고 넘김 — 느린 504가 이어져도 뒤 자료(정시율·
         물동량·부산 선박)를 v1.5처럼 지킴), 못 받은 항목은 다른 자료를 다 받고 실행 끝에 남은 시간 동안 다시(항목마다 한 실행 최대
         PW_TRIES번 · 값 없음 → 오래 이전 값인 것부터 · 같은 항목은 PW_GAP_SAME초 간격 · 지난번만큼 걸리면 못 끝낼 항목은 그만 · 8분 제한에서
         PW_MIN_LEFT초는 남김) — 블록 기록은 다시 받은 뒤에(이전 값·stale_since·값 없음 규칙 그대로 · 7일 넘으면 실패 표시도 그대로 ·
         상태 줄은 자료 순서로 정렬해 v1.5와 같은 순서)
      ③ 받은 질의는 이번 실행에서 다시 묻지 않음(PW_ROWS — 더하는 항만 상하이+양산·옌톈+서커우의 받은 쪽, 제벨알리 항만 = 두바이 거점은
         한 번만 · 다시 받기에서도 같은 질의는 앞 항목만 묻고 결과를 나눔)
      ④ 로그(12:23 점검이 '실패'·[WARN] 줄로 알림): 처음에 못 받은 줄은 '… — 실행 끝에 다시', 끝 요약 '  PortWatch 다시 받기: 받음 n곳 ·
         못 받음 n곳 · 요청 n번 · n초', 끝까지 못 받았어도 서버 오류이고 이전 값이 기준일(7일) 안이면 '이번 실행 못 받음 — … · 이전 값(m-d 받은
         값)'(블록 전부면 '이번 실행 모두 못 받음') — 알릴 일은 기준일을 넘은 '오래된 이전 값' 실패 표시가 맡음. 값 없음·4xx·연결 안 됨·요청 제한·
         기준일 넘음은 v1.5처럼 '실패'·[WARN] · '수집 결과' 줄의 '일부 항목 실패 n'은 '일부 항목 이전 값 n · 일부 항목 값 없음 n'으로 ·
         한 실행 질의를 10번 넘게 해 하나도 못 받거나 한 층(해협·항만 표)만 25번 넘게 0건이면(질의·주소가 바뀌었을 수 있음)
         '[WARN] PortWatch 해협(또는 항만·거점) 질의 n번 모두 못 받음' + 그 층은 조용히 쓰지 않음
      ⑤ 받아 둔 같은 질의가 있는 항목(제벨알리 = 두바이)은 시간 한도·다시 받기 순서와 상관없이 요청 없이 값을 만듦(pw_cached)
v1.5: (대표 지시 2026-10-23) 관세청 물동량 이상값 [WARN]은 처음 본 날과 그다음 날만 — 블록(mode)마다 odd_seen [나라, 달, 항목, 값, 처음 본 날]을
      이어 적고, 처음 본 날이 어제보다 전이면 [WARN] 없이 '(이전 실행부터)' 줄만(12:23 점검이 [WARN] 줄로 매일 알리던 것 · 26.09 미국 항공 수출
      773만 톤). 오후 수동 실행·다시 받기 작업에서 처음 봐도 다음 날 아침 정기 실행이 한 번 더 [WARN] — 점검이 놓치지 않게. 값이 바뀌면 새 값 ·
      v1.4 파일(odd_seen 없음)의 odd는 이미 알린 것으로. 화면 '출처 값 확인 필요'·전체·비교에서 빼기는 그대로
v1.4: (대표 승인 2026-10-21) 주석 문구 정리 — 적출 거점 설명을 '주요 거점'으로(동작 같음)
v1.3: (대표 지시 2026-10-20 '보완안 1·2·3 모두') 공공데이터포털(www.data.go.kr·apis.data.go.kr — 국가정보자원관리원 27.101.x)이 일부 GitHub
      서버(IP)에서만 연결이 안 됨(10/20 시험: 서버 7대 중 2대 — 미국 워싱턴주·멕시코, 해수부 홈페이지도 같이 막힘 · 같은 실행 안에서 다시 해도
      IP가 같아 소용없음) → ① 시작할 때 두 주소에 연결만 먼저 시험(6초 × 2번)해 막힌 서버면 그 주소의 자료는 기다리지 않고 바로 이전 값
      (2~3분 허비하던 것을) ② 연결 오류로 못 받은 공공데이터포털 자료(관세청 운송비용 3 · 물동량 2 · 부산 입항 선박)는 update.yml이 새 서버에서
      그 자료만 다시 받음(LOGI_ATTEMPT 2·3 — 최대 2번 더, GITHUB_OUTPUT retry_keys·conn_tries로 넘김 · 다른 자료는 1차 값 그대로) ③ 다시 받을
      차례가 남아 있으면 그 자료의 기준일 경고와 '절반 이상' 셈은 다시 받기가 끝난 차례가 합친 상태로 셈(이 서버가 연결 시험에서 막혀 못 받은
      관세청 파일은 '절반 이상'에서 뺌 — 연결 알림이 따로 · 5xx·요청 중 오류는 셈) ④ 마지막 차례까지 못 받으면 dgk_conn.since(서버를 다 바꿔도
      못 받은 첫날)를 남기고, 이틀째(since 다음 날)부터 실패 표시 '공공데이터포털 연결 안 됨 n일째 — GitHub 서버 n대 모두 막힘'(모든 차례에서
      못 받은 자료의 주소가 연결 시험에서 막혔을 때 · 아니면 '공공데이터포털 연결 오류 n일째 — 연결 오류·서버 오류(5xx)·시간 초과 … 포털 쪽 문제일
      수 있음') · 받으면 since를 지움 · 12:23 점검이 로그의 [WARN]·'실패' 줄로 알리므로 다시 받기가 남았거나 막힌 첫날에는 연결 오류 줄을 그 낱말·
      오류 원문(…Error) 없이 갈래만 씀(NET_QUIET · net_why) ⑤ 실행마다 GitHub 서버 IP 앞 두 자리·
      지역(ipinfo.io · 안 되면 api.ipify.org)을 로그와 dgk_conn.tries에 남김(공공데이터포털 문의용) · LOGI_TEST_BLOCK(브랜치 수동 실행 test_block —
      막힌 서버로 가정할 차례, main에서는 무시)은 시험용 · 인증키가 없으면 연결 시험보다 먼저 알림(서버 막힘으로 잘못 알리지 않게)
v1.2: (대표 지시 2026-10-17 '적출국별 부산향 · 에어는 인천 · 수입 수출 정보·추이 모두' + 공공데이터포털 인증키 등록) 공공데이터포털 오픈 API 3개 추가
      (인증키 GitHub Secrets DATA_GO_KR_API_KEY · 자동승인 · 이용허락 제한 없음 · 요청 주소에 키가 들어가 오류 글에서는 자르기 전에 가림):
      ⑤ 관세청 국가별 입항(수입 I)·출항(수출 E) 물동량(15151805·15151809, 월간 — 매월 15일께 전달까지, 적재화물목록 기준) 최근 36달 —
         바닷길 = 부산(신항 '부산신항' + 북항 '부산항' + '감천항' — 관세청 항구 이름) 컨테이너(TEU, 빈 컨테이너 제외)·톤, 항공 = 인천국제공항 톤·
         B/L 건수(특송·전자상거래 소포 포함). 인천항·평택항 등 다른 항구는 뺌. 나라 = 선적지(수입)·목적지(수출) — VOL_GROUPS 19곳(거점국 9 +
         원산지·생산국 10) + 최근 12달 많은 나라 12곳(한국·기타국은 합계에만). 출항 화물 구분은 E = 수출, R = 환적(10/17 GitHub 서버 시험 —
         포털 명세의 'R : 수출'은 틀림, T는 오류 99). 이상값(앞 12달 가운데값의 20배 넘고 그 달 전체의 2% 넘게 큼 — 26.09 인천공항→미국
         항공 773만 톤 같은 출처 입력 오류)은 저장은 그대로, odd 목록·total_clean(뺀 합)으로 화면이 전체·몫에서 뺌 · 전년 같은 달 대비는
         yoy(두 달 중 한 달이라도 이상값인 나라를 두 달 모두에서 뺀 합 — 같은 나라끼리). 항구 이름이 바뀌면(앞 12달에 있던 항구가 마지막
         달에 없음 — 비슷한 새 이름 후보를 오류 글에) 실패로 봐 이전 값 · 행 수가 totalCount보다 적어도 실패
      ⑥ 해양수산부 선박입출항(PORT-MIS 15006353, 부산 020 · 날짜 조건 = 입항일 · 쪽당 50건) — 부산 입항 컨테이너선(배 종류 이름 '컨테이너'
         또는 코드 41) 하루 척수·직전 출항지 나라·체류시간(입항→출항, 96시간 넘으면 96). 매일 어제까지 최근 7일을 다시 받고(늦게 들어오는
         신고 · 읽은 마지막 날이 사흘 넘게 앞이거나 컨테이너선 0척이면 실패 → 이전 값), 2025-10-01부터(보관 400일) 빈 날을 실행마다 약 90초
         거슬러 채움 — 1년 전 같은 때 먼저 · 묶음 크기는 남은 시간에 맞춤(처음 3일, 잰 속도로 7일까지 · 쪽 사이에서도 멈춤) · 연결 오류면
         멈추고, 다른 오류(XML·결과 코드·건수)는 그 묶음을 하루씩 다시 받아 문제 있는 날만 비움(XML에 못 쓰는 제어 글자는 지우고 읽음) ·
         결과 코드 03(자료 없음)은 첫 쪽만 0척, 둘째 쪽부터면 오류. 0척 묶음은 60일 앞도 0척이고 두 실행 연달아 같을 때만(그사이 더 앞
         날이 들어오지 않았을 때만) 보관 경계(no_data_before)로 확정
      공공데이터포털이 한 기관(관세청 1220000 · 해수부 1192000)에서 연결 안 되면 그 실행의 같은 기관 자료만 건너뜀(이전 값). 인증키 오류
      (등록 안 됨·기한 만료 등)는 일시 오류가 아니라 바로 실패 표시 · 키가 단계에 안 넘어오면 'GitHub Secrets·update.yml 확인' 알림.
      한 실행 '절반 이상' 실패 기준은 기존 자료 8개로만(공공데이터포털이 끊기면 파일 3개 + API 3개가 함께 실패해 매번 울리지 않게 —
      알림 글에는 API 자료를 따로 적음) — 새 자료는 기준일(관세청 월간 10일 · 선박 5일)로만 경고
v1.1:(대표 지시 2026-10-16 '부산발이 아니라 적출국별 부산향 · 1번부터 · 적출국은 홍콩, 로테르담, 두바이, 벨기에 외에 글로벌 주요
      물류 거점 순') 적출 거점 12곳 하루 입항(hubs, IMF PortWatch) 추가 — 홍콩·로테르담·두바이(제벨알리)·앤트워프(벨기에) 다음에
      세계 컨테이너 물동량 1~5위 상하이·싱가포르·닝보·선전·칭다오, 그 밖은 지역 대표 LA/롱비치(미국 서안)·포트클랑(동남아)·
      함부르크(독일). 상하이는 양산항을, 선전은 옌톈·서커우를 더함(PortWatch는 항만별 — 같은 날 값의 합, 모두 값이 있는 날만).
      화면은 더보기 › 물류 '수입' 묶음의 '적출 거점 → 부산' 카드(build_dashboard v33.5). PortWatch 연결이 안 되면 해협·항만·거점 모두 그 실행은
      기다리지 않고 이전 값(한 블록에서만 끊던 것을 실행 전체로 — 거점 12곳이 늘어 8분 제한을 다 쓰지 않게). 한 실행 실패 표시 기준은
      그대로 4개(자료 7개 중 '절반 넘게' → 8개 중 '절반 이상')
v1: (대표 지시 2026-10-16 '만들어줘') 지정학 리스크(2026-02-28 미국·이스라엘의 이란 공격 이후 호르무즈 봉쇄, 홍해·수에즈 우회)에 따른
    물류비·운송기간 추이를 한국향·중동 기준으로 모아 docs/logistics.json에 저장 — 화면은 더보기 › 물류(build_dashboard v33.4).
    ① 관세청 수출입 운송비용(월간, 공공데이터포털 파일 3개 — 인증키 없이 내려받기, 공공누리 1유형): 해상 수입·수출(40ft 1개당 천원 —
       미국 서부·동부·EU·중국·일본·베트남), 항공 수입(kg당 원 — 미국·EU·중국·일본·베트남). 수입 = FOB 조건 수입신고의 운임(할증료 포함) —
       한국으로 들어오는 화물의 실제 운임. 중동은 보도자료에만 있고 파일에는 없음. 지난 달 값은 다음 해 2월까지 고쳐질 수 있어 매번 파일 전체로 바꿈.
       공공데이터포털이 GitHub 서버에서 가끔 연결되지 않아(10/16 시험 실행) 연결 오류면 다른 자료를 다 받은 뒤 한 번 더 받음
    ② KCCI(한국해양진흥공사 컨테이너선운임지수, 매주 월 14시): 부산발 13개 항로 + 종합(항로는 40ft당 달러) — 중동·북유럽·지중해 등.
       첫 실행에 2022-11부터 시계열을 받아 두고 매일 최근 10주를 다시 받아 합침(이용허락 제한 없음)
    ③ IMF PortWatch(무료 API, 주 1회 갱신 · 약 1주 늦음): 해협 하루 통과 척수(전체·컨테이너선) — 호르무즈·바브엘만데브·수에즈·희망봉,
       항만 하루 입항 — 부산·제벨알리·코르파칸·푸자이라(항만 표는 portid로 찾음 — 이름으로는 너무 느려 서버가 거절).
       주별 평균 + 전쟁 전(2026-01-01~02-27) 평균. 배 위치 신호(AIS) 기준이라 신호를 끈 배는 빠짐(호르무즈는 실제보다 적게 잡힘).
       출처 'IMF PortWatch'
    ④ Sea-Intelligence 전 세계 정시율(월간 보도자료 GLP): 정시 도착 비율(%)·늦은 배 평균 지연(일) — 본문의
       'In <달> <연도>, … to <값>%' 문장에서 숫자만 읽음(제목 숫자는 안 씀 — '65%-68%' 같은 범위가 있음). 새 기사만 받고 최근 25달 보관
    못 받은 자료는 이전 값을 이어 쓰고 stale_since(마지막 정상 수집일) 표시 · 최상위 status(ok·kept·failed).
    한 실행 최대 8분(출처가 멈춰도 대시보드 갱신이 끝나게 — 넘으면 남은 자료는 이전 값).
    한 실행에서 절반 넘게(v1.1부터 절반 이상) 실패하거나, 한 자료(·해협·항만 항목)라도 기준일(월간 자료 10일 · KCCI 5일 · PortWatch 7일) 넘게
    이전 값이거나 값 없음(처음 실패한 날 = failed_since)이면 실패 표시(soft_fail.txt → 낮 점검 알림).
    정시율은 가장 최근 달이 125일 넘게 그대로면 실패로 봄(이전 값 → 기준일 경고). 형식이 달라 못 읽은 기사는 읽는 규칙 판(GLP_PARSER)이
    바뀌면 다시 읽음. 이전 파일이 손상돼 있어도(목록·글자·빠진 칸) 그 부분만 버리고 새로 받음
출력: docs/logistics.json
§29-D: 출처가 준 값만 저장(추정값·임의 값 없음)
"""

import csv
import datetime
import html as htmlmod
import io
import json
import os
import re
import socket
import time
import xml.etree.ElementTree as ET
from urllib.parse import quote, quote_plus, urlsplit

import requests
import urllib3

SCRIPT = "logistics_fetch"
OUT = "docs/logistics.json"
KST = datetime.timezone(datetime.timedelta(hours=9))
UA = {"User-Agent": "Mozilla/5.0 (market-monitor logistics)"}   # v1.12 일반 이름 — 저장소 주소·이름은 넣지 않음(대표 지시 11-23)
TIMEOUT = (15, 40)             # (연결, 읽기) 초 — 연결이 안 되는 곳은 빨리 포기
RUN_LIMIT = 8 * 60             # 한 실행 최대 8분 — 넘으면 남은 요청은 바로 실패(이전 값 유지), 대시보드 갱신 작업(20분 제한)은 계속
T_END = float("inf")           # main()이 시작할 때 정함
PW_DOWN = ""                   # 이번 실행에서 PortWatch를 그만 물을 사유('제벨알리에서 연결 안 됨' — v1.6부터 '홍콩에서 요청 제한·권한 오류'도) —
                               # 남은 해협·항만·거점은 기다리지 않음(main이 비움)
PW_TRIES = 4                   # v1.6 PortWatch 항목마다 한 실행 최대 시도(처음 1번 + 실행 끝에 다시 3번까지 — 남은 시간 안에서)
PW_MIN_LEFT = 20               # v1.6 이번 실행에 남은 시간이 이보다 적으면 PortWatch 다시 받기를 시작하지 않음(초)
PW_GAP_SAME = 10               # v1.6 같은 항목을 다시 물을 때 앞 요청 시작부터 최소 간격(초) — 남은 항목이 적을 때 잇달아 보내지 않게
PW_RESERVE = 240               # v1.6 처음 받기에서 남은 시간이 이보다 적으면 남은 항목은 묻지 않고 실행 끝으로 — 뒤 자료(정시율·물동량·
                               # 부산 선박 · 10/29 약 40초 + 부산 지난 날 채우기 90초)를 위해(느린 504·읽기 시간 초과가 이어져도 v1.5처럼 뒤 자료를 지킴) ·
                               # v1.13 150 → 240: 부산 최근 7일이 해수부 서버의 끊김을 다시 요청하며 약 1~3분(12/28 브랜치 실측 약 200초)
PW_ROWS = {}                   # v1.6 이번 실행에서 받은 PortWatch 질의(층, 조건) → 일별 행 — 더하는 항만은 받은 쪽을 다시 묻지 않음(main이 비움)
PW_KINDS = ("choke", "ports", "hubs")   # v1.6 PortWatch 블록(해협·항만·적출 거점)
PW_NREQ = [0]                  # v1.6 이번 실행에서 PortWatch에 보낸 요청 수(로그 요약 — main이 비움)
PW_FLOOR = [0]                 # v1.6 처음 받기 동안 PW_RESERVE — 질의마다(더하는 항만은 두 번) 남은 시간이 이보다 적으면 묻지 않고 실행 끝으로
PW_LAYER_STOP = {}             # v1.6 층(Daily_Chokepoints_Data·Daily_Ports_Data) → 권한·토큰 오류(403·498·499 오류 응답) 사유 — 그 층만 그만(main이 비움)
PW_ALLBAD = set()              # v1.6 질의를 하나도 못 받은 층 — 실행 전체 10번 넘게 0건이면 모든 층, 한 층만 PW_ALLBAD_N번 넘게 0건이면 그 층 —
                               # 질의·주소가 바뀌었을 수 있어 조용히 쓰지 않음([WARN] · main이 비움)
PW_ALLBAD_N = 25               # v1.6 한 층만 볼 때 기준 — 약 70~80% 실패에서 25번 연속 실패는 0.1% 안팎(해협 층은 한 실행 최대 16번이라 실행 전체 기준으로만)
PW_NREQ_L = {}                 # v1.6 층별 보낸 요청 수(main이 비움)
PW_LAYER_KO = {"Daily_Chokepoints_Data": "해협", "Daily_Ports_Data": "항만·거점"}
PW_SRC = {}                    # v1.14 층 → 원본 마지막 갱신 시각(UTC · 레이어 정보 editingInfo.dataLastEditDate — 못 읽으면 없음 · main이 비움)
PW_QAT = {}                    # v1.14 (층, 질의 조건) → 이번 실행에서 그 값 질의를 받은 시각(UTC — 항목 got · main이 비움)
PW_FRESH_N = [0]               # v1.14 이번 실행에서 값 질의 없이 둔 항목 수(받아 둔 값이 최신 · 원본 갱신 멈춤 — main이 비움)
PW_FREEZE = {}                 # v1.14 블록 → {항목 이름: 최신 날짜} 원본 갱신 멈춤으로 이전 값 표시한 항목(pw_block이 항목 freeze 칸에 — '오래된 이전 값' 알림의 까닭 · main이 비움)
PW_PREV = [{}]                 # v1.14 이전 파일(main이 둠) — 다시 물어 받은 값이 받아 둔 값과 같은 옛 날짜면 원본 갱신 멈춤(pw_frozen)
PW_CNT_OFF = [""]              # v1.14 받아 둔 값 확인용 건수 질의를 그 실행에서 그만둔 까닭(연결 안 됨·요청 제한 — 갱신 시각만으로 · main이 비움)
PW_SRC_DAYS = 10               # v1.14 층 원본(레이어 정보 갱신 시각)이 이 일수 넘게 그대로면 원본 갱신 멈춤(이전 값 표시 — 평소 주 1회 · 한 번 3일 넘게 늦으면 · 층 단위라
                               # 해협·항만이 같은 날 · 한 항만만 멈춘 것은 멈춤이 아님 — v1.13처럼 30일 넘으면 '실패')
PW_OLD_DAYS = 30               # v1.14 받은 값의 최신 날짜가 이 일수 넘게 지나면 못 씀(pw_item PwOld — v1.13 '한 달 넘게 새 값 없음' 그대로)
PW_CACHE_SEC = 3600            # v1.14 받은 시각이 원본 갱신 시각보다 이만큼 뒤여야 '그 갱신을 받은 값'(레이어 정보·응답 캐시 max-age 3600 · 임시 시험 151차)
PW_SIG_V = 1                   # v1.14 질의 꼴 판(pw_item·weekly 계산을 바꾸면 올림 — 받아 둔 값을 다시 물음)
PW_DUR = {}                    # v1.6 질의(층, 조건) → 이번 실행에서 마지막으로 걸린 초 — 다시 받기에서 남은 시간에 못 끝낼 질의는 그만(main이 비움)
PW_COUNT = {}                  # v1.7 (층, portid) → 원본 전체 일별 값 건수(portid 조건만 · 색인 칸이라 0.2초) — 받은 건수만, 실행에 한 번(main이 비움)
PW_CNT_BAD = {}                # v1.7 (층, portid) → 이번 실행에 건수 질의가 오류·시간 초과·모양 다름이었던 수(PW_CNT_TRIES번이면 더 묻지 않음 · main이 비움)
PW_CNT_TRIES = 2               # v1.7 건수 질의를 한 실행에 (층, portid)마다 최대 몇 번 — 못 받으면 v1.6대로 행 질의만
PW_CNT_STOP = 3                # v1.7 한 실행에 건수 질의를 이 수만큼 못 받고 하나도 못 받았으면 그 실행은 건수 없이(v1.6대로) —
                               # 건수 질의도 행 질의처럼 느리게(약 13초) 막히면 항목마다 시간만 씀(11/02엔 34번 모두 0.2초)
PW_CNT_RUN = [0, 0]            # v1.7 이번 실행 건수 질의 [받음, 못 받음](main이 비움)
PW_GAP = {}                    # v1.7 질의(층, 조건) → 'PortWatch 원본에 자료 없음' 사유 — 이번 실행에서 다시 묻지 않음(main이 비움)
PW_NCNT_L = {}                 # v1.7 층별 건수 질의 수(PW_NREQ_L에 들어 있음 — 층 '모두 못 받음' 판단은 행 질의 수로만 · main이 비움)
PW_GAP_ROW = set()             # v1.7 행 질의가 오류 없이 60행 미만으로 답해 '원본에 자료 없음'이 된 층 — 층 '모두 못 받음' 판단에서 받은 답
                               # (건수 0건 답은 행 질의를 안 했으니 빼고 · main이 비움)
PW_BLK_GAP = {}                # v1.7 이전 값도 없이 블록째 못 받은 PortWatch 블록 → 원본에 자료 없는 항목 이름 — '값 없음' 실패 표시의 까닭(main이 비움)
PW_TOLD = {}                   # v1.8 (블록, 항목 id) → (알린 날, 이전 값·값 없음이 시작된 날) — 지난 실행까지 이미 알린 항목(logistics.json
                               # gap_told와 since가 같음 · v1.9 까닭과 상관없이 · 기록 표시 없는 옛 파일이면 지난 실행이 이미 알린 것도 —
                               # pw_told_prev) · 이번 실행 항목 줄을 '실패'·[WARN] 없이(main이 채움 · pw_told로 읽음)
TOLD_ALL = "told_all"          # v1.9 logistics.json 기록 표시 — true면 gap_told가 까닭과 상관없이 알린 PortWatch 항목을 모두 담음(기록으로만 판단)
DGK_DOWN = {}                  # v1.2 이번 실행에서 연결이 안 된 오픈 API 기관(주소의 기관 번호 1220000 관세청·1192000 해수부) → 처음 실패한 자료 —
                               # 같은 기관의 남은 자료는 기다리지 않음(기관이 다르면 계속 물음 · main이 비움)
DGK_AUTH = []                  # v1.2 인증키 오류가 난 자료 — 실행 끝에 바로 실패 표시(main이 비움)
DGK_NOKEY = False              # v1.2 인증키가 이 단계에 안 넘어옴(GitHub Secrets·update.yml env) — 따로 알림(main이 비움)
WAR_START = "2026-02-28"                       # 전쟁 시작(미국·이스라엘의 이란 공격) — '전쟁 전' 비교 기준
BASE_FROM, BASE_TO = "2026-01-01", "2026-02-27"   # 해협·항만 '전쟁 전 평균' 기간(일별 값 평균)
STALE_ALERT = {"kcs_sea_import": 10, "kcs_sea_export": 10, "kcs_air_import": 10,   # 이 일수 넘게 이전 값이면 실패 표시 —
               "glp": 10, "kcci": 5, "choke": 7, "ports": 7, "hubs": 7,             # 월간 자료는 열흘, 주간 자료는 5~7일
               "vol_in": 10, "vol_out": 10, "busan_calls": 5}                       # v1.2 관세청 물동량(월간) · 부산 입항 선박(매일)

# ① 관세청 수출입 운송비용 — 공공데이터포털 파일 데이터(월간)
KCS = [  # (블록 키, 데이터 번호, 이름, 단위)
    ("kcs_sea_import", "15116806", "관세청 해상 수입", "천원/40ft"),
    ("kcs_sea_export", "15116850", "관세청 해상 수출", "천원/40ft"),
    ("kcs_air_import", "15116807", "관세청 항공 수입", "원/kg"),
]
KCS_PAGE = "https://www.data.go.kr/data/{}/fileData.do"
KCS_DOWN = "https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId={}&fileDetailSn=1&insertDataPrcus=N"
KCS_API_DOC = "https://infuser.odcloud.kr/oas/docs"   # v1.11 공식 오픈 API(파일데이터 자동변환) 명세 — 키 없이 읽힘 · namespace = {데이터 번호}/v1
KCS_API = "https://api.odcloud.kr/api{}"               # v1.11 명세의 경로(/{번호}/v1/uddi:…) — 인증키(serviceKey) 필요 · 데이터마다 공공데이터포털 활용신청

LABELS = {**{k: n for k, _, n, _ in KCS}, "kcci": "KCCI 부산발 운임", "choke": "해협 통과", "ports": "항만 입항",
          "hubs": "적출 거점 입항", "glp": "전 세계 정시율",
          "vol_in": "관세청 국가별 수입 물동량", "vol_out": "관세청 국가별 수출 물동량", "busan_calls": "부산 입항 선박"}   # 블록 키 → 이름(저장 순서)
DGK_BLOCKS = ("vol_in", "vol_out", "busan_calls")   # v1.2 공공데이터포털 오픈 API 자료 — 한 실행 '절반 이상' 실패 기준에서 뺌(기준일로만 경고)
DGK_ALL = tuple(k for k, *_ in KCS) + DGK_BLOCKS    # v1.3 공공데이터포털 자료 전부(파일 3 + API 3) — 연결 오류면 새 서버에서 다시 받는 대상
ONCE_KEYS = tuple(k for k, *_ in KCS) + ("vol_in", "vol_out")   # v1.10 관세청 자료(운송비용 파일 3 · 국가별 물동량 2) — 오래된 이전 값·값 없음은 한 기간에 한 번만 알림
TOLD_CUSTOMS = "told_customs"  # v1.10 logistics.json 기록 표시 — true면 gap_told에 알린 관세청 자료가 모두 담김(없는 옛 파일이면 지난 실행 날 이미 기준일을 넘은 것은 알린 것으로)
ONCE_TOLD = {}                 # v1.10 관세청 자료 블록 → (알린 날, since) — 지난 실행까지 이미 알린 것(main이 채움 · run_block이 항목 줄을 조용히)
ONCE_WARNED = set()            # v1.10 이번 실행에 '[WARN] … 실패' 줄을 실제로 쓴 관세청 자료(값 없음 기록은 알린 날만 — 조용한 연결 오류 날은 기록 안 함 · main이 비움)
DGK_HOSTS = ("www.data.go.kr", "apis.data.go.kr")   # v1.3 시작할 때 연결만 시험하는 주소(파일 · 오픈 API)
DGK_BLOCKED = {}               # v1.3 이번 서버에서 연결 시험에 실패한 주소 → 사유(그 주소의 자료는 기다리지 않고 바로 NetError · main이 비움)
NETFAIL = []                   # v1.3 이번 실행에서 연결 오류(NetError)로 못 받은 공공데이터포털 자료 키 — 새 서버에서 다시 받을 대상(main이 비움)
RUNNER = ""                    # v1.3 이 GitHub 서버의 IP 앞 두 자리·지역(ipinfo.io) — 로그·dgk_conn.tries
NET_QUIET = ""                 # v1.3 공공데이터포털 연결 오류 줄을 [WARN] 없이 쓸 때의 사유(다시 받기가 남음·막힌 첫날) — 12:23 점검이 로그의
                               # [WARN]·'실패' 줄로 알리므로, 알릴 때가 아니면 그 낱말을 쓰지 않음(main이 정함)

# ② KCCI — 해양진흥공사 해양정보서비스
KCCI_CUR = "https://www.kobc.or.kr/ebz/shippinginfo/kcci/gridList.do?mId=0304000000"
KCCI_TS = "https://www.kobc.or.kr/ebz/shippinginfo/timeseries/gridList.do?mId=0304000000"
KCCI_FROM = "2022-11-01"       # 공식 발표 시작(2022-11-07) 전부터 요청
KCCI_REFRESH_DAYS = 70         # 매일 최근 10주를 다시 받아 합침(고쳐진 값 반영)
KCCI_NAMES = {"KCCI": "종합", "KUWI": "미주 서안", "KUEI": "미주 동안", "KNEI": "북유럽", "KMDI": "지중해",
              "KMEI": "중동", "KAUI": "호주", "KLEI": "남미 동안", "KLWI": "남미 서안", "KSAI": "남아프리카",
              "KWAI": "서아프리카", "KCI": "중국", "KJI": "일본", "KSEI": "동남아"}

# ③ IMF PortWatch — ArcGIS FeatureServer(무료, 키 없음)
PW = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/{}/FeatureServer/0/query"
PW_INFO = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/{}/FeatureServer/0"   # v1.14 레이어 정보(원본 갱신 시각 — 분당 한도에 걸리지 않음)
PW_FROM_YEAR = 2025            # 주별 값은 2025년부터(작년 같은 때와 비교)
CHOKE = [("chokepoint6", "호르무즈 해협"), ("chokepoint4", "바브엘만데브 해협"),
         ("chokepoint1", "수에즈 운하"), ("chokepoint7", "희망봉")]
PORTS = [("Busan", "부산"), ("Jebel Ali", "제벨알리"), ("Khor Fakkan", "코르파칸"), ("Fujairah", "푸자이라")]
# v1.1 적출 거점(한국으로 실어 오는 출발 항만) — 주요 거점 4곳 먼저, 그다음 세계 컨테이너 물동량 1~5위, 그 밖은 지역 대표
HUBS = [("Hong Kong", "홍콩"), ("Rotterdam", "로테르담"), ("Jebel Ali", "두바이"), ("Antwerp", "앤트워프"),
        ("Shanghai", "상하이"), ("Singapore", "싱가포르"), ("Ningbo", "닝보"), ("Shenzhen", "선전"), ("Qingdao", "칭다오"),
        ("Los Angeles-Long Beach", "LA/롱비치"), ("Port Klang", "포트클랑"), ("Hamburg", "함부르크")]
# 이름에 '·'를 쓰지 않음 — 상태 글 '적출 거점 입항(홍콩·상하이)'의 구분자(화면 lgMiss가 '·'로 나눔)
# 항만 일별 표는 portid에만 색인이 있음 — 이름(portname)으로 찾으면 40~55초 걸리다 서버가 거절(10/16 GitHub 서버 시험),
# portid로는 0.1~1초. 번호는 PortWatch 항만 목록(PortWatch_ports_database)에서 확인(10/16 GitHub 서버 시험). 둘 이상이면 같은 날 값을 더함
PORT_IDS = {"Busan": "port1065", "Jebel Ali": "port744", "Khor Fakkan": "port561", "Fujairah": "port362",
            "Hong Kong": "port474", "Rotterdam": "port1114", "Antwerp": "port57",
            "Shanghai": ("port1188", "port2027"),   # 상하이 + 상하이(양산) — 양산 심수항은 PortWatch에 따로
            "Singapore": "port1201", "Ningbo": "port824",
            "Shenzhen": ("port1414", "port1189"),   # 옌톈 + 서커우(선전)
            "Qingdao": "port1069", "Los Angeles-Long Beach": "port664", "Port Klang": "port960", "Hamburg": "port446"}

# ④ Sea-Intelligence 보도자료
GLP_LIST = "https://www.sea-intelligence.com/press-room"
GLP_SITE = "https://www.sea-intelligence.com"
GLP_MAX_FETCH = 30             # 한 실행에 새로 읽는 기사 수 상한
GLP_KEEP = 25                  # 보관하는 달 수(최근 2년)
GLP_PARSER = 2                 # 기사 읽는 규칙 판 — 올리면 '형식 다름'으로 건너뛴 기사를 다시 읽음
GLP_STALE_DAYS = 125           # 가장 최근 달(1일 기준)이 이보다 오래면 새 기사를 못 읽는 것(보통 60~95일) → 이전 값 + 경고 기준일
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december"]

# ⑤·⑥ v1.2 공공데이터포털 오픈 API — 인증키는 GitHub Secrets(DATA_GO_KR_API_KEY) · 응답 XML · 정상 결과 코드 '00'
DGK_KEY_ENV = "DATA_GO_KR_API_KEY"
DGK_AUTH_CODES = {"20", "30", "31", "32", "33"}   # 접근 거부 · 등록 안 된 키 · 활용 기간 만료 · 등록 안 된 IP · 서명 없음
VOL = [  # (블록 키, 데이터 번호, 주소, 화물 구분) — 입항: 선적지 나라(dptrPlcNm) → 한국 항구(arvlPlcNm), 출항은 반대
    ("vol_in", "15151805", "https://apis.data.go.kr/1220000/cntyperetprgtqtyacrs/getCntyPerEtprGtqtyAcrs", "I"),
    ("vol_out", "15151809", "https://apis.data.go.kr/1220000/cntyperportgtqtyacrs/getCntyPerPortGtqtyAcrs", "E"),
]
VOL_MONTHS = 36                # 최근 3년(이번 달 전까지) — 전년 같은 달 비교 + 추이
VOL_MODES = [  # (모드, 운송 구분, 한국 쪽 항구·공항 — 이 이름들의 합, 담는 값)
    ("sea", "10", ("부산신항", "부산항", "감천항"), ("teu", "ton")),
    ("air", "40", ("인천국제공항",), ("ton", "bl")),
]
VOL_GROUPS = [  # 늘 담는 나라(관세청 표기 그대로) — 화면 묶음 순서. 바꾸면 화면도 이 목록을 따름(logistics.json groups)
    ("거점", ["홍콩", "네덜란드", "아랍에미리트 연합", "벨기에", "중국", "싱가포르", "미국", "말레이시아", "독일"]),   # 적출 거점 카드의 나라
    ("원산지·생산국", ["일본", "베트남", "이탈리아", "프랑스", "영국", "스페인", "대만", "태국", "인도네시아", "인도"]),   # 병행수입 원산지·생산국
]
VOL_FIXED = [c for _, cs in VOL_GROUPS for c in cs]
VOL_ODD_X, VOL_ODD_SHARE = 20, 0.02   # 이상값: 앞 12달 가운데값의 20배 넘고 넘친 양이 그 달 전체 가운데값의 2% 넘음
VOL_TOP = 12                   # 그 밖에 최근 12달 많은 나라(바닷길 = TEU, 항공 = 톤)
VOL_SKIP = {"한국", "기타국"}   # 나라 목록에서 뺌(합계에는 들어감)
PM_URL = "https://apis.data.go.kr/1192000/VsslEtrynd5/Info5"   # 해양수산부 선박입출항(PORT-MIS) — sde·ede = 입항일(10/17 시험)
PM_PORT = "020"                # 부산
PM_FROM = "2025-10-01"         # 하루 값을 이 날부터 모음(1년 전 같은 주 비교) — 빈 날은 실행마다 거슬러 채움
PM_RECENT = 7                  # 매일 어제까지 최근 7일을 다시 받음(늦게 들어오는 신고·출항 시각)
PM_BACK_SEC = 90               # 한 실행에서 빈 날을 거슬러 받는 시간 상한(초) — 묶음 하나 걸리는 시간을 미리 셈해 넘지 않게(쪽 사이에서도 멈춤)
PM_STAY_CAP = 96               # 체류시간이 이보다 길면 이 값으로(수리·장기 대기 배가 평균을 흔들지 않게)
PM_MIN_DAY = 40                # 받은 묶음의 입항(모든 배)이 하루 평균 이 값의 절반보다 적으면 응답 이상으로 봄(부산은 하루 약 100척)
PM_KEEP_DAYS = 400             # 하루 값 보관 기간(일) — 1년 전 같은 때 비교 + 여유
PM_TRIES = 6                   # v1.13 빨리 끊긴 요청(연결 끊김이 PM_QUICK초 안)은 쪽마다 이만큼까지 — 해수부 서버가 요청의 약 25~40%를 약 10초 뒤 응답 없이 끊음
PM_QUICK = 20                  #       (12/23~ · 임시 시험 148~150차 — 요청 모양·간격과 상관없음 · 6번 모두 끊길 확률 약 0.5%) · 시간 초과·5xx·느린 끊김은 예전처럼 2번까지
PM_RETRY_GAP = 2               # v1.13 다시 요청 전 쉬는 초
PM_PAGE_GAP = 1.0              # v1.13 쪽 사이 쉬는 초(전에는 0.2 — 다시 요청이 늘어 서버에 덜 몰리게)
PM_TIMEOUT = (15, 30)          # v1.13 해수부 선박입출항 (연결, 읽기) 초 — 받은 쪽은 1~4초(전에는 다른 오픈 API와 같은 90초 · 다시 요청이 실행 시간을 다 쓰지 않게)
PM_DROP = [0, 0]               # v1.13 이번 실행 해수부 선박입출항 다시 요청 — [빨리 끊긴 요청, 그 밖(시간 초과·5xx·느린 끊김)](main이 비움)
MOF_KEYS = ("busan_calls",)    # v1.13 해수부(기관 1192000) 자료 — 이것만 연결 오류이고 같은 포털의 관세청 오픈 API(MOF_PEERS)는 답한 날 = 해수부 서버 쪽 장애(한 번만 알림)
MOF_PEERS = ("vol_in", "vol_out")
MOF_DEFER = False              # v1.13 마지막 차례 — 해수부 자료 연결 오류의 [WARN] 줄은 알릴지 정한 뒤 실행 끝에 씀(main이 정함)
MOF_ERR = {}                   # v1.13 미룬 줄 — 블록 → (이름, 오류 글(인증키 가림), 이전 값 있음)(main이 비움)


def log(msg):
    print(msg, flush=True)


def soft_fail(msg):
    """심각한 실패 표시 — 저장은 하되 워크플로우 마지막 단계가 빨간 X로 끝내 점검 알림이 가게 함"""
    print(f"실패 표시: {msg}", flush=True)
    with open("soft_fail.txt", "a", encoding="utf-8") as f:
        f.write(f"{SCRIPT}: {msg}\n")


class NetError(RuntimeError):
    """연결 안 됨·시간 초과·5xx — 잠시 뒤 다시 해 볼 만한 오류(형식 오류와 구분). v1.6 마지막 요청 오류는 __cause__에"""


class PwStop(RuntimeError):
    """v1.6 PortWatch가 요청 제한·권한 오류를 줌 — HTTP 403·429·오류 응답 429는 그 실행의 남은 PortWatch 전부(다른 사이트와 같은 규칙),
    오류 응답 403·498·499(그 층에 권한·토큰 필요)는 그 층만(layer) 묻지 않음"""

    def __init__(self, msg, layer=""):
        super().__init__(msg)
        self.layer = layer


class PwOld(RuntimeError):
    """v1.14 받은 값의 최신 날짜가 한 달 넘게 지남(pw_item) — last = 그 날짜(받아 둔 값과 같으면 원본 갱신 멈춤으로 · pw_freeze_chk)"""
    def __init__(self, msg, last):
        super().__init__(msg)
        self.last = last


class PwKept(RuntimeError):
    """v1.6 PortWatch 블록 항목을 하나도 새로 못 받았지만 모두 서버 오류이고 이전 값이 기준일 안 — run_block이 [WARN]·'실패' 없이 씀"""


class PwBusy(RuntimeError):
    """v1.6 PortWatch 서버가 질의를 처리하지 못함(오류 응답 400 'Cannot perform query'·'Invalid URL' 등 · 빈 응답 · 5xx · 읽기 시간 초과) —
    연결은 되므로 남은 항목은 계속 묻고, 이 항목은 실행 끝에 다시(연결 안 됨 NetError와 구분)"""


class PwGap(RuntimeError):
    """v1.7 PortWatch 원본에 이 항만·해협 자료 없음 — 건수 질의(portid만)가 0건, 또는 건수는 있는데 행 질의가 오류 없이 60행 미만
    (10/28 항만 표를 다시 만들며 9곳이 빠짐). 서버가 받은 답이라 그 실행에서 다시 묻지 않음(다시 받기 시간은 서버 오류 항목에) ·
    이전 값 규칙은 그대로(7일 안이면 조용히, 넘으면 '오래된 이전 값' 실패 표시에 까닭). pid = 그 질의의 portid"""

    def __init__(self, msg, pid=""):
        super().__init__(msg)
        self.pid = pid


def time_left():
    return T_END - time.monotonic()


def tcp_ok(host, port=443, timeout=6, tries=2):
    """v1.3 연결만 시험(요청은 안 보냄) — 막힌 서버는 응답이 없어 시간 초과. 프록시를 거치는 환경이면 시험하지 않고 True"""
    if any(os.environ.get(k) for k in ("HTTPS_PROXY", "https_proxy")):
        return True
    for k in range(tries):
        try:
            socket.create_connection((host, port), timeout=timeout).close()
            return True
        except OSError:
            if k + 1 < tries:
                time.sleep(2)
    return False


def runner_where():
    """v1.3 이 GitHub 서버의 공인 IP 앞 두 자리·지역·망(ipinfo.io) — '4.154.x.x · Washington · AS8075 Microsoft Corporation'. 못 읽으면 ''"""
    d = {}
    try:
        d = requests.get("https://ipinfo.io/json", headers=UA, timeout=5).json()
        d = d if isinstance(d, dict) else {}
    except Exception:
        pass
    if not re.fullmatch(r"\d+(\.\d+){3}", str(d.get("ip") or "")):   # 호출 한도·오류 — IP만이라도
        try:
            r = requests.get("https://api.ipify.org", headers=UA, timeout=5)
            d = {"ip": r.text.strip()} if r.status_code == 200 else {}
        except Exception:
            d = {}
    ip = str(d.get("ip") or "").split(".")
    if len(ip) != 4 or not all(x.isdigit() for x in ip):
        return ""
    return " · ".join(x for x in (".".join(ip[:2]) + ".x.x", str(d.get("region") or ""), str(d.get("org") or "")) if x)


def dgk_precheck(attempt):
    """v1.3 공공데이터포털 두 주소에 연결만 먼저 시험 — 막히면 DGK_BLOCKED(그 주소의 자료는 바로 이전 값). LOGI_TEST_BLOCK에
    이번 차례가 있으면 막힌 서버로 가정(시험용 — main 브랜치 실행에서는 무시)"""
    test = {x.strip() for x in os.environ.get("LOGI_TEST_BLOCK", "").split(",") if x.strip()}
    if test and os.environ.get("GITHUB_REF_NAME") == "main":
        log("  [WARN] LOGI_TEST_BLOCK은 main 실행에서 무시(시험은 브랜치에서)")
        test = set()
    for h in DGK_HOSTS:
        if str(attempt) in test:
            DGK_BLOCKED[h] = f"공공데이터포털({h}) 연결 안 됨 — 시험(LOGI_TEST_BLOCK): 막힌 서버로 가정"
        elif not tcp_ok(h):
            DGK_BLOCKED[h] = f"공공데이터포털({h}) 연결 안 됨 — 이 GitHub 서버({RUNNER or 'IP 확인 못 함'})에서 막힘"
        log(f"  연결 시험 {h}: {'막힘' if h in DGK_BLOCKED else '정상'}")


def http(url, params=None, data=None, timeout=TIMEOUT, tries=2, mask=None, gap=5, stat=None, quick=0):
    """GET(또는 data가 있으면 POST) — 연결 오류·5xx는 gap초(기본 5초) 뒤 다시, tries번(기본 2번) 모두 안 되면 NetError. 4xx는 바로 RuntimeError.
    실행 시간(RUN_LIMIT)이 거의 다 되면 보내지 않고 NetError, 남은 시간보다 길게 기다리지 않음.
    mask = 오류 글에서 비밀값을 가리는 함수(v1.2 — 자르기 전에 가림: 잘린 키 조각이 남지 않게).
    v1.13 quick > 0(해수부 선박입출항): quick초 안에 온 연결 끊김(응답 중 끊김 포함)만 tries번까지 — 시간 초과·5xx·느린 끊김은 2번이면 멈춤 ·
    stat = [빨리 끊김 수, 그 밖 수] — 다시 요청할 만한 오류마다 1 더함"""
    err, slow = None, 0
    errs = (requests.ConnectionError, requests.Timeout, requests.HTTPError) + ((requests.exceptions.ChunkedEncodingError,) if quick else ())
    for k in range(tries):
        left = time_left()
        if left < 5:
            raise NetError(f"시간 초과 — 이번 실행의 물류 수집 시간({RUN_LIMIT // 60}분)을 다 씀")
        to = timeout if isinstance(timeout, tuple) else (timeout, timeout)
        to = (min(to[0], left), min(to[1], left))
        t0 = time.monotonic()
        try:
            if data is None:
                r = requests.get(url, params=params, headers=UA, timeout=to)
            else:
                r = requests.post(url, params=params, data=data, headers=UA, timeout=to)
            if r.status_code >= 500:
                raise requests.HTTPError(f"HTTP {r.status_code}")
            if r.status_code != 200:   # v1.2 본문 앞부분도(공공데이터포털은 403 본문에 '등록되지 않은 서비스키' 같은 사유)
                body = clean(r.text)
                raise RuntimeError(f"HTTP {r.status_code} {(mask(body) if mask else body)[:120]}".rstrip())
            return r
        except errs as e:
            err = e
            fast = bool(quick) and not isinstance(e, (requests.Timeout, requests.HTTPError)) and time.monotonic() - t0 < quick
            if stat is not None:
                stat[0 if fast else 1] += 1
            slow += 0 if fast else 1
            if quick and slow >= 2:   # v1.13 시간 초과·5xx·느린 끊김은 예전처럼 2번까지(서버가 멈춘 날 한 쪽이 실행 시간을 다 쓰지 않게)
                break
            if k + 1 < tries and time_left() > 15:
                time.sleep(gap)
    raise NetError(f"{type(err).__name__}: {(mask(str(err)) if mask else str(err))[:150]}") from err


def clean(s):
    """HTML 조각 → 글자만(공백 하나로)"""
    return re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def table_rows(page):
    """표의 행 → 칸 글자 목록(머리·본문 모두). 스크립트·스타일은 뺌"""
    page = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", page)
    out = []
    for tr in re.findall(r"(?is)<tr\b.*?</tr>", page):
        cs = [clean(c) for c in re.findall(r"(?is)<t[hd]\b[^>]*>(.*?)</t[hd]>", tr)]
        if cs:
            out.append(cs)
    return out


def num(s):
    """'8,885' → 8885, '62.4' → 62.4, 빈칸·'-' → None"""
    s = (s or "").replace(",", "").strip()
    if not re.fullmatch(r"-?\d+(\.\d+)?", s):
        return None
    v = float(s)
    return int(v) if v.is_integer() and "." not in s else v


def today_kst():
    return datetime.datetime.now(KST).date()


# ───────────────────────── ① 관세청 수출입 운송비용 ─────────────────────────
def kcs_page_meta(page):
    """파일 데이터 화면 → (내려받기 번호 FILE_…, 파일 이름 날짜, 수정일, 차기 등록 예정일). 번호가 여럿이면 가장 큰(최신) 것"""
    ids = sorted(set(re.findall(r"FILE_\d{9,}", page)), key=lambda x: int(x[5:]))
    title = clean((re.search(r"(?is)<title>(.*?)</title>", page) or [None, ""])[1])
    fdate = re.search(r"_(\d{8})\b", title)
    mod = re.search(r"수정일</strong>\s*<div class=\"value\">\s*([\d-]{10})", page)
    nxt = re.search(r"차기 등록 예정일</strong>\s*<div class=\"value\">\s*([\d-]{10})", page)
    return (ids[-1] if ids else None,
            f"{fdate.group(1)[:4]}-{fdate.group(1)[4:6]}-{fdate.group(1)[6:]}" if fdate else None,
            mod.group(1) if mod else None, nxt.group(1) if nxt else None)


def parse_kcs_csv(raw):
    """관세청 운송비용 CSV(첫 칸 '기간', 다음 칸 = 지역) → (지역 목록, [[YYYY-MM, 값…], …]). 형식이 다르면 ValueError"""
    text = None
    for enc in ("utf-8-sig", "cp949"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise ValueError("글자 인코딩을 읽지 못함")
    rows = [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]
    if not rows or rows[0][0].strip() != "기간":
        raise ValueError(f"첫 칸이 '기간'이 아님: {str(rows[:1])[:120]}")
    cols = [c.strip() for c in rows[0][1:]]
    if len(cols) < 3 or not all(cols):
        raise ValueError(f"지역 칸 이상: {cols}")
    out = []
    for r in rows[1:]:
        p = r[0].strip()
        if not re.fullmatch(r"\d{4}-\d{2}", p):
            continue
        vals = [num(c) for c in (r[1:] + [""] * len(cols))[:len(cols)]]
        if any(v is not None and v < 0 for v in vals):
            raise ValueError(f"음수 값: {r}")
        out.append([p] + vals)
    out.sort(key=lambda x: x[0])
    if len(out) < 24:
        raise ValueError(f"달 수가 너무 적음({len(out)})")
    return cols, out


def kcs_api_csv(ds):
    """v1.11 공식 오픈 API(파일데이터 자동변환)로 받은 표 → CSV 바이트(parse_kcs_csv로 같은 검사) · 명세 날짜(YYYY-MM-DD 또는 None).
    명세(키 없이 읽힘)에서 가장 최근 파일의 경로·칸 순서를 읽고, 인증키(DATA_GO_KR_API_KEY)로 전부(1,000행씩) 받음.
    키가 이 데이터에 등록 안 됐으면(HTTP 401 '등록되지 않은 인증키') '활용신청 필요' — '인증키 오류'로 시작하지 않게(관세청 한 번만 알림 v1.10 그대로)"""
    doc = http(KCS_API_DOC, params={"namespace": f"{ds}/v1"}, tries=1).json()
    paths = []
    for pth, v in (doc.get("paths") or {}).items():
        g = (v or {}).get("get") or {}
        m = re.search(r"_(\d{8})\b", g.get("summary") or "")
        ref = (((g.get("responses") or {}).get("200") or {}).get("schema") or {}).get("$ref", "")
        paths.append((m.group(1) if m else "", pth, ref))
    if not paths:
        raise RuntimeError("오픈 API 명세에 경로 없음")
    fd, pth, ref = max(paths)
    api = (doc.get("definitions") or {}).get(ref.rsplit("/", 1)[-1]) or {}
    model = (((api.get("properties") or {}).get("data") or {}).get("items") or {}).get("$ref", "")
    props = list(((doc.get("definitions") or {}).get(model.rsplit("/", 1)[-1]) or {}).get("properties") or {})
    if "기간" not in props or len(props) < 4:
        raise RuntimeError(f"오픈 API 명세의 칸이 다름: {props[:8]}")
    cols = [c for c in props if c != "기간"]
    key = os.environ.get(DGK_KEY_ENV, "").strip()
    if not key:
        raise RuntimeError(f"화면에 내려받기 번호(FILE_…)가 없어 오픈 API로 받아야 함 — 인증키 없음(GitHub Secrets {DGK_KEY_ENV}를 물류 단계에)")
    data, page = [], 1
    while True:
        try:
            r = http(KCS_API.format(pth), params={"page": page, "perPage": 1000, "returnType": "JSON", "serviceKey": key},
                     timeout=(15, 60), mask=dgk_mask)
        except NetError:   # 연결 오류·5xx·시간 초과는 그대로(새 서버에서 다시 받기 · 오류 글의 주소 uddi에 '401'이 있어도 활용신청으로 읽지 않게)
            raise
        except RuntimeError as e:   # 4xx — http()가 'HTTP 401 {…}'로 시작하는 글을 만듦
            if re.match(r"HTTP 401\b", str(e)) or "등록되지 않은" in str(e):
                raise RuntimeError(f"오픈 API 활용신청 필요(등록되지 않은 인증키) — 공공데이터포털 {ds} 활용신청 · 화면에 내려받기 번호(FILE_…) 없음") from None
            raise
        j = r.json()
        if not isinstance(j, dict) or ("data" not in j and j.get("code") is not None):   # 200이어도 오류 본문({code:-4, msg})이면
            msg = str((j or {}).get("msg") if isinstance(j, dict) else j)[:80]
            if "등록되지 않은" in msg:
                raise RuntimeError(f"오픈 API 활용신청 필요(등록되지 않은 인증키) — 공공데이터포털 {ds} 활용신청 · 화면에 내려받기 번호(FILE_…) 없음")
            raise RuntimeError(f"오픈 API 응답 오류 {dgk_mask(msg)}")
        got = j.get("data") or []
        data += got
        if not got or len(data) >= int(j.get("totalCount") or 0) or page >= 20:
            break
        page += 1
    if len(data) < int(j.get("totalCount") or 0):
        raise RuntimeError(f"오픈 API 행이 모자람({len(data)}/{j.get('totalCount')})")
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["기간"] + cols)
    for d in data:
        m = re.match(r"\s*(\d{4})\D?(\d{1,2})\b", str(d.get("기간") or ""))   # '2026-09'·'202609'·'2026.09' → '2026-09'
        w.writerow([f"{m.group(1)}-{int(m.group(2)):02d}" if m else str(d.get("기간") or "")]
                   + ["" if d.get(c) is None else str(d.get(c)) for c in cols])
    return buf.getvalue().encode("utf-8"), (f"{fd[:4]}-{fd[4:6]}-{fd[6:]}" if fd else None)


def fetch_kcs_one(ds, name, unit):
    if urlsplit(KCS_PAGE).hostname in DGK_BLOCKED:   # v1.3 이 서버에서 연결 시험 실패 — 기다리지 않음(새 서버에서 다시 받기)
        raise NetError(DGK_BLOCKED[urlsplit(KCS_PAGE).hostname])
    page = http(KCS_PAGE.format(ds), tries=1).text   # 연결이 안 되면 바로 넘김 — 실행 끝에 한 번 더(main)
    fid, fdate, mod, nxt = kcs_page_meta(page)
    via = "file"
    if fid:
        raw = http(KCS_DOWN.format(fid), timeout=(15, 60)).content
    else:   # v1.11 2026-10 화면 개편(KRDS)으로 내려받기 번호가 화면에 없음 → 공식 오픈 API(파일데이터 자동변환)
        raw, adate = kcs_api_csv(ds)
        fdate, via = adate or fdate, "api"   # 실제로 받은 파일(명세)의 날짜 — 화면 제목이 먼저 새 파일로 바뀌어도
    cols, rows = parse_kcs_csv(raw)
    last = rows[-1]
    gap = (today_kst() - datetime.date.fromisoformat(last[0] + "-01")).days
    if gap > 100:   # 9월 자료는 10월 중순에 올라옴 — 석 달 넘게 새 달이 없으면 파일 갱신이 멈춘 것
        raise RuntimeError(f"마지막 달이 {last[0]} — {gap}일째 새 달 없음")
    log(f"  {name}: {len(rows)}달 · {rows[0][0]}~{last[0]} · {' · '.join(f'{c} {v:,}' for c, v in zip(cols, last[1:]) if v is not None)} ({unit})"
        + (" · 오픈 API" if via == "api" else ""))
    return {"name": name, "unit": unit, "dataset": ds, "cols": cols, "rows": rows,
            "file_date": fdate, "updated": mod, "next": nxt, "via": via}


# ───────────────────────── ② KCCI ─────────────────────────
def parse_kcci_current(page):
    """이번 주 KCCI 표 → {날짜: {코드: 값}} (이번 주·지난 주 2개). 'Current Index 2026-10-12' 머리에서 날짜"""
    rows = table_rows(page)
    dates = None
    for r in rows:
        j = " ".join(r)
        ds = re.findall(r"(?:Current|Previous)\s+Index\s+(\d{4}-\d{2}-\d{2})", j)
        if len(ds) == 2:
            dates = ds
            break
    if not dates:
        raise ValueError("이번 주·지난 주 날짜 머리를 못 찾음")
    out = {dates[0]: {}, dates[1]: {}}
    for r in rows:
        for i, c in enumerate(r):
            if c in KCCI_NAMES:
                nums = [num(x) for x in r[i + 1:]]
                vals = [v for v in nums if v is not None]
                # 칸: 코드 | 항로 | 비중(%) | 이번 주 | 지난 주 | 변화 → 비중 칸(%)은 숫자가 아님(num이 None)
                if len(vals) >= 2:
                    out[dates[0]][c], out[dates[1]][c] = vals[0], vals[1]
                break
    if "KCCI" not in out[dates[0]] or len(out[dates[0]]) < 10:
        raise ValueError(f"코드 {len(out[dates[0]])}개만 읽음")
    return out


def parse_kcci_series(page):
    """시계열 표 → {날짜: {코드: 값}}. 둘째 머리 줄(KUWI | KUEI | …) 앞에 종합(KCCI)"""
    rows = table_rows(page)
    codes = None
    for r in rows:
        if len(r) >= 10 and all(c in KCCI_NAMES for c in r):
            codes = r if r[0] == "KCCI" else ["KCCI"] + r
            break
    if not codes:
        raise ValueError("코드 머리 줄을 못 찾음")
    out = {}
    for r in rows:
        if r and re.fullmatch(r"\d{4}-\d{2}-\d{2}", r[0]) and len(r) == len(codes) + 1:
            vals = {c: num(v) for c, v in zip(codes, r[1:]) if num(v) is not None}
            if vals.get("KCCI") is not None:
                out[r[0]] = vals
    return out


def fetch_kcci(prev):
    """이번 주 표 + 시계열(처음엔 2022-11부터, 그 뒤엔 최근 10주) → 이전 값과 합쳐 날짜순"""
    cols0, rows0 = (prev or {}).get("cols"), (prev or {}).get("rows")
    ok_prev = isinstance(cols0, list) and isinstance(rows0, list)   # 손상된 이전 값은 없는 것으로(처음부터 다시 받음)
    have = {r[0]: dict(zip(cols0, r[1:])) for r in (rows0 if ok_prev else []) if isinstance(r, list) and r and isinstance(r[0], str)}
    have = {d: {c: v for c, v in vs.items() if v is not None} for d, vs in have.items()}
    today = today_kst()
    s_day = KCCI_FROM if len(have) < 52 else (datetime.date.fromisoformat(max(have)) - datetime.timedelta(days=KCCI_REFRESH_DAYS)).isoformat()
    got, how = {}, []
    try:
        cur = parse_kcci_current(http(KCCI_CUR).text)
        got.update(cur)
        how.append("이번 주 표")
    except Exception as e:
        log(f"  KCCI 이번 주 표 실패: {str(e)[:150]}")
    form = {"sDay": s_day, "eDay": today.isoformat(), "mId": "0304000000", "siteCode": "shippinginfo", "sources": "timeseries"}
    ser = {}
    want = (datetime.date.fromisoformat(s_day) + datetime.timedelta(days=21)).isoformat()
    for meth in ("GET", "POST"):   # 화면 검색 칸(sDay·eDay) — GET이 기간을 무시하면 POST(화면의 '검색'과 같음)
        try:
            r = http(KCCI_TS, params={k: form[k] for k in ("sDay", "eDay")} if meth == "GET" else None,
                     data=form if meth == "POST" else None)
            got_s = parse_kcci_series(r.text)
        except Exception as e:
            log(f"  KCCI 시계열({meth}) 실패: {str(e)[:150]}")
            continue
        if got_s and (not ser or min(got_s) < min(ser)):   # 더 오래전부터 온 쪽을 씀
            ser = got_s
        if ser and min(ser) <= want:
            break
    if ser:
        how.append(f"시계열 {len(ser)}주({min(ser)}~{max(ser)})")
        for d, vs in ser.items():
            got[d] = {**ser[d], **got.get(d, {})}   # 같은 날짜는 이번 주 표 값 우선
    if not got:
        raise RuntimeError("이번 주 표·시계열 모두 실패")
    merged = {**have}
    for d, vs in got.items():
        merged[d] = {**merged.get(d, {}), **vs}
    if s_day == KCCI_FROM and ser and min(ser) > "2023-06-30":
        log(f"  KCCI: 처음 받기에서 시계열이 {min(ser)}부터만 옴 — 이후 매일 쌓음")
    cols = list(KCCI_NAMES)
    rows = [[d] + [merged[d].get(c) for c in cols] for d in sorted(merged)]
    latest = rows[-1][0]
    if (today - datetime.date.fromisoformat(latest)).days > 16:
        raise RuntimeError(f"최신 주가 {latest} — 2주 넘게 새 값 없음")
    last = dict(zip(cols, rows[-1][1:]))
    f = lambda c: f"{last[c]:,}" if isinstance(last.get(c), (int, float)) else "―"
    log(f"  KCCI: {' · '.join(how)} · 모두 {len(rows)}주 · {latest} 종합 {f('KCCI')} · 중동 {f('KMEI')} · 북유럽 {f('KNEI')} · 지중해 {f('KMDI')} 달러/FEU")
    return {"cols": cols, "names": KCCI_NAMES, "rows": rows, "latest": latest}


# ───────────────────────── ③ IMF PortWatch ─────────────────────────
def pw_down(c):
    """v1.6 연결 자체가 안 됨(연결 시간 초과·연결 거부·주소 못 찾음·프록시·TLS) — 연결된 뒤 끊김(응답 중 끊김·본문 읽기 시간 초과 —
    requests는 이것도 ConnectionError로 줌)은 서버 쪽 문제라 아님"""
    if isinstance(c, (requests.ConnectTimeout, requests.exceptions.ProxyError, requests.exceptions.SSLError)):
        return True
    if not isinstance(c, requests.ConnectionError):
        return False
    r = c.args[0] if c.args else None
    return isinstance(getattr(r, "reason", r), (urllib3.exceptions.NewConnectionError, urllib3.exceptions.ConnectTimeoutError))


def pw_get(layer, params):
    """v1.6 PortWatch 요청 한 번 — 연결 안 됨(pw_down)은 5초 뒤 한 번 더 해 보고 NetError(남은 PortWatch 건너뜀), 5xx·읽기 시간 초과·
    응답 중 끊김은 PwBusy(연결은 됨 — 서버가 느리거나 과부하 · 실행 끝에 다시), HTTP 403·429는 PwStop. 실행 시간을 다 쓴 NetError는 그대로"""
    for k in range(2):
        if PW_FLOOR[0] and time_left() < PW_FLOOR[0]:   # 처음 받기 — 뒤 자료 시간을 남김(받은 질의는 PW_ROWS에 있어 끝에 나머지만)
            raise PwBusy("뒤 자료 시간을 남기려고 처음에 다 묻지 않음")
        if time_left() >= 5:   # http는 5초 밑이면 보내지 않음 — 보낸 요청만 셈
            PW_NREQ[0] += 1
            PW_NREQ_L[layer] = PW_NREQ_L.get(layer, 0) + 1
        try:
            return http(PW.format(layer), params=params, timeout=(15, 60), tries=1)
        except requests.RequestException:   # 응답이 중간에 끊김(본문 조각 오류 등 — http가 잡지 않는 것)
            raise PwBusy("PortWatch 응답이 중간에 끊김") from None
        except NetError as e:
            c = e.__cause__
            if c is None:   # 이번 실행 시간을 다 씀(우리 쪽 8분) — 서버 탓이 아니라 이전 값 규칙은 서버 오류와 같게
                raise PwBusy("이번 실행 시간이 모자라 묻지 못함") from None
            if pw_down(c):   # 연결 안 됨
                if k == 0 and time_left() > 15:
                    time.sleep(5)
                    continue
                raise
            raise PwBusy("PortWatch " + ("서버 응답 없음(읽기 시간 초과)" if isinstance(c, requests.Timeout) else
                                         "서버 응답 중 끊김" if isinstance(c, requests.ConnectionError) else
                                         f"서버 오류({str(c)[:40]})")) from e
        except RuntimeError as e:   # http의 4xx — 요청 제한·권한이면 그 실행은 그만(그 밖의 4xx는 그 항목만 실패)
            m = re.match(r"HTTP (403|429)\b", str(e))
            if m:
                raise PwStop(f"PortWatch 요청 제한·권한 오류(HTTP {m.group(1)})") from None
            raise


def pw_json(r, layer):
    """v1.7 PortWatch 응답 → JSON 사전(pw_rows_get에서 떼어 냄 — 건수 질의도 같은 규칙). JSON이 아님·모양 다름·오류 응답은 PwBusy,
    오류 응답 403·429·498·499(요청 제한·권한 — 다시 해도 안 됨)는 PwStop(429는 실행 전체, 나머지는 그 층만)"""
    try:
        d = r.json()
    except ValueError:
        raise PwBusy(f"PortWatch 응답이 JSON이 아님(HTTP {r.status_code})") from None
    if not isinstance(d, dict):
        raise PwBusy("PortWatch 응답 형식이 다름")
    if "error" in d:
        er = d["error"]
        if isinstance(er, dict) and er.get("code") in (403, 429, 498, 499):   # 요청 제한·권한(토큰) — 다시 해도 안 됨
            raise PwStop(f"PortWatch 요청 제한·권한 오류({er.get('code')} '{str(er.get('message'))[:40]}')",
                         "" if er.get("code") == 429 else layer)
        raise PwBusy(f"PortWatch 오류 응답 {er.get('code')} '{str(er.get('message'))[:60]}'" if isinstance(er, dict)
                     else f"PortWatch 오류 응답: {str(er)[:100]}")
    return d


def pw_pid(where):
    """v1.7 질의 조건 "portid='X' AND year>=Y" → ('X', Y) · 다른 꼴이면 None(건수를 먼저 묻지 않음)"""
    m = re.fullmatch(r"portid='([^']+)' AND year>=(\d{4})", where)
    return (m.group(1), int(m.group(2))) if m else None


def pw_count(layer, where):
    """v1.7 행 질의 전에 portid 조건만으로 원본 건수(returnCountOnly — 색인 칸이라 0.2초 · 11/02 GitHub 서버 34번 모두 받음, 연도 조건을
    넣은 건수 질의는 행 질의처럼 자주 400). (층, portid)마다 받은 건수는 실행 동안 PW_COUNT에. 오류·시간 초과·모양 다름이면 None
    (그 항목은 v1.6대로 행 질의 — 한 실행 PW_CNT_TRIES번까지 다시 물음) · pw_get을 거쳐 시간 한도·PW_FLOOR·요청 수 규칙 그대로,
    연결 안 됨(NetError)·요청 제한·권한(PwStop)은 그대로 올림(pw_once가 그 실행·그 층을 그만)"""
    p = pw_pid(where)
    if not p:
        return None
    ck = (layer, p[0])
    if ck in PW_COUNT:
        return PW_COUNT[ck]
    if PW_CNT_BAD.get(ck, 0) >= PW_CNT_TRIES or (PW_CNT_RUN[1] >= PW_CNT_STOP and not PW_CNT_RUN[0]):
        return None
    n0 = PW_NREQ_L.get(layer, 0)
    try:
        d = pw_json(pw_get(layer, {"where": f"portid='{p[0]}'", "returnCountOnly": "true", "f": "json"}), layer)
        n = d.get("count")
        if isinstance(n, bool) or not isinstance(n, int) or n < 0:
            raise PwBusy("PortWatch 건수 응답 모양이 다름")
    except (PwStop, NetError):
        raise
    except RuntimeError:   # 서버 오류·시간 초과·그 밖의 4xx·모양 다름 — 이 항목은 건수 없이(v1.6대로)
        if PW_NREQ_L.get(layer, 0) > n0:   # 실제로 물었을 때만 셈(PW_FLOOR·시간 한도로 묻지 않은 것은 빼고)
            PW_CNT_BAD[ck] = PW_CNT_BAD.get(ck, 0) + 1
            PW_CNT_RUN[1] += 1
            if PW_CNT_RUN[1] == PW_CNT_STOP and not PW_CNT_RUN[0]:
                log(f"  PortWatch 건수 질의 {PW_CNT_STOP}번 모두 못 받음 — 이번 실행은 건수 없이 행 질의만(v1.6대로)")
        return None
    finally:
        PW_NCNT_L[layer] = PW_NCNT_L.get(layer, 0) + PW_NREQ_L.get(layer, 0) - n0
    PW_COUNT[ck] = n
    PW_CNT_RUN[0] += 1
    return n


def pw_rows(layer, where, fields):
    """PortWatch 질의 — 1,000건씩 넘겨 받음. 날짜 오름차순. v1.6 오류 응답·빈 응답(60행 미만)은 PwBusy(10/28~ 서버가 질의를 자주 거절 —
    다시 하면 받는 일이 많음) · 받은 질의는 이번 실행 동안 PW_ROWS에 두어 다시 묻지 않음(더하는 항만의 받은 쪽).
    v1.7 먼저 건수(pw_count) — 0건이면 행 질의 없이 PwGap · 원본에 자료 없음으로 본 질의는 PW_GAP에 두어 다시 묻지 않음"""
    key = (layer, where)
    if key in PW_ROWS:
        return PW_ROWS[key]
    if key in PW_GAP:
        raise PwGap(PW_GAP[key], (pw_pid(where) or ("",))[0])
    n = pw_count(layer, where)
    if n == 0:
        pid = pw_pid(where)[0]
        PW_GAP[key] = f"PortWatch 원본에 이 {'해협' if layer == 'Daily_Chokepoints_Data' else '항만'} 자료 없음({pid})"
        raise PwGap(PW_GAP[key], pid)
    t0 = time.monotonic()
    try:
        return pw_rows_get(layer, where, fields, key, n)
    finally:
        PW_DUR[key] = time.monotonic() - t0


def pw_rows_get(layer, where, fields, key, n_all=None):
    """pw_rows의 받기 — 받으면 PW_ROWS[key]에 둠. n_all = 원본 전체 건수(pw_count · 모르면 None)"""
    out, off = [], 0
    while True:
        d = pw_json(pw_get(layer, {"where": where, "outFields": ",".join(fields), "orderByFields": "date ASC",
                                   "resultOffset": off, "resultRecordCount": 1000, "f": "json"}), layer)
        fs = d.get("features") or []
        out += [f.get("attributes") or {} for f in fs]
        if len(fs) < 1000 or off >= 9000:
            break
        off += 1000
    if len(out) < 60:   # 10/28~ 오류 대신 빈 응답(0행)도 자주 — 다시 하면 받음(1년 넘는 일별 값이라 정상이면 600행 넘음)
        if n_all:   # v1.7 원본에 자료는 있는데 질의 기간(2025년부터)에 없음 — 오류 없이 받은 답(LA/롱비치 port664 1,716건 · 2025년부터 0건)
            pid, y = pw_pid(where)
            PW_GAP[key] = f"PortWatch 원본에 {y}년부터 일별 값 {len(out)}개뿐(전체 {n_all:,}개 · {pid})"
            PW_GAP_ROW.add(layer)   # 행 질의가 답함 — 층 '모두 못 받음' 판단에서 받은 답
            raise PwGap(PW_GAP[key], pid)
        raise PwBusy(f"PortWatch 빈 응답(일별 값 {len(out)}개)")
    PW_ROWS[key] = out
    PW_QAT[key] = datetime.datetime.now(datetime.timezone.utc)   # v1.14 항목 got(값을 실제로 받은 시각)
    return out


def pw_date(v):
    """PortWatch 날짜 — 'YYYY-MM-DD' 글자 또는 밀리초 숫자"""
    if isinstance(v, (int, float)):
        return datetime.datetime.fromtimestamp(v / 1000, datetime.timezone.utc).date()
    return datetime.date.fromisoformat(str(v)[:10])


def weekly(rows, fields):
    """일별 → 주별(월요일 시작) 평균: [[주 시작일, 값1, 값2, 날 수], …]"""
    acc = {}
    for a in rows:
        d = pw_date(a.get("date"))
        wk = (d - datetime.timedelta(days=d.weekday())).isoformat()
        s = acc.setdefault(wk, [[0.0, 0] for _ in fields])
        for i, f in enumerate(fields):
            v = a.get(f)
            if isinstance(v, (int, float)):
                s[i][0] += v
                s[i][1] += 1
    out = []
    for wk in sorted(acc):
        s = acc[wk]
        out.append([wk] + [round(t / n, 1) if n else None for t, n in s] + [max(n for _, n in s)])
    return out


def period_avg(rows, field, d0, d1):
    vs = [a.get(field) for a in rows if d0 <= pw_date(a.get("date")).isoformat() <= d1 and isinstance(a.get(field), (int, float))]
    return round(sum(vs) / len(vs), 1) if vs else None


def pw_sum(parts, fields):
    """항만 여럿의 일별 값 → 날짜별 합(모든 항만에 그날 행이 있는 날만 · 한 곳이라도 빈 칸이면 그 칸은 빈 칸)"""
    by = [{pw_date(a.get("date")): a for a in p} for p in parts]
    out = []
    for d in sorted(set(by[0]).intersection(*by[1:])):
        a = {"date": d.isoformat()}
        for f in fields:
            vs = [b[d].get(f) for b in by]
            a[f] = sum(vs) if all(isinstance(v, (int, float)) for v in vs) else None
        out.append(a)
    return out


def pw_item(layer, wheres, fields, label):
    """wheres = 질의 조건 목록 — 둘 이상(상하이 + 양산 등)이면 같은 날 값을 더함.
    v1.7 원본에 자료 없는 항만(PwGap)은 빼고 나머지만(항목 partial = 뺀 portid) — 모두 없으면 PwGap · 다른 오류는 v1.6처럼 바로 올림"""
    parts, gaps, used = [], [], []
    for w in wheres:
        try:
            parts.append(pw_rows(layer, w, ["date"] + fields))
            used.append((pw_pid(w) or (w,))[0])
        except PwGap as e:
            gaps.append(e)
    if not parts:   # 모두 원본에 없음
        if len(gaps) == 1:
            raise gaps[0]
        zero = all("자료 없음(" in str(e) for e in gaps)   # 모두 0건 — '… 자료 없음(port1188·port2027)' 한 줄로
        raise PwGap(f"{str(gaps[0]).split('(')[0]}({'·'.join(e.pid for e in gaps)})" if zero else " · ".join(map(str, gaps)),
                    "·".join(e.pid for e in gaps))
    rows = parts[0] if len(parts) == 1 else pw_sum(parts, fields)
    if len(parts) > 1:   # 한 항만이 늦게 갱신되면 합은 그 날까지만 — 로그로 남김(30일 넘게 멈추면 아래 검사로 실패)
        ends = [max((pw_date(a.get("date")) for a in p), default=None) for p in parts]
        if len(set(ends)) > 1:
            log(f"  {label}: 더한 항만의 마지막 날이 다름({' · '.join(str(e) for e in ends)}) — 모두 있는 날까지만 더함")
    if len(rows) < 60:
        raise RuntimeError(f"{label}: 일별 값 {len(rows)}개뿐")
    last = max(pw_date(a.get("date")) for a in rows)
    if (today_kst() - last).days > PW_OLD_DAYS:
        raise PwOld(f"{label}: 최신 날짜 {last} — 한 달 넘게 새 값 없음", last)
    it = {"weeks": weekly(rows, fields), "base": [period_avg(rows, f, BASE_FROM, BASE_TO) for f in fields],
          "last_date": last.isoformat()}
    if gaps:   # v1.7 일부만 원본에 없음 — 있는 항만만(다시 생기면 다음 실행부터 원래대로 더함 · 항목을 새로 만들어 partial 없음)
        it["partial"] = [e.pid for e in gaps]
        log(f"  {label}: {'·'.join(it['partial'])} PortWatch 원본에 자료 없음 — "
            + ("나머지 항만만 더함" if len(parts) > 1 else f"나머지 항만({used[0]})만 씀"))
    return it


def pw_ids(i):
    p = PORT_IDS[i]
    return list(p) if isinstance(p, (tuple, list)) else [p]


def pw_spec(kind):
    """해협(kind='choke') · 항만(kind='ports') · 적출 거점(kind='hubs') → (층, 칸, 항목 목록, 항목 → 질의 조건 목록)"""
    if kind == "choke":
        return "Daily_Chokepoints_Data", ["n_total", "n_container"], CHOKE, lambda i: [f"portid='{i}' AND year>={PW_FROM_YEAR}"]
    return ("Daily_Ports_Data", ["portcalls", "portcalls_container"], HUBS if kind == "hubs" else PORTS,
            lambda i: [f"portid='{p}' AND year>={PW_FROM_YEAR}" for p in pw_ids(i)])


def pw_line(name, it):
    w = it["weeks"][-1]
    return f"  {name}: 주 {len(it['weeks'])}개 · 마지막 주 {w[0]}({w[-1]}일) 하루 {w[1]}척(컨테이너선 {w[2]}) · 전쟁 전 {it['base'][0]}척({it['base'][1]})"


def pw_once(kind, iid, name, st):
    """v1.6 항목 하나를 한 번 받음 — st = {"res": 받은 값, "err": 오류 글, "n": 시도 수, "busy": 서버 오류(다시 받을 만함),
    "gap": v1.7 PortWatch 원본에 자료 없음(PwGap — 다시 묻지 않음)}.
    연결이 안 되면(NetError) 같은 서버라 이번 실행의 남은 PortWatch는 묻지 않음(PW_DOWN · 실행 시간을 다 쓴 때는 빼고) ·
    요청 제한·권한 오류(PwStop)도 그 실행은 그만([WARN] 한 줄)"""
    global PW_DOWN
    layer, fields, _, where = pw_spec(kind)
    try:
        if (PW_DOWN or layer in PW_LAYER_STOP) and not pw_cached(kind, iid):   # 받아 둔 같은 질의면 요청 없이 만듦
            raise NetError(f"{PW_DOWN or PW_LAYER_STOP[layer]} — 이번 실행은 건너뜀")
        st["n"] += 1
        it = pw_item(layer, where(iid), fields, name)
    except Exception as e:
        if isinstance(e, PwOld):   # v1.14 받은 답(못 쓸 만큼 묵음) — 확인한 시각(다음 실행은 원본이 그대로면 묻지 않음 · pw_fresh 'same')
            if pw_freeze_chk(kind, iid, name, st, e.last):   # 받아 둔 멈춤 값과 같은 옛 날짜 — 원본 갱신 멈춤을 이어 감('실패' 없이)
                return False
            pw_mark_chk(kind, iid, st)
        st["err"], st["busy"], st["gap"] = str(e)[:150], isinstance(e, PwBusy), isinstance(e, PwGap)
        st["down"] = isinstance(e, NetError) and e.__cause__ is not None   # v1.9 연결 안 됨 — err가 오류 원문(…Error · 조용한 줄엔 갈래만)
        if isinstance(e, PwStop) and e.layer:   # 그 층에 권한·토큰 필요 — 다른 층(해협 ↔ 항만)은 계속
            if e.layer not in PW_LAYER_STOP:
                PW_LAYER_STOP[e.layer] = f"{name}에서 권한·토큰 오류({e.layer})"
                log(f"  [WARN] {e} — 이번 실행의 {e.layer} 질의는 묻지 않음")
        elif not PW_DOWN and (isinstance(e, PwStop) or isinstance(e, NetError) and e.__cause__ is not None):
            PW_DOWN = f"{name}에서 " + ("요청 제한·권한 오류" if isinstance(e, PwStop) else "연결 안 됨")
            if isinstance(e, PwStop):
                log(f"  [WARN] {e} — 이번 실행의 남은 PortWatch는 묻지 않음")
        return False
    if pw_freeze_chk(kind, iid, name, st, it["last_date"]):   # v1.14 다시 물어도 받아 둔 값과 같은 옛 날짜 — 이전 값 기간·한 번 알림을 이어 감
        return False
    st.update(res=it, err="", busy=False, gap=False, **pw_stamp(kind, iid))
    return True


def pw_frozen(kind, iid, last):
    """v1.14 받아 둔 이 항목이 원본 갱신 멈춤(freeze 칸 · 질의 꼴 같음)이고 다시 물어 받은 값(또는 한 달 넘어 못 쓴 값)의 최신 날짜 last가 받아 둔 값과 같고
    층 원본 갱신 시각을 모르거나(레이어 정보를 못 읽은 날) PW_SRC_DAYS일 넘게 그대로면 그 날짜 — 멈춤을 이어 감(이전 값 날짜·한 번 알림 그대로) · 아니면 None
    (원본이 그사이 갱신됐으면 멈춤이 아님 — 이 항목만 묵은 값은 v1.13 규칙)"""
    blk = PW_PREV[0].get(kind) if isinstance(PW_PREV[0], dict) else None
    its = blk.get("items") if isinstance(blk, dict) and isinstance(blk.get("items"), list) else []
    o = next((x for x in its if isinstance(x, dict) and x.get("id") == iid), None)
    if (o is None or not o.get("freeze") or not isinstance(o.get("weeks"), list) or not o["weeks"]
            or o.get("q") not in (None, pw_sig(kind, iid))):
        return None
    try:
        lo = datetime.date.fromisoformat(str(o.get("last_date"))[:10])
    except ValueError:
        return None
    e = PW_SRC.get(pw_spec(kind)[0])
    if str(last)[:10] != lo.isoformat() or (e is not None and datetime.datetime.now(datetime.timezone.utc) - e <= datetime.timedelta(days=PW_SRC_DAYS)):
        return None
    return lo


def pw_mark_chk(kind, iid, st):
    """v1.14 이번 실행에 값 질의가 답했지만 못 쓴 항목 — 그 시각(chk)과 원본 행 수(cnt) · pw_block이 이전 값 항목에 남김"""
    sp = pw_stamp(kind, iid)
    st["chk"] = sp["got"]
    if "cnt" in sp:
        st["cnt_now"] = sp["cnt"]


def pw_freeze_chk(kind, iid, name, st, last):
    """v1.14 pw_frozen이면 st를 원본 갱신 멈춤으로(값 없음 · 이전 값 — pw_block이 조용히) · True"""
    fz = pw_frozen(kind, iid, last)
    if fz is None:
        return False
    st.update(res=None, err=f"PortWatch 원본 갱신 멈춤 — 최신 날짜 {fz} 뒤로 새 값 없음(다시 물어도 받아 둔 값과 같음)",
              freeze=True, busy=False, gap=False, down=False)
    pw_mark_chk(kind, iid, st)
    PW_FREEZE.setdefault(kind, {})[name] = fz.isoformat()
    return True


def pw_ts(v):
    """v1.14 받은 시각 글 → UTC datetime — 'YYYY-MM-DDTHH:MMZ'(v1.14 got) 그대로 · 'YYYY-MM-DD'(옛 항목의 마지막으로 받은 날)는 그날 00:00 한국 시각(조심스럽게) · 그 밖 None"""
    if not isinstance(v, str):
        return None
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}Z", v):
            return datetime.datetime.strptime(v, "%Y-%m-%dT%H:%MZ").replace(tzinfo=datetime.timezone.utc)
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
            return datetime.datetime.combine(datetime.date.fromisoformat(v), datetime.time(0), KST).astimezone(datetime.timezone.utc)
    except ValueError:
        return None
    return None


def pw_sig(kind, iid):
    """v1.14 항목의 질의 꼴 — 조건(항만 번호·연도)·칸·전쟁 전 기간·판. 바뀌면 받아 둔 값을 쓰지 않고 다시 물음"""
    layer, fields, _, where = pw_spec(kind)
    return f"{'|'.join(where(iid))}#{','.join(fields)}#{BASE_FROM}~{BASE_TO}#v{PW_SIG_V}"


def pw_stamp(kind, iid):
    """v1.14 값을 받은 항목의 기록 — got(그 항목 질의 중 가장 이른 받은 시각 · 없으면 지금) · q(질의 꼴) · cnt(받을 때 원본 행 수 합 — 모두 알 때만)"""
    layer, _, _, where = pw_spec(kind)
    ts = [PW_QAT[(layer, w)] for w in where(iid) if (layer, w) in PW_QAT]
    got = min(ts) if ts else datetime.datetime.now(datetime.timezone.utc)
    out = {"got": got.strftime("%Y-%m-%dT%H:%MZ"), "q": pw_sig(kind, iid)}
    cs = [PW_COUNT.get((layer, (pw_pid(w) or ("",))[0])) for w in where(iid)]
    if cs and all(isinstance(c, int) for c in cs):
        out["cnt"] = sum(cs)
    return out


def pw_src_check():
    """v1.14 두 층의 원본 마지막 갱신 시각(레이어 정보 editingInfo.dataLastEditDate — 분당 요청 한도에 걸리는 값 질의가 아님) → PW_SRC.
    못 읽으면(연결·오류 응답·칸 없음·앞날) 그 층은 없음 — 예전처럼 모두 물음 · 줄에는 오류 원문 대신 갈래만(12:23 점검 낱말 없이) ·
    LOGI_PW_FORCE=1이면 읽지 않음(모두 물음 — 브랜치 시험용)"""
    if os.environ.get("LOGI_PW_FORCE", "").strip().lower() in ("1", "true", "yes"):
        log("[PortWatch 원본 갱신] 확인 안 함 — LOGI_PW_FORCE: 모두 물음")
        return
    now, out, down = datetime.datetime.now(datetime.timezone.utc), [], ""
    for layer, ko in PW_LAYER_KO.items():
        if down or time_left() < PW_RESERVE + 20:   # 뒤 자료 시간을 지킴(값 질의 처음 받기와 같은 기준) · 앞 층이 연결 안 되면 같은 서버
            out.append(f"{ko} 확인 안 함({down or '뒤 자료 시간을 남김'} — 이 층은 모두 물음)")
            continue
        try:
            d = http(PW_INFO.format(layer), params={"f": "json"}, timeout=(5, 10), tries=1).json()
            if isinstance(d, dict) and "error" in d:
                raise ValueError(f"오류 응답 {str((d.get('error') or {}).get('code', ''))[:10]}")
            ms = ((d.get("editingInfo") if isinstance(d, dict) else None) or {}).get("dataLastEditDate")
            if not isinstance(ms, (int, float)) or isinstance(ms, bool) or ms <= 0:
                raise ValueError("갱신 시각 칸 없음")
            e = datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc)
            if e > now + datetime.timedelta(hours=1):
                raise ValueError(f"앞날 갱신 시각 {e:%Y-%m-%d}")
            PW_SRC[layer] = e
            out.append(f"{ko} {e.astimezone(KST):%m-%d %H:%M}")
        except Exception as ex:
            out.append(f"{ko} 못 읽음({calm(ex)[:60]} — 이 층은 모두 물음)")
            if isinstance(ex, NetError) and ex.__cause__ is not None:
                down = "앞 층 연결 안 됨"
    log(f"[PortWatch 원본 갱신] {' · '.join(out)}(한국 시각)" + (" — 이 뒤에 받아 둔 값은 다시 묻지 않음" if PW_SRC else ""))


def pw_now_count(layer, wheres):
    """v1.14 받아 둔 값 확인용 원본 행 수 합(pw_count — 분당 한도에도 받는 가벼운 질의 · 실행에 한 번씩) · 하나라도 모르면 None ·
    연결 안 됨·요청 제한이면 그 실행은 건수 확인을 그만(PW_CNT_OFF — 갱신 시각만으로)"""
    if PW_CNT_OFF[0] or time_left() < PW_RESERVE:   # 남은 시간이 적으면 건수 확인 없이 갱신 시각만으로(뒤 자료 시간)
        return None
    tot = 0
    for w in wheres:
        try:
            n = pw_count(layer, w)
        except (PwStop, NetError) as e:
            PW_CNT_OFF[0] = calm(e)[:80]
            log(f"  받아 둔 값 확인용 건수 질의 그만 — {PW_CNT_OFF[0]} · 원본 갱신 시각만으로 판단")
            return None
        except Exception:
            return None
        if not isinstance(n, int):
            return None
        tot += n
    return tot


def pw_fresh(kind, iid, prev, prev_all=None):
    """v1.14 받아 둔 이 항목을 물을 일이 없으면 ("fresh", 값 — id·이름·stale_since·freeze·chk 뺌 · got·q·cnt) · ("freeze", 최신 날짜 — 층 원본이
    PW_SRC_DAYS일 넘게 그대로: 원본 갱신 멈춤) · ("same", 최신 날짜 — 지난 확인(chk)에서 못 쓴 값이었고 원본이 그 뒤로 그대로: v1.13처럼 '실패'), 아니면 None(물음).
    물을 일 없음 = 원본 갱신 시각을 읽음 · 받아 둔 주별 값이 있음 · 질의 꼴(q — 옛 항목은 블록 칸·기준 기간)이 같음 · 마지막으로 실제로 물은 시각(받은 시각 got
    — 옛 항목은 마지막으로 받은 날 00:00 한국 시각 — 과 못 쓴 답의 시각 chk 중 늦은 것)이 원본 갱신 시각 + PW_CACHE_SEC 뒤이고 지금보다 앞 ·
    건수 질의로 본 원본 행 수가 그때(cnt)와 같음(모르면 시각만) · fresh는 최신 날짜가 PW_OLD_DAYS일 안일 때만(넘으면 물어서 v1.13처럼 가름)"""
    layer, fields, _, where = pw_spec(kind)
    e = PW_SRC.get(layer)
    blk = prev if isinstance(prev, dict) else {}
    its = blk.get("items") if isinstance(blk.get("items"), list) else []
    o = next((x for x in its if isinstance(x, dict) and x.get("id") == iid), None)
    if e is None or o is None or not isinstance(o.get("weeks"), list) or not o["weeks"]:
        return None
    q = o.get("q")
    if q is not None and q != pw_sig(kind, iid):
        return None
    if q is None and (blk.get("fields") != fields or (prev_all or {}).get("base_period") != [BASE_FROM, BASE_TO]):
        return None   # 옛 항목(v1.13까지) — 칸·전쟁 전 기간이 같을 때만
    got = pw_ts(o.get("got")) or pw_ts(pw_since(prev, iid)[:10])
    chk = pw_ts(o.get("chk"))
    seen = max([t for t in (got, chk) if t], default=None)
    now = datetime.datetime.now(datetime.timezone.utc)
    if seen is None or seen > now + datetime.timedelta(minutes=5) or seen < e + datetime.timedelta(seconds=PW_CACHE_SEC):
        return None
    try:
        last = datetime.date.fromisoformat(str(o.get("last_date"))[:10])
    except ValueError:
        return None
    c_old = o.get("cnt") if isinstance(o.get("cnt"), int) and not isinstance(o.get("cnt"), bool) else None
    c_now = pw_now_count(layer, where(iid))
    if c_old is not None and c_now is not None and c_now != c_old:
        return None   # 원본 행 수가 달라짐 — 갱신 시각이 안 바뀌어도 다시 물음
    if now - e > datetime.timedelta(days=PW_SRC_DAYS):
        return ("freeze", last)   # 층 원본이 오래 그대로 — 그 층 모든 항목이 같은 날(해협·항만 층은 몇 분 차이로 갱신)
    if chk and (got is None or chk > got):
        return ("same", last)     # 지난 확인에서 못 쓴 값(한 달 넘게 묵음) — 원본이 그 뒤로 그대로
    if (today_kst() - last).days > PW_OLD_DAYS:
        return None
    res = {k: v for k, v in o.items() if k not in ("id", "name", "stale_since", "freeze", "chk")}
    res.update(got=got.strftime("%Y-%m-%dT%H:%MZ"), q=pw_sig(kind, iid))
    if c_now is not None:
        res["cnt"] = c_now
    return ("fresh", res)


def pw_first(kind, sts, prev=None, prev_all=None):
    """v1.6 해협·항만·적출 거점을 처음 한 번씩(v1.5와 같은 자리) — 결과는 sts[kind][항목 id]. 서버 오류로 못 받은 항목은 '실패' 없이
    '실행 끝에 다시'(pw_retry) · 블록 기록(pw_block)은 다시 받은 뒤 실행 끝에 · v1.14 prev = 이전 블록(원본이 그대로면 받아 둔 값 — pw_fresh)"""
    _, _, items, _ = pw_spec(kind)
    log(f"[{LABELS[kind]}]")
    sts[kind] = {}
    PW_FLOOR[0] = PW_RESERVE
    try:
        pw_first_items(kind, items, sts, prev, prev_all)
    finally:
        PW_FLOOR[0] = 0


def pw_first_items(kind, items, sts, prev=None, prev_all=None):
    layer = pw_spec(kind)[0]
    chk = {}
    for iid, _ in items:   # v1.14 원본이 그대로인 항목은 값 질의 없이(PortWatch 분당 요청 한도에 걸리지 않게)
        try:
            chk[iid] = pw_fresh(kind, iid, prev, prev_all)
        except Exception as e:   # 확인 중 뜻밖의 오류 — 그 항목은 예전처럼 물음
            log(f"  받아 둔 값 확인 중 오류 — 예전처럼 물음: {calm(e)[:80]}")
            chk[iid] = None
    nf = sum(1 for v in chk.values() if v and v[0] == "fresh")
    fz = [v[1] for v in chk.values() if v and v[0] == "freeze"]
    ns = sum(1 for v in chk.values() if v and v[0] == "same")
    if nf or fz or ns:
        e = PW_SRC[layer].astimezone(KST)
        parts = ([f"{nf}곳은 받아 둔 값이 최신(다시 묻지 않음)"] if nf else []) + (
            [f"{len(fz)}곳은 원본 갱신이 {PW_SRC_DAYS}일 넘게 없어 이전 값으로 표시(원본 갱신 멈춤 · 최신 날짜 {max(fz):%m-%d} · 다시 묻지 않음)"] if fz else []) + (
            [f"{ns}곳은 지난 확인에서 한 달 넘게 묵은 값 그대로(다시 묻지 않음)"] if ns else [])
        log(f"  원본이 {e:%m-%d %H:%M} 갱신 뒤로 그대로 — " + " · ".join(parts)
            + ("" if nf + len(fz) + ns == len(items) else f" · 나머지 {len(items) - nf - len(fz) - ns}곳은 물음"))
    for iid, name in items:
        st = sts[kind][iid] = {"res": None, "err": "", "n": 0, "busy": False, "gap": False}
        c = chk.get(iid)
        if c and c[0] == "fresh":
            st.update(res=c[1], fresh=True)
            PW_FRESH_N[0] += 1
            continue
        if c and c[0] == "freeze":   # 값 질의 없이 이전 값(pw_block — 실패 줄 없이 · 7일 넘는 날 한 번 '오래된 이전 값')
            st.update(err=f"PortWatch 원본 갱신 멈춤 — 최신 날짜 {c[1]} 뒤로 새 값 없음(다시 묻지 않음)", freeze=True)
            PW_FREEZE.setdefault(kind, {})[name] = c[1].isoformat()
            PW_FRESH_N[0] += 1
            continue
        if c and c[0] == "same":   # v1.14 지난 확인과 같은 못 쓴 값 — 묻지 않고 v1.13처럼 '실패'(이미 알렸으면 pw_block이 조용히)
            st.update(err=f"{name}: 최신 날짜 {c[1]} — 한 달 넘게 새 값 없음(원본이 지난 확인 뒤로 그대로 · 다시 묻지 않음)", same=True)
            PW_FRESH_N[0] += 1
            if not pw_told(kind, iid):
                log(f"  {name}: 실패 — {st['err']}")
            continue
        if not PW_DOWN and time_left() < PW_RESERVE and not pw_cached(kind, iid):   # 뒤 자료 시간을 남김 — 이 항목은 실행 끝에
            st.update(err="뒤 자료 시간을 남기려고 처음에 묻지 않음", busy=True, defer=True)
            log(f"  {name}: 뒤 자료 시간을 남기려고 지금은 묻지 않음 — 실행 끝에 다시")
            continue
        st["at"] = time.monotonic()
        if pw_once(kind, iid, name, st):
            log(pw_line(name, st["res"]))
        elif st.get("freeze"):   # v1.14 다시 물어도 받아 둔 값과 같은 옛 날짜
            log(f"  {name}: 이번 실행 못 받음 — {st['err']} · 이전 값")
        elif st["busy"]:
            st["defer"] = True
            log(f"  {name}: {st['err']} — 실행 끝에 다시")
        elif not st["gap"] and not pw_told(kind, iid):   # v1.7 원본에 자료 없음은 다시 묻지 않고, 줄은 pw_block이 한 번(이전 값 나이를 보고
            log(f"  {name}: 실패 — {st['err']}")               # 조용히 또는 '실패') · v1.8 이미 알린 항목도 줄은 pw_block이 조용히
        time.sleep(0.5)


def pw_cached(kind, iid):
    """v1.6 이 항목의 질의를 이번 실행에서 모두 받아 둠(PW_ROWS — 제벨알리 = 두바이) — 요청 없이 값을 만들 수 있음.
    v1.7 원본에 자료 없다고 받은 질의(PW_GAP)도 받은 것(요청 없이 PwGap·나머지 항만만)"""
    layer, _, _, where = pw_spec(kind)
    return all((layer, w) in PW_ROWS or (layer, w) in PW_GAP for w in where(iid))


def pw_since(prev, iid):
    """v1.6 이 항목 값을 마지막으로 새로 받은 날(다시 받기 순서 — 값 없음 '' → 오래된 것부터)"""
    blk = prev if isinstance(prev, dict) else {}
    its = blk.get("items") if isinstance(blk.get("items"), list) else []
    o = next((x for x in its if isinstance(x, dict) and x.get("id") == iid), None)
    return "" if o is None else str(o.get("stale_since") or blk.get("stale_since") or blk.get("fetched") or "")


def pw_retry(sts, prev_all):
    """v1.6 처음에 서버 오류로 못 받은 PortWatch 항목만 — 다른 자료를 다 받은 뒤, 남은 시간 동안 다시(항목마다 한 실행 최대 PW_TRIES번 ·
    값 없음 → 오래 이전 값인 것부터 한 바퀴씩 · 남은 시간이 PW_MIN_LEFT초보다 적으면 멈춤 · 연결이 끊기면 멈춤).
    v1.7 '[PortWatch 다시 받기]' 머리 줄을 썼으면 True(pw_gap_note가 머리 줄을 따로 쓸지)"""
    names = {k: dict(pw_spec(k)[2]) for k in sts}
    todo = [(k, i) for k in sts for i, st in sts[k].items() if st["res"] is None and st.get("defer")]
    if not todo:
        return False
    if PW_DOWN:
        log(f"[PortWatch 다시 받기] 건너뜀 — {PW_DOWN}")
        return True
    mine = list(todo)
    todo.sort(key=lambda x: pw_since(prev_all.get(x[0]), x[1]))
    lead, follow = {}, []   # 같은 질의(제벨알리 항만 = 두바이 거점)는 앞 항목만 묻고 결과를 나눔
    for k, i in list(todo):
        q = (pw_spec(k)[0], tuple(pw_spec(k)[3](i)))
        if q in lead:
            follow.append((k, i, lead[q]))
            todo.remove((k, i))
        else:
            lead[q] = (k, i)
    t0, n0, got, stop, slow = time.monotonic(), PW_NREQ[0], 0, "", 0
    log(f"[PortWatch 다시 받기] 처음에 서버 오류로 못 받은 {len(todo) + len(follow)}곳 — 남은 시간 {max(0, time_left()):.0f}초 안에서 항목마다 최대 {PW_TRIES}번까지")
    while todo and not stop:
        nxt = []
        for k, i in todo:
            st = sts[k][i]
            wait = st.get("at", -1e9) + PW_GAP_SAME - time.monotonic()   # 같은 질의를 잇달아 보내지 않음(남은 항목이 적을 때)
            if wait > 0 and not PW_DOWN:
                time.sleep(min(wait, max(0.0, time_left() - PW_MIN_LEFT)))
            if PW_DOWN or time_left() < PW_MIN_LEFT:
                stop = PW_DOWN or "이번 실행 시간이 모자람"
                break
            layer, _, _, where = pw_spec(k)
            cost = sum(PW_DUR.get((layer, w), 15) for w in where(i)   # 아직 안 물은 질의는 15초로 어림(v1.7 원본에 없는 질의는 묻지 않음)
                       if (layer, w) not in PW_ROWS and (layer, w) not in PW_GAP)
            if time_left() < cost + 5:   # 남은 질의가 지난번만큼 걸리면 못 끝냄(상하이 약 60초) — 이번 실행은 이 항목 그만, 다른 항목 먼저
                slow += 1
                continue
            st["at"] = time.monotonic()
            ok = pw_once(k, i, names[k][i], st)
            if ok:
                got += 1
                log(pw_line(names[k][i], st["res"]) + f" · {st['n']}번째에 받음")
            elif st.get("freeze"):
                log(f"  {names[k][i]}: 이번 실행 못 받음 — {st['err']} · 이전 값")
            elif st["busy"] and st["n"] < PW_TRIES:
                nxt.append((k, i))
            time.sleep(0.5)
        else:
            todo = nxt
    for k, i, (lk, li) in follow:
        src, st = sts[lk][li], sts[k][i]
        if src["res"] is not None and pw_freeze_chk(k, i, names[k][i], st, src["res"].get("last_date")):
            log(f"  {names[k][i]}: 이번 실행 못 받음 — {st['err']} · 이전 값 · {names[lk][li]}와 같은 질의")
        elif src["res"] is not None:
            st.update(res=src["res"], err="", busy=False, **pw_stamp(k, i))
            got += 1
            log(pw_line(names[k][i], st["res"]) + f" · {names[lk][li]}와 같은 질의")
        else:
            st.update(err=src["err"], busy=src["busy"], gap=src.get("gap", False), down=src.get("down", False), n=max(st["n"], src["n"]))
    left = [i for k, i in mine if sts[k][i]["res"] is None]
    log(f"  PortWatch 다시 받기: 받음 {got}곳 · 못 받음 {len(left)}곳 · 요청 {PW_NREQ[0] - n0}번 · {time.monotonic() - t0:.0f}초"
        + (f" · 멈춤({stop})" if stop else "") + (f" · 오래 걸려 남은 시간에 못 끝낼 {slow}곳은 그만" if slow else ""))
    return True


def pw_gap_note(sts, head=True):
    """v1.7 다시 받기 뒤 한 줄 — 원본에 자료 없어 다시 묻지 않은 항목·일부 항만만 쓴 항목('실패'·[WARN] 없이 · 항목 줄은 pw_block이).
    head = 다시 받기 머리 줄이 없었음 — 이 줄과 pw_block 항목 줄이 앞 자료(부산 입항 선박) 머리 밑에 붙지 않게 머리 줄을 씀"""
    gp, part, nt = [], [], 0
    for k in PW_KINDS:
        nm = dict(pw_spec(k)[2])
        for i, st in (sts.get(k) or {}).items():
            if st["res"] is None and st.get("gap"):
                gp.append(nm[i])
                nt += bool(pw_told(k, i))   # v1.8 그중 이미 알린 곳
            elif st["res"] is not None and st["res"].get("partial"):
                part.append(f"{nm[i]}({'·'.join(st['res']['partial'])} 뺌)")
    if gp or part:
        if head:
            log("[PortWatch 원본에 자료 없음]")
        log("  PortWatch 원본에 자료 없음" + (f" {len(gp)}곳(이번 실행은 다시 묻지 않음{f' · {nt}곳은 이미 알림' if nt else ''}): {'·'.join(gp)}"
                                           if gp else "")
            + ((" · " if gp else " — ") + f"일부 항만만 씀: {', '.join(part)}" if part else ""))


def gap_told_load(prev_all):
    """v1.8 지난 실행의 gap_told — {"블록:항목": {"since": 날짜, "at": 날짜}} 모양이 맞는 것만(손상된 기록은 버림 — 다시 한 번 알릴 뿐).
    v1.9 뜻은 'PortWatch 오래된 이전 값·값 없음 알린 기록'(까닭과 상관없이 — 칸 이름은 그대로)"""
    g = prev_all.get("gap_told")
    if not isinstance(g, dict):
        return {}
    day = re.compile(r"\d{4}-\d{2}-\d{2}")
    return {k: {"since": v["since"], "at": v["at"]} for k, v in g.items()
            if isinstance(k, str) and ":" in k and isinstance(v, dict)
            and all(isinstance(v.get(f), str) and day.fullmatch(v[f]) for f in ("since", "at"))}


def gap_told_at(told0, key, item, since):
    """v1.8 이 항목('블록:항목' 또는 블록째 '블록:')을 since부터의 이 기간에 이미 알렸으면 알린 날, 아니면 '' — since가 다르면 새 기간"""
    for k in (f"{key}:{item}", f"{key}:"):
        t = told0.get(k)
        if since and isinstance(t, dict) and t.get("since") == str(since):
            return t["at"]
    return ""


def gap_seen_load(prev_all):
    """v1.8 지난 실행의 gap_seen — {"블록:항목": since}(이 이전 값 기간에 원본 자료 없음으로 가려진 적 있는 항목) 모양이 맞는 것만"""
    g = prev_all.get("gap_seen")
    day = re.compile(r"\d{4}-\d{2}-\d{2}")
    return ({k: v for k, v in g.items() if isinstance(k, str) and ":" in k and isinstance(v, str) and day.fullmatch(v)}
            if isinstance(g, dict) else {})


def prev_run_day(prev_all):
    """v1.8 지난 실행 날 = 블록 fetched 중 가장 늦은 날(실행마다 관세청·KCCI 등 받은 블록이 오늘로 · 하나도 못 받은 실행이면 그보다 앞 날 —
    그때는 '지난 실행에 이미 알림'을 덜 보게 되어 한 번 더 알리는 쪽) · 날짜가 아닌 값(2026-11-31 등 손상)·오늘보다 늦은 날은 빼고(손상된 값으로
    멈추거나 이미 알린 것으로 보지 않게)"""
    ds = []
    for k, b in prev_all.items():
        d = b.get("fetched") if k in LABELS and isinstance(b, dict) else None
        if isinstance(d, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
            try:
                ds.append(datetime.date.fromisoformat(d))
            except ValueError:
                pass
    ds = [d for d in ds if d <= today_kst()]
    return max(ds) if ds else None


def over_on(day, since, lim):
    """v1.8 day에 since부터의 이전 값·값 없음이 이미 기준일(lim)을 넘었음 — 날짜를 모르면 아님(알리는 쪽)"""
    try:
        return bool(day and since) and (day - datetime.date.fromisoformat(str(since)[:10])).days > lim
    except ValueError:
        return False


def told_pday(prev_all):
    """v1.9 기록 표시(told_all)가 없는 옛 파일(v1.8·v1.7)이면 지난 실행 날(prev_run_day) — 그 실행이 이미 알린 항목을 기록으로 옮김 ·
    v1.9 파일이면 None(기록으로만)"""
    return None if prev_all.get(TOLD_ALL) is True else prev_run_day(prev_all)


def pw_told_at(told0, pday, key, item, since):
    """v1.9 이 PortWatch 항목('블록:항목' · 블록째 값 없음은 item '')을 since부터의 이 기간에 이미 알렸으면 알린 날, 아니면 '' — 까닭과
    상관없이 기록(gap_told)으로. 옛 파일에서 처음 넘어올 때만(pday) 지난 실행 날 이미 기준일을 넘었으면 그 실행이 알린 것으로(v1.7은 모두 ·
    v1.8은 원본 자료 없음이 아닌 것을 매일 알림 — v1.8이 알린 원본 자료 없음은 기록에 있음)"""
    return gap_told_at(told0, key, item, since) or (pday.isoformat() if over_on(pday, since, STALE_ALERT.get(key, 7)) else "")


def pw_told_prev(prev_all, fs_old, told0):
    """v1.8 지난 실행까지 이미 알린 PortWatch 항목 → PW_TOLD (블록, id) → (알린 날, since) — 이번 실행 항목 줄을 조용히 쓸지(pw_told).
    since는 실패 표시와 같은 규칙: 이전 값 항목 = 항목 stale_since 또는 블록 stale_since, 이전 값이 없는 항목 = failed_since
    (항목 또는 블록째). v1.9 까닭과 상관없이 pw_told_at(기록 · 기록 표시 없는 옛 파일이면 지난 실행이 이미 알린 것도)"""
    out = {}
    pday = told_pday(prev_all)
    for kind in PW_KINDS:
        blk = prev_all.get(kind) if isinstance(prev_all.get(kind), dict) else None
        its = blk.get("items") if blk and isinstance(blk.get("items"), list) else []
        old = {x.get("id"): x for x in its if isinstance(x, dict)}
        for iid, name in pw_spec(kind)[2]:
            s = ((old[iid].get("stale_since") or blk.get("stale_since")) if iid in old else
                 fs_old.get(f"{kind}:{name}") or fs_old.get(kind))
            at = pw_told_at(told0, pday, kind, name, s)
            if at:
                out[(kind, iid)] = (at, str(s))
    return out


def customs_pday(prev_all):
    """v1.10 관세청 기록 표시(told_customs)가 없는 옛 파일(v1.9 이하)이면 지난 실행 날 — 그 실행이 이미 알린(기준일을 넘은) 것을 기록으로 옮김"""
    return None if prev_all.get(TOLD_CUSTOMS) is True else prev_run_day(prev_all)


def customs_told_prev(prev_all, fs_old, told0):
    """v1.10 지난 실행까지 이미 알린 관세청 자료 → {블록: (알린 날, since)} — since는 실패 표시와 같은 규칙(이전 값 = 블록 stale_since,
    이전 값이 없으면 failed_since) · 기록(gap_told '블록:') 또는 옛 파일에서 처음 넘어올 때 지난 실행 날 이미 기준일을 넘었으면(pw_told_at)"""
    out, pday = {}, customs_pday(prev_all)
    for key in ONCE_KEYS:
        blk = prev_all.get(key) if isinstance(prev_all.get(key), dict) else None
        s = blk.get("stale_since") if blk else fs_old.get(key)
        at = pw_told_at(told0, pday, key, "", s) if s else ""
        if at:
            out[key] = (at, str(s))
    return out


def mof_load(pc):
    """v1.13 지난 실행의 dgk_conn.mof — {"since": 날짜, "at": 날짜(알렸으면)} 모양이 맞을 때만(손상된 기록은 버림 — 다시 한 번 알릴 뿐)"""
    t = pc.get("mof") if isinstance(pc, dict) else None
    day = re.compile(r"\d{4}-\d{2}-\d{2}")
    if not (isinstance(t, dict) and isinstance(t.get("since"), str) and day.fullmatch(t["since"])):
        return {}
    out = {"since": t["since"]}
    if isinstance(t.get("at"), str) and day.fullmatch(t["at"]):
        out["at"] = t["at"]
    return out


def calm(e):
    """v1.10 조용한 줄에 쓰는 오류 글 — 12:23 점검이 읽는 낱말(…Error·ERROR·FATAL·Traceback·'실패')을 뺀 갈래만"""
    t = re.sub(r"[A-Za-z_]*(?:Error|Exception|ERROR|FATAL|Traceback)[A-Za-z0-9_]*:?", "오류", str(e)[:200])
    for w in ("Error", "ERROR", "FATAL", "Traceback"):   # 낱말 사이에 붙은 것까지(…Error503·Errors 등) — 남김없이
        t = t.replace(w, "오류")
    return t.replace("실패", "못 받음").strip() or "오류"


def customs_quiet(key, prev, fs_old):
    """v1.10 관세청 자료를 이번에 못 받았을 때 알릴 일이 아니면 조용한 꼬리 글, 알릴 날이면 '' — ① 이전 값이 기준일 안 ② 같은 기간에 이미
    알림(ONCE_TOLD — 이전 값·값 없음). 날짜를 못 읽으면 알림('')"""
    lim, t = STALE_ALERT.get(key, 10), ONCE_TOLD.get(key)
    if prev:
        s = str(prev.get("stale_since") or prev.get("fetched") or today_kst().isoformat())
        if t and t[1] == s:
            return f"이전 값({s[5:10]} 받은 값 · 기준 {lim}일 넘음 · {t[0][5:10]}에 알림)"
        try:
            n = (today_kst() - datetime.date.fromisoformat(s[:10])).days
        except ValueError:
            return ""
        return f"이전 값({s[5:10]} 받은 값 · 기준 {lim}일 안)" if n <= lim else ""
    s = fs_old.get(key)
    return f"값 없음({s[5:10]}부터 · {t[0][5:10]}에 알림)" if s and t and t[1] == s else ""


def pw_told(kind, iid):
    """v1.8 이 항목을 이미 알렸음(PW_TOLD) → (알린 날, since) 또는 None"""
    return PW_TOLD.get((kind, iid))


def pw_quiet(kind, prev, iid, st):
    """v1.6 끝까지 못 받았어도 알릴 일이 아님 — 서버 오류(또는 처음에 묻지 못함)이고 이전 값이 기준일(STALE_ALERT · PortWatch 7일) 안.
    12:23 점검이 '실패'·[WARN] 줄로 알리므로 이때는 그 낱말 없이 씀(기준일을 넘으면 '오래된 이전 값' 실패 표시가 따로 알림).
    v1.7 원본에 자료 없음(gap)은 서버가 받은 답이라 그 뒤 연결이 끊기거나 다른 층이 막혀도 이전 값 나이로만 가름"""
    if not st.get("gap") and (PW_DOWN or pw_spec(kind)[0] in PW_ALLBAD | set(PW_LAYER_STOP) or not (st.get("busy") or st.get("n") == 0)):
        return False   # 연결 안 됨·요청 제한·권한·한 번도 못 받음은 v1.5처럼 '실패'(알림)
    d = pw_since(prev, iid)
    try:
        return (today_kst() - datetime.date.fromisoformat(d[:10])).days <= STALE_ALERT.get(kind, 7)
    except ValueError:
        return False


def pw_block(kind, st_k, prev):
    """v1.6 pw_first·pw_retry 결과 → 블록(못 받은 항목은 이전 값 + stale_since, 이전 값도 없으면 값 없음) — run_block이 실행 끝에 부름.
    끝까지 서버 오류로 못 받은 항목은 여기서 '실패' 줄(처음 줄에는 '실행 끝에 다시'만 썼으므로).
    v1.7 원본에 자료 없는 항목(gap)도 줄은 여기서 한 번(이전 값이 7일 안이면 조용히) · 블록 gap = 그 이름 목록(이번 실행 기준 —
    '오래된 이전 값' 실패 표시의 까닭 · 없으면 칸 없음) · 블록이 모두 이전 값이면 예외의 gap·why로 run_block에 넘김.
    v1.8 지난 실행까지 이미 알린 항목(PW_TOLD — 같은 이전 값 기간)은 못 받은 까닭과 상관없이 '실패' 없이 한 줄 · 조용한 항목으로 셈
    (이전 값이 없으면 told_bad — 블록이 이것과 조용한 이전 값뿐이면 PwKept)"""
    _, fields, items, _ = pw_spec(kind)
    items0 = (prev or {}).get("items")
    old = {x.get("id"): x for x in (items0 if isinstance(items0, list) else []) if isinstance(x, dict)}
    out, bad, kept, quiet, gap, told_bad, frz, tkl = [], [], [], [], [], [], [], []
    layer = pw_spec(kind)[0]
    lim = STALE_ALERT.get(kind, 7)
    for iid, name in items:
        st = st_k.get(iid) or {"res": None, "err": "받지 않음", "n": 0, "busy": False}
        if st["res"] is None and pw_cached(kind, iid) and not st.get("freeze"):   # 같은 질의를 다른 항목이 받아 둠(제벨알리 = 두바이) — 요청 없이
            try:
                it = pw_item(layer, pw_spec(kind)[3](iid), fields, name)
                if not pw_freeze_chk(kind, iid, name, st, it["last_date"]):   # v1.14 받아 둔 값과 같은 옛 날짜면 원본 갱신 멈춤
                    st.update(res=it, err="", busy=False, gap=False, **pw_stamp(kind, iid))
                    log(pw_line(name, st["res"]) + " · 받아 둔 같은 질의로")
            except PwGap as e:   # v1.7 받아 둔 답이 '원본에 자료 없음'
                st.update(err=str(e)[:150], busy=False, gap=True)
            except PwOld as e:
                if not pw_freeze_chk(kind, iid, name, st, e.last):
                    pw_mark_chk(kind, iid, st)
                    st["err"] = str(e)[:150]
            except Exception:
                pass
        if st["res"] is not None:   # v1.14 값을 받은 항목은 got·q·cnt(pw_stamp) · 받아 둔 값을 쓴 항목은 그 값에 이미 있음
            out.append({"id": iid, "name": name, **st["res"],
                        **({} if st.get("fresh") else {k: st[k] for k in ("got", "q", "cnt") if k in st})})
            continue
        tk = pw_told(kind, iid)
        if tk:   # v1.8 이미 알림(같은 이전 값 기간) — 12:23 점검이 다시 알리지 않게 '실패'·[WARN] 없이 · 실패 표시에서도 뺌(main)
            tkl.append(name)
            if st.get("gap"):
                gap.append(name)
            if st.get("freeze"):   # v1.14 알린 뒤에도 까닭은 원본 갱신 멈춤
                frz.append(name)
            why = "PortWatch 연결 안 됨" if st.get("down") else st["err"]   # v1.9 오류 원문(…Error)은 12:23 점검이 오류로 읽어 갈래만
            if st.get("defer") and not st.get("gap"):   # 서버 오류로 끝까지 못 받음(원본 자료 없음으로 못 가린 날)
                why += f" ({st['n']}번 시도)" if st["n"] else " (묻지 못함)"
            try:
                late = (today_kst() - datetime.date.fromisoformat(tk[1][:10])).days > lim
            except ValueError:
                late = True
            log(f"  {name}: 이번 실행 못 받음 — {why} · "
                + (f"이전 값({pw_since(prev, iid)[5:10]} 받은 값" if iid in old else f"값 없음({tk[1][5:10]}부터")
                + (f" · 기준 {lim}일 넘음" if late else "") + f" · {tk[0][5:10]}에 알림)")
            (quiet if iid in old else told_bad).append(name)
        elif st.get("freeze") and iid in old:   # v1.14 원본 갱신 멈춤 — 실패 줄 없이(줄은 pw_first_items가 한 번 · 7일 넘는 날 한 번 '오래된 이전 값')
            quiet.append(name)
            frz.append(name)
        elif st.get("gap"):   # v1.7 원본에 자료 없음 — 다시 묻지 않은 항목 · 줄은 여기서 한 번
            gap.append(name)
            since = pw_since(prev, iid)[5:10] if iid in old else ""
            if iid in old and pw_quiet(kind, prev, iid, st):
                quiet.append(name)
                log(f"  {name}: 이번 실행 못 받음 — {st['err']} · 이전 값({since} 받은 값)")
            else:
                log(f"  {name}: 실패 — {st['err']} · " + (f"이전 값({since} 받은 값 · 기준 {lim}일 넘음)" if iid in old else "값 없음"))
        elif st.get("defer"):   # 처음 줄에 '실행 끝에 다시'라고 쓴 항목 — 끝까지 못 받은 까닭(마지막 오류)
            tried = f"{st['n']}번 시도" if st["n"] else "묻지 못함"
            if iid in old and pw_quiet(kind, prev, iid, st):
                quiet.append(name)
                log(f"  {name}: 이번 실행 못 받음 — {st['err']} ({tried}) · 이전 값({pw_since(prev, iid)[5:10]} 받은 값)")
            else:
                log(f"  {name}: 실패 — {st['err']} ({tried}) · {'이전 값' if iid in old else '값 없음'}")
        if iid in old:
            o = dict(old[iid])
            o["stale_since"] = o.get("stale_since") or (prev or {}).get("fetched") or today_kst().isoformat()
            o.pop("freeze", None)
            if st.get("freeze"):   # v1.14 원본 갱신 멈춤 — 최신 날짜(다시 받기 차례에도 '오래된 이전 값' 알림 까닭이 남게)
                o["freeze"] = PW_FREEZE.get(kind, {}).get(name) or str(o.get("last_date") or "")[:10]
            if st.get("chk"):   # v1.14 값 질의가 답했지만 못 쓴 시각·원본 행 수(원본이 그 뒤로 그대로면 다음 실행은 묻지 않음 — pw_fresh)
                o["chk"] = st["chk"]
                if st.get("cnt_now") is not None:
                    o["cnt"] = st["cnt_now"]
            out.append(o)
            kept.append(name)
        else:
            bad.append(name)
    if not [x for x in out if not x.get("stale_since")]:
        qa = quiet + told_bad   # v1.8 이미 알린 값 없음 항목도 조용한 항목(빼면 v1.7과 같음)
        e = (PwKept if qa and len(quiet) == len(kept) and len(told_bad) == len(bad) else RuntimeError)(f"모두 실패({', '.join(bad + kept)})")
        qg = [x for x in qa if x in gap]   # v1.7 run_block 줄의 까닭 · 블록 gap(이전 값 블록에 이번 실행 기준으로)
        oth = f"PortWatch {PW_DOWN or PW_LAYER_STOP.get(layer) or '서버 오류'}"   # v1.9 그 실행을 그만둔 까닭(연결 안 됨·요청 제한·권한)이 먼저
        e.why = ("PortWatch 원본 갱신 멈춤" if frz and len(frz) == len(qa) else   # v1.14 모두 원본 갱신 멈춤
                 "PortWatch 원본에 자료 없음" if qg and len(qg) == len(qa) else f"{oth}·원본에 자료 없음" if qg else oth)
        e.gap = gap
        e.quiet = isinstance(e, PwKept) and all(x in frz or x in tkl for x in qa)   # v1.14 원본 갱신 멈춤·이미 알림뿐 — '절반 이상'에서 뺌(main · 블록 pw_quiet)
        e.upd = {o["id"]: {k: o.get(k) for k in ("freeze", "chk", "cnt")} for o in out}   # v1.14 이전 값 블록 항목의 freeze·chk·cnt 칸(run_block — 없으면 지움)
        raise e
    blk = {"fields": fields, "items": out, "kept": kept, "failed": bad}
    if gap:
        blk["gap"] = gap
    return blk


# ───────────────────────── ④ Sea-Intelligence 정시율 ─────────────────────────
def glp_list(page):
    """보도자료 목록 → [(주소, 제목)] (같은 기사는 한 번, '계속 읽기' 링크 제외)"""
    out, seen = [], set()
    for m in re.finditer(r'(?is)<a[^>]+href="([^"]*press-room/\d+-[^"#?]*)"[^>]*>(.*?)</a>', page):
        u, t = m.group(1), clean(m.group(2))
        if not t or t.lower().startswith("continue reading") or u in seen:
            continue
        seen.add(u)
        out.append((u if u.startswith("http") else GLP_SITE + u, t))
    return out


def is_glp(title):
    return bool(re.search(r"global\s+schedule\s+reliability", title, re.I))


def parse_glp(page, title=""):
    """GLP 월간 보도자료 → (자료 달 YYYY-MM, 정시율 %, 늦은 배 평균 지연 일 또는 None). 못 읽으면 ValueError
    기사 제목 다음 본문의 전 세계 수치 첫 문장 — 'In August 2025, global industry schedule reliability … to 65.3%' ·
    '… in July 2026 to 56.4%' · '… taking the May 2026 figure to 64.7%' · '… dropping the August figure to 49.9%' ·
    'the January 2025 score of 51.5%'(선사·얼라이언스 문장, 제목·'Press Room' 머리는 뺌). 달 = 'the <달> (연도) figure/score'
    또는 'in <달> <연도>'('since March 2026' 같은 다른 달은 안 봄 · 연도가 없으면 발행일로 — 발행 달보다 뒤면 작년).
    지연 = 그 뒤 몇 문장 안의 'average delay … to/at <일> days'. 제목의 숫자는 쓰지 않음('65%-68%' 같은 범위가 있음)"""
    pm = (re.search(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})', page)
          or re.search(r'property="datePublished"\s+content="(\d{4}-\d{2}-\d{2})', page)
          or re.search(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})', page)
          or re.search(r'property="dateModified"\s+content="(\d{4}-\d{2}-\d{2})', page))
    if not pm:
        raise ValueError("발행일 없음")
    pub = datetime.date.fromisoformat(pm.group(1))
    body = clean(re.sub(r"(?is)<(script|style|head|nav|header|footer)[^>]*>.*?</\1>", " ", page))
    i = body.find(title[:30]) if title else -1
    if i < 0:
        i = max(body.lower().find("published issue"), 0)
    sents = re.split(r"(?<=[.!?;])\s+", body[i:i + 4000])   # 기사 앞부분만(옆·아래 다른 기사 소개 제외)
    mon = "|".join(MONTHS)
    ym = rel = None
    k = 0
    for k, snt in enumerate(sents):
        if re.search(r"press room|published issue|carrier|alliance|gemini", snt, re.I):
            continue
        if not re.search(r"schedule reliability|figure|score", snt, re.I):
            continue
        v = re.search(r"\b(?:to|of|reached|at)\s+(\d{2}(?:\.\d+)?)\s?%(?!\s?[-‑–]\s?\d)", snt)   # '65%-68%' 범위는 안 읽음
        m = (re.search(r"\bthe\s+(" + mon + r")(?:\s+(20\d\d))?\s+(?:figure|score)\b", snt, re.I)
             or re.search(r"\bin\s+(" + mon + r")\s+(20\d\d)\b", snt, re.I))
        if v and m:
            mo = MONTHS.index(m.group(1).lower()) + 1
            yr = int(m.group(2)) if m.group(2) else (pub.year if mo <= pub.month else pub.year - 1)
            ym, rel = f"{yr}-{mo:02d}", float(v.group(1))
            break
    delay = None
    for snt in sents[k:k + 8] if ym else []:
        d = re.search(r"\b(?:to|at)\s+(\d{1,2}\.\d+)\s+days", snt)
        if d and re.search(r"average delay", snt, re.I) and not re.search(r"carrier|alliance|gemini", snt, re.I):
            delay = float(d.group(1))
            break
    if ym is None or not 15 <= rel <= 95:
        raise ValueError(f"전 세계 정시율 문장을 못 찾음({rel})")
    if not (pub - datetime.timedelta(days=130)).isoformat()[:7] <= ym <= pub.isoformat()[:7]:
        raise ValueError(f"자료 달 {ym}이 발행일 {pub}와 맞지 않음")
    if delay is not None and not 1 <= delay <= 20:
        delay = None
    return ym, rel, delay


def fetch_glp(prev):
    """목록에서 'Global Schedule Reliability' 기사 중 아직 안 읽은 것만 읽음(처음엔 둘째 쪽까지 — 지난 2년, 한 번에 GLP_MAX_FETCH건까지)"""
    m0, s0, f0 = (prev or {}).get("months"), (prev or {}).get("skip"), (prev or {}).get("fmt_skip")
    old = {r[0]: r for r in (m0 if isinstance(m0, list) else []) if isinstance(r, list) and len(r) >= 4 and isinstance(r[0], str)}
    skip = [u for u in (s0 if isinstance(s0, list) else []) if isinstance(u, str)]   # 쓰지 않는 기사(같은 달 중복·보관 기간 지남) — 다시 받지 않음
    fmt = {u: v for u, v in (f0 if isinstance(f0, dict) else {}).items() if isinstance(u, str)}   # 형식 다름 {주소: 읽는 규칙 판}
    known = {r[3] for r in old.values()} | set(skip) | {u for u, v in fmt.items() if v == GLP_PARSER}   # 규칙 판이 바뀌면 다시 읽음
    arts = glp_list(http(GLP_LIST).text)
    if not arts:
        raise RuntimeError("보도자료 목록을 못 읽음")
    if len(old) < 10:
        try:
            arts += glp_list(http(GLP_LIST, params={"start": 100}).text)
        except Exception as e:
            log(f"  정시율 목록 둘째 쪽 실패: {str(e)[:120]}")
    todo = list(dict.fromkeys((u, t) for u, t in arts if is_glp(t) and u not in known))
    if len(todo) > GLP_MAX_FETCH:
        log(f"  정시율: 새 기사 {len(todo)}건 중 {GLP_MAX_FETCH}건만 읽음 — 나머지는 다음 실행에서")
        todo = todo[:GLP_MAX_FETCH]
    new = dict(old)
    for n, (url, title) in enumerate(todo):
        if time_left() < 30:
            log(f"  정시율: 시간이 모자라 새 기사 {len(todo) - n}건은 다음 실행에서")
            todo = todo[:n]
            break
        try:
            page = http(url).text
        except Exception as e:
            log(f"  정시율 기사 받기 실패({title[:50]}): {str(e)[:120]}")   # 일시 오류 — 다음 실행에서 다시
            continue
        try:
            ym, rel, delay = parse_glp(page, title)
        except ValueError as e:
            log(f"  정시율 기사 형식 다름({title[:50]}): {str(e)[:120]} — 건너뜀(읽는 규칙 판 {GLP_PARSER})")
            fmt[url] = GLP_PARSER
            continue
        fmt.pop(url, None)
        if ym in new and new[ym][3] != url:
            log(f"  정시율 {ym}: 이미 다른 기사로 있음 — 그대로 둠({title[:50]})")
            skip.append(url)
            continue
        new[ym] = [ym, rel, delay, url]
        log(f"  정시율 {ym}: {rel}% · 늦은 배 평균 지연 {delay if delay is not None else '―'}일 ({title[:60]})")
        time.sleep(1)
    if not new:
        raise RuntimeError("정시율 기사를 하나도 못 읽음")
    keys = sorted(new)
    for k in keys[:-GLP_KEEP]:   # 보관 기간(최근 GLP_KEEP달)이 지난 달 — 기사 주소를 skip에 넣어 다시 받지 않게
        if len(new[k]) > 3 and new[k][3] not in skip:
            skip.append(new[k][3])
    months = [new[k] for k in keys[-GLP_KEEP:]]
    log(f"  정시율: {len(months)}달 · {months[0][0]}~{months[-1][0]} · 새로 읽은 기사 {len(todo)}건")
    gap = (today_kst() - datetime.date.fromisoformat(months[-1][0] + "-01")).days
    if gap > GLP_STALE_DAYS:   # 매달 말 전달 자료가 나옴 — 한 달 넘게 밀리면 기사 형식·제목이 바뀌었을 수 있음
        raise RuntimeError(f"가장 최근 달이 {months[-1][0]} — {gap}일째 새 달을 못 읽음(정시율 기사 제목·형식 확인)")
    return {"months": months, "skip": skip[-200:], "fmt_skip": dict(list(fmt.items())[-100:])}


# ───────────────────────── ⑤·⑥ 공공데이터포털 오픈 API(v1.2) ─────────────────────────
def dgk_mask(s):
    """오류 글에서 인증키 가림 — 요청 주소(serviceKey=…)가 연결 오류 글에 그대로 들어감"""
    s = re.sub(r"(?i)(service_?key=)[^&\s'\"<>]+", r"\1***", str(s))
    k = os.environ.get(DGK_KEY_ENV, "").strip()
    for f in sorted({k, quote(k, safe=""), quote_plus(k)} - {""}, key=len, reverse=True):
        s = s.replace(f, "***")
    return s


def dgk_org(url):
    """오픈 API 주소의 기관 번호 — https://apis.data.go.kr/1220000/… → '1220000'(관세청) · '1192000'(해수부)"""
    m = re.match(r"https?://[^/]+/(\d+)/", url)
    return m.group(1) if m else url


def dgk_root(url, params, label, empty_codes=(), tries=2, gap=5, stat=None, quick=0, timeout=(15, 90)):
    """오픈 API 한 번 — XML 뿌리. 연결 오류·5xx·시간 초과는 NetError(그 기관의 남은 자료는 이번 실행에서 건너뜀 — DGK_DOWN,
    기관이 다르면 계속 물음), 인증키 오류는 DGK_AUTH에 남기고 RuntimeError(키가 없으면 DGK_NOKEY), 결과 코드가 '00'이 아니면 RuntimeError.
    empty_codes의 결과 코드(예: '03' 자료 없음)는 오류가 아니라 None(빈 결과) · tries·gap·stat·quick·timeout은 http에 그대로(v1.13 해수부 선박입출항)"""
    global DGK_NOKEY
    org = dgk_org(url)
    key = os.environ.get(DGK_KEY_ENV, "").strip()
    if not key:   # v1.3 연결 시험보다 먼저 — 키가 없는 것을 서버 막힘으로 잘못 알리지 않게
        DGK_NOKEY = True
        raise RuntimeError(f"인증키 없음 — GitHub Secrets {DGK_KEY_ENV}를 이 단계(update.yml 물류 단계 env)에 넘겨야 함")
    if urlsplit(url).hostname in DGK_BLOCKED:   # v1.3 이 서버에서 연결 시험 실패 — 기다리지 않음(새 서버에서 다시 받기)
        raise NetError(DGK_BLOCKED[urlsplit(url).hostname])
    if org in DGK_DOWN:
        raise NetError(f"{DGK_DOWN[org]}에서 같은 기관 서버 연결 안 됨 — 이번 실행은 건너뜀")
    try:
        r = http(url, params={"serviceKey": key, **params}, timeout=timeout, mask=dgk_mask, tries=tries, gap=gap, stat=stat, quick=quick)
    except NetError as e:
        DGK_DOWN[org] = label
        raise NetError(dgk_mask(e)) from None
    except Exception as e:
        msg = dgk_mask(e)
        if re.search(r"SERVICE_KEY|SERVICE_ACCESS_DENIED|DEADLINE_HAS_EXPIRED|UNREGISTERED_IP|등록되지 않은", msg):
            DGK_AUTH.append(label)
            msg = "인증키 오류 — " + msg
        raise RuntimeError(msg) from None
    try:   # XML 1.0에 못 쓰는 제어 글자(배 이름 등에 섞여 옴)는 지우고 읽음 — 한 건 때문에 그 기간 전체를 못 읽지 않게
        root = ET.fromstring(re.sub(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]", b"", r.content))
    except ET.ParseError:
        raise RuntimeError(f"XML 아님: {dgk_mask(clean(r.text))[:150]}") from None
    code = (root.findtext("header/resultCode") or root.findtext(".//returnReasonCode") or "").strip()
    if code != "00":   # 공공데이터포털 게이트웨이 오류는 HTTP 200 + OpenAPI_ServiceResponse 본문으로 오기도 함
        if code in empty_codes:
            return None
        msg = dgk_mask((root.findtext("header/resultMsg") or root.findtext(".//returnAuthMsg") or root.findtext(".//errMsg") or "").strip())
        if code in DGK_AUTH_CODES:
            DGK_AUTH.append(label)
            raise RuntimeError(f"인증키 오류 — 결과 코드 {code} {msg[:100]}")
        raise RuntimeError(f"결과 코드 {code or '없음'} {msg[:100]}")
    return root


def xml_items(root):
    """<item> → {칸: 글자}(앞뒤 공백 없앰). 하위 <details><detail>…은 'details' 목록으로"""
    out = []
    for it in root.iter("item"):
        d = {c.tag: (c.text or "").strip() for c in it if c.tag != "details"}
        d["details"] = [{c.tag: (c.text or "").strip() for c in dt} for dt in it.iter("detail")]
        out.append(d)
    return out


def vol_month(v):
    """관세청 기간 '2025.01'(또는 202501) → '2025-01', 이상하면 None"""
    m = re.fullmatch(r"(20\d\d)\D?(0[1-9]|1[0-2])", (v or "").strip())
    return f"{m.group(1)}-{m.group(2)}" if m else None


def vol_odd(ser_c, tot):
    """나라 한 곳의 달 값 → 이상값(출처 입력 오류로 보이는 값)인 달 위치. 앞 12달(6달 이상) 가운데값의 VOL_ODD_X배를 넘고,
    넘친 양이 그 달 전체 가운데값(앞 12달)의 VOL_ODD_SHARE를 넘을 때 — 가운데값이 0이면(새 길) 그 달 전체 가운데값의 20%를 넘을 때만.
    (예: 26.09 인천공항→미국 항공 수출 773만 톤 · 평소 1만 톤)"""
    out = []
    for i in range(6, len(ser_c)):
        prev = sorted(ser_c[max(0, i - 12):i])
        tp = sorted(tot[max(0, i - 12):i])
        md, tmd, v = prev[len(prev) // 2], tp[len(tp) // 2], ser_c[i]
        if (md > 0 and v > VOL_ODD_X * md and v - md > VOL_ODD_SHARE * tmd) or (md == 0 and tmd > 0 and v > 0.2 * tmd):
            out.append(i)
    return out


def vol_mode(items, inbound, ports, metrics):
    """한 운송 구분(바닷길·항공)의 행 → 달 목록 + 나라별 달 값. 한국 쪽 항구는 ports의 합,
    TEU = FCL + LCL(빈 컨테이너 제외) · 톤 = 총중량 · bl = B/L 건수. 행이 없는 달·나라는 0(그 달 그 나라 화물 없음).
    이상값(vol_odd)은 저장은 그대로 두고 odd 목록에 적고, total_clean(이상값을 뺀 합)과 많은 나라 고르기에서는 뺌"""
    pk, ck = ("arvlPlcNm", "dptrPlcNm") if inbound else ("dptrPlcNm", "arvlPlcNm")
    acc, months, bad, seen_ports = {}, set(), 0, {}
    for it in items:
        ym = vol_month(it.get("yyyymm"))
        if not ym:
            bad += 1
            continue
        months.add(ym)
        pn = (it.get(pk) or "").strip()
        seen_ports.setdefault(pn, set()).add(ym)
        if pn not in ports:
            continue
        v = {"teu": (num(it.get("teuFclGcnt")) or 0) + (num(it.get("teuLclGcnt")) or 0),
             "ton": num(it.get("blWght")) or 0, "bl": num(it.get("blCnt")) or 0}
        a = acc.setdefault((it.get(ck) or "").strip() or "기타국", {}).setdefault(ym, {m: 0 for m in metrics})
        for m in metrics:
            a[m] += round(v[m] * 10)   # 0.1 단위 정수로 더함(소수 TEU를 많이 더해도 반올림이 흔들리지 않게)
    if bad:
        log(f"    기간 칸을 못 읽은 행 {bad}개 — 뺌")
    months = sorted(months)[-VOL_MONTHS:]
    if len(months) < 13:
        raise RuntimeError(f"달 수가 너무 적음({len(months)})")
    last = months[-1]
    odd_names = sorted(n for n in seen_ports if n not in ports and re.search(r"부산|감천" if "부산신항" in ports else r"인천", n)
                       and last in seen_ports[n])
    for pn in ports:   # 항구 이름이 바뀌면(관세청 표기) 부산 합계가 조용히 줄어듦 — 앞 12달에 있던 항구가 마지막 달에 없으면 실패(이전 값)
        had = seen_ports.get(pn, set())
        if had & set(months[-13:-1]) and last not in had:
            raise RuntimeError(f"마지막 달 {last}에 '{pn}' 행이 없음 — 항구 이름이 바뀌었는지 확인"
                               + (f"(새 이름 후보: {', '.join(odd_names)})" if odd_names else ""))
    if odd_names:
        log(f"    [참고] 합에 넣지 않은 비슷한 이름: {', '.join(odd_names)}")
    ser = {c: {m: [round(by.get(ym, {}).get(m, 0) / 10) for ym in months] for m in metrics} for c, by in acc.items()}
    total = {m: [round(sum(by.get(ym, {}).get(m, 0) for by in acc.values()) / 10) for ym in months] for m in metrics}   # 반올림 전 값의 합
    if not total[metrics[0]][-1]:
        raise RuntimeError(f"마지막 달 {last}에 {'·'.join(ports)} 값이 없음")
    odd, clean = [], {m: list(total[m]) for m in metrics}
    for c in sorted(ser):
        for m in metrics:
            for i in vol_odd(ser[c][m], total[m]):
                odd.append([c, months[i], m, ser[c][m][i]])
                clean[m][i] -= ser[c][m][i]
    lead = metrics[0]   # 많은 나라 고르는 기준(바닷길 TEU · 항공 톤) — 최근 12달 합(이상값 뺌)
    oddi = {(o[0], o[1]) for o in odd if o[2] == lead}
    s12 = lambda c: sum(v for ym, v in zip(months[-12:], ser[c][lead][-12:]) if (c, ym) not in oddi)
    keep = [c for c in VOL_FIXED if c in ser and any(ser[c][lead])]
    rest = sorted((c for c in ser if c not in keep and c not in VOL_SKIP and s12(c) > 0), key=lambda c: -s12(c))
    keep += rest[:VOL_TOP]
    # 지정 나라가 없어졌으면(이름 바뀜 의심) — 응답에 아예 없거나, 앞 12달 중 9달 넘게 있던 나라가 마지막 달에 0(원래 거의 0인 길은 빼고)
    miss = [c for c in VOL_FIXED if c not in ser or (not ser[c][lead][-1] and sum(1 for v in ser[c][lead][-13:-1] if v) >= 9)]
    if miss:
        log(f"    [참고] 마지막 달 {last}에 값이 없는 지정 나라: {', '.join(miss)}(나라 이름이 바뀌었으면 VOL_GROUPS 확인)")
    out = {"ports": list(ports), "metrics": list(metrics), "months": months, "total": total, "total_clean": clean, "odd": odd,
           "items": [{"c": c, **ser[c]} for c in keep], "others": max(0, len(rest) - VOL_TOP),
           "groups": [[g, [c for c in cs if c in keep]] for g, cs in VOL_GROUPS]}
    ya = f"{int(last[:4]) - 1}{last[4:]}"
    if ya in months:   # 전년 같은 달 대비 — 두 달 중 한 달이라도 이상값인 나라는 두 달 모두에서 뺌(같은 나라끼리 비교 · 목록 밖 나라도)
        out["yoy"] = {}
        for m in metrics:
            ex = sorted({o[0] for o in odd if o[2] == m and o[1] in (last, ya)})
            out["yoy"][m] = [round(sum(by.get(ym, {}).get(m, 0) for c, by in acc.items() if c not in ex) / 10) for ym in (last, ya)] + [ex]
    return out


ODD_OLD = "2000-01-01"   # v1.4 파일(odd_seen 없음)의 odd — 그동안 매일 알렸으니 오래전에 본 것으로


def prev_odd(prev, mode):
    """v1.5 이전 실행 이상값의 처음 본 날 {(나라, 달, 항목, 값): 'YYYY-MM-DD'} — odd_seen에 없고 odd에만 있으면 ODD_OLD ·
    손상된 이전 값은 빈 것으로"""
    blk = prev.get(mode) if isinstance(prev, dict) else None
    blk = blk if isinstance(blk, dict) else {}
    ok = lambda o, n: isinstance(o, list) and len(o) == n and all(isinstance(z, (str, int, float)) and not isinstance(z, bool) for z in o)
    out = {tuple(o): ODD_OLD for o in (blk.get("odd") if isinstance(blk.get("odd"), list) else []) if ok(o, 4)}
    for o in (blk.get("odd_seen") if isinstance(blk.get("odd_seen"), list) else []):
        if ok(o, 5) and isinstance(o[4], str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", o[4]):
            out[tuple(o[:4])] = o[4]
    return out


def fetch_vol(key, ds, url, carg, prev=None):
    """관세청 국가별 입항·출항 물동량 — 바닷길·항공 각각 최근 VOL_MONTHS달(한 번에 모두 옴, 쪽 나눔 없음).
    정정·취하가 지난 달에도 반영돼(매월 15일께) 매번 기간 전체를 다시 받음. prev = 이전 실행 블록(v1.5 같은 이상값은 [WARN] 한 번만)"""
    today = today_kst()
    end = today.replace(day=1)
    start = end
    for _ in range(VOL_MONTHS):
        start = (start - datetime.timedelta(days=1)).replace(day=1)
    inbound = key == "vol_in"
    out = {"dataset": ds, "carg": carg}
    for mode, flag, ports, metrics in VOL_MODES:
        root = dgk_root(url, {"strtYymm": start.strftime("%Y%m"), "endYymm": end.strftime("%Y%m"),
                              "cargTpcd": carg, "seaFlghTpcd": flag}, LABELS[key])
        items = xml_items(root)
        if not items:
            raise RuntimeError(f"{mode}: 행이 없음")
        tc = int(num(root.findtext(".//totalCount")) or 0)
        if tc and len(items) < tc:   # 지금은 한 번에 모두 옴 — 나눠 주기 시작하면 모자란 채로 저장하지 않게
            raise RuntimeError(f"{mode}: 총 {tc:,}행 중 {len(items):,}행만 받음")
        m = vol_mode(items, inbound, ports, metrics)
        last = m["months"][-1]
        gap = (today - datetime.date.fromisoformat(last + "-01")).days
        if gap > 100:   # 9월 자료는 10월 15일께 — 석 달 넘게 새 달이 없으면 갱신이 멈춘 것
            raise RuntimeError(f"{mode}: 마지막 달이 {last} — {gap}일째 새 달 없음")
        unit = {"teu": "TEU", "ton": "톤", "bl": "건"}
        seen, td = prev_odd(prev, mode), today.isoformat()
        yd = (today - datetime.timedelta(days=1)).isoformat()
        m["odd_seen"] = [[*o, seen.get(tuple(o), td)] for o in m["odd"]]   # v1.5 처음 본 날(다음 실행이 [WARN]을 그날·다음 날만)
        for c, ym, k, v in m["odd"]:   # 출처 입력 오류로 보이는 값 — 저장은 그대로(화면은 '출처 값 확인 필요' · 전체·비교에서 뺌)
            if ym != last:
                continue
            first = seen.get((c, ym, k, v), td)
            if first < yd:   # v1.5 처음 본 날·다음 날 [WARN]으로 알린 값 — 12:23 점검이 매일 알리지 않게 [WARN] 없이
                log(f"    (이전 실행부터) {c} {last} {k} {v:,} — 출처 값 확인 필요 그대로(화면 전체·비교에서 뺌)")
            else:
                log(f"    [WARN] {c} {last} {k} {v:,} — 출처 값 확인 필요(앞 12달보다 지나치게 큼 · 화면 전체·비교에서 뺌"
                    + (f" · {first}부터" if first != td else "") + ")")
        top = sorted(m["items"], key=lambda x: -x[metrics[0]][-1])[:5]
        log(f"  {LABELS[key]} {mode}: 행 {len(items):,} · {len(m['months'])}달 {m['months'][0]}~{last} · {last} 합계 "
            + " · ".join(f"{m['total'][k][-1]:,}{unit[k]}" for k in metrics)
            + f" · 나라 {len(m['items'])}곳(그 밖 {m['others']}곳) · 상위 " + ", ".join(f"{x['c']} {x[metrics[0]][-1]:,}" for x in top)
            + (f" · 이상값 {len(m['odd'])}건" if m["odd"] else ""))
        out[mode] = m
        time.sleep(0.5)
    return out


def pm_time(it, kind, field):
    """선박입출항 상세 중 kind('입항'·'출항')의 시각 — '최종' 신고를 우선(없으면 마지막 신고)"""
    ds = [d for d in it.get("details") or [] if d.get("etryndNm") == kind and d.get(field)]
    if not ds:
        return None
    fin = [d for d in ds if d.get("reqstSeNm") == "최종"] or ds
    try:
        t = datetime.datetime.fromisoformat(fin[-1][field])
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=KST)


class Budget(Exception):
    """거슬러 받기 시간 상한에 닿음 — 이번 실행은 여기까지(연결 오류가 아님)"""


def pm_items(d0, d1, deadline=None):
    """부산 입항일 d0~d1(포함) 모든 배 — 50건씩 쪽을 넘겨 받음(쪽당 최대 50건). 받은 건수가 총 건수와 다르면 RuntimeError.
    결과 코드 03(자료 없음)은 0척. deadline(time.monotonic 기준)을 넘으면 다음 쪽을 받지 않고 Budget.
    v1.13 빨리 끊긴 요청은 쪽마다 PM_TRIES번까지(해수부 서버가 요청 일부를 응답 없이 끊음 — 센 수는 PM_DROP) · 쪽 사이 PM_PAGE_GAP초"""
    out, page, total = [], 1, 0
    while True:
        if deadline is not None and page > 1 and time.monotonic() > deadline:
            raise Budget(f"{d0}~{d1}: 시간 상한 — {page - 1}쪽까지만 받음")
        root = dgk_root(PM_URL, {"prtAgCd": PM_PORT, "sde": d0.strftime("%Y%m%d"), "ede": d1.strftime("%Y%m%d"),
                                 "numOfRows": "50", "pageNo": str(page)}, LABELS["busan_calls"], empty_codes=("03",),
                        tries=PM_TRIES, gap=PM_RETRY_GAP, stat=PM_DROP, quick=PM_QUICK, timeout=PM_TIMEOUT)
        if root is None:   # NODATA — 첫 쪽이면 그 기간 자료 없음, 둘째 쪽부터면 덜 받은 것(오류 — 일부만 저장하지 않게)
            if page == 1:
                return [], 0
            raise RuntimeError(f"{d0}~{d1}: {page}쪽 결과 코드 03 — 총 {total}건 중 {len(out)}건만 받음")
        total = int(num(root.findtext(".//totalCount")) or 0)
        its = xml_items(root)
        out += its
        if not its or len(out) >= total or page >= 80:
            break
        page += 1
        time.sleep(PM_PAGE_GAP)
    if len(out) < total:
        raise RuntimeError(f"{d0}~{d1}: 총 {total}건 중 {len(out)}건만 받음")
    return out, total


def pm_drop_txt(a=0, b=0):
    """v1.13 이번 실행 해수부 선박입출항 다시 요청 수(앞에서 센 a·b는 빼고) — 로그 꼬리 글(12:23 점검 낱말 없이)"""
    q, o = PM_DROP[0] - a, PM_DROP[1] - b
    return (f" · 해수부 서버가 끊은 요청 {q}번" if q else "") + (f" · 시간 초과·서버 응답 오류로 다시 요청 {o}번" if o else "")


def pm_is_box(it):
    """컨테이너선 — 배 종류 이름에 '컨테이너'(풀컨테이너선 등) 또는 배 종류 코드 41(풀컨테이너선 · 10/14 시험)"""
    return "컨테이너" in (it.get("vsslKndNm") or "") or (it.get("vsslKndCd") or "").strip() == "41"


def pm_days(items, d0, d1):
    """입항일별 컨테이너선 — {날짜: [척수, {직전 출항지 나라: 척수}, 체류시간 합, 체류 잰 척수]}. d0~d1 중 입항한 배(모든 종류)가
    한 척이라도 있는 날만 — 부산은 매일 약 100척이라 0척인 날은 자료가 없는 것(빈 날로 두고 다음 실행에서 다시)"""
    days, seen, anyship = {}, set(), set()
    d = d0
    while d <= d1:
        days[d.isoformat()] = [0, {}, 0.0, 0]
        d += datetime.timedelta(days=1)
    for it in items:
        arr = pm_time(it, "입항", "etryptDt")
        if not arr:
            continue
        rec = days.get(arr.astimezone(KST).date().isoformat())
        if rec is None:   # 날짜 조건(입항일) 밖 — 받은 기간 밖 날은 세지 않음
            continue
        anyship.add(arr.astimezone(KST).date().isoformat())
        if not pm_is_box(it):
            continue
        k = (it.get("clsgn"), it.get("etryptYear"), it.get("etryptCo"))   # 호출부호 + 연도 + 그해 입항 횟수 = 입항 한 번
        if k in seen:
            continue
        seen.add(k)
        rec[0] += 1
        cc = re.sub(r"[^A-Z]", "", (it.get("prvsDpmprtNatPrtCd") or "").upper())[:2] or "??"
        rec[1][cc] = rec[1].get(cc, 0) + 1
        dep = pm_time(it, "출항", "tkoffDt")
        if dep and dep > arr:
            rec[2] += min((dep - arr).total_seconds() / 3600, PM_STAY_CAP)
            rec[3] += 1
    return {k: [v[0], dict(sorted(v[1].items(), key=lambda x: -x[1])), round(v[2], 1), v[3]] for k, v in days.items() if k in anyship}


def fetch_portmis(prev):
    """부산 입항 컨테이너선(입항일별) — 어제까지 최근 PM_RECENT일은 매번 다시, 빈 날은 약 PM_BACK_SEC초(묶음 하나 걸리는 시간을
    미리 셈) 동안 거슬러 채움. 최근 묶음을 못 받거나 읽은 날·컨테이너선이 없으면 블록 실패(이전 값 유지 → 기준일 경고).
    거슬러 받기는 연결 오류면 멈추고, 다른 오류면 그 묶음만 건너뛰고 다음 묶음으로(다음 실행에서 다시)"""
    d0 = (prev or {}).get("days")
    days = {r[0]: r[1:] for r in (d0 if isinstance(d0, list) else [])
            if isinstance(r, list) and len(r) == 5 and isinstance(r[0], str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", r[0])
            and isinstance(r[1], int) and isinstance(r[2], dict)}
    nb0, pend = (prev or {}).get("no_data_before"), (prev or {}).get("nd_pending")
    no_before = nb0 if isinstance(nb0, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", nb0) else None
    pend = pend if isinstance(pend, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", pend) else None
    yday = today_kst() - datetime.timedelta(days=1)
    lo = max(PM_FROM, no_before or PM_FROM, (yday - datetime.timedelta(days=PM_KEEP_DAYS)).isoformat())   # 모으는 첫날(보관 기간 상한)
    first = datetime.date.fromisoformat(lo)
    r0 = yday - datetime.timedelta(days=PM_RECENT - 1)
    t0 = time.monotonic()
    items, total = pm_items(r0, yday)
    per_day = (time.monotonic() - t0) / PM_RECENT   # 하루치 받는 데 걸린 시간 — 거슬러 받기 묶음 시간 어림
    if total < PM_MIN_DAY * PM_RECENT / 2:
        raise RuntimeError(f"최근 {PM_RECENT}일 입항이 {total}척뿐 — 응답 이상으로 봄")
    new = pm_days(items, r0, yday)
    n7 = sum(v[0] for v in new.values())
    if not new or max(new) < (yday - datetime.timedelta(days=2)).isoformat():
        raise RuntimeError(f"최근 {PM_RECENT}일 입항 {total}척인데 읽은 마지막 날이 {max(new) if new else '없음'} — 응답 형식 확인(etryndNm·etryptDt·details)")
    if n7 == 0:
        raise RuntimeError(f"최근 {PM_RECENT}일 컨테이너선 0척(모든 배 {total}척) — 배 종류 이름·코드(vsslKndNm·vsslKndCd) 확인")
    days.update(new)
    cc7 = {}
    for v in new.values():
        for c, k in v[1].items():
            cc7[c] = cc7.get(c, 0) + k
    st = [v for v in new.values() if v[3]]
    log(f"  부산 입항 선박: 최근 {PM_RECENT}일({r0}~{yday}) 모든 배 {total}척 · 컨테이너선 {n7}척(하루 {n7 / PM_RECENT:.0f}) · 직전 출항지 "
        + ", ".join(f"{c} {k}" for c, k in sorted(cc7.items(), key=lambda x: -x[1])[:8])
        + (f" · 체류 평균 {sum(v[2] for v in st) / sum(v[3] for v in st):.0f}시간" if st else "")
        + (pm_drop_txt() + " — 다시 요청해 받음" if any(PM_DROP) else ""))
    drop7 = list(PM_DROP)
    # 빈 날 채우기 — 1년 전 같은 때(화면 '1년 전 같은 7일' 비교 · 앞뒤 1주)를 먼저, 그다음 최근 쪽부터 최대 7일 묶음(연속한 빈 날만)
    back_end, n_back, new_pend = time.monotonic() + PM_BACK_SEC, 0, None
    spd, learned = per_day, False   # 하루치 받는 시간(초) 어림 — 최근 7일 속도로 시작, 지난 날 묶음을 받을 때마다 느린 쪽으로 고침
    solo, n_bad = set(), 0          # 오류가 난 묶음의 날 — 하루씩 다시(문제 있는 날만 비게 · 한 실행 오류 3번까지)
    miss = []
    d = r0 - datetime.timedelta(days=1)
    while d >= first:
        if d.isoformat() not in days:
            miss.append(d)
        d -= datetime.timedelta(days=1)
    ya_hi, ya_lo = yday - datetime.timedelta(days=357), yday - datetime.timedelta(days=371)
    miss = [x for x in miss if ya_lo <= x <= ya_hi] + [x for x in miss if not ya_lo <= x <= ya_hi]
    while miss:
        room = min(back_end - time.monotonic(), time_left() - 60) - 2   # 이번 실행에 남은 거슬러 받기 시간(8분 제한의 마지막 1분은 남김)
        cap = min(7 if learned else 3, int(room / spd)) if spd > 0 else 3   # 끝낼 수 있는 날 수만큼만 묶음(속도를 재기 전엔 3일) — 받다 버리지 않게
        if cap < 1:
            break
        e = miss[0]
        grp = [e]
        for x in miss[1:]:
            if e in solo or len(grp) >= cap or x != grp[-1] - datetime.timedelta(days=1):
                break
            grp.append(x)
        s = grp[-1]
        miss = miss[len(grp):]
        t_g = time.monotonic()
        try:
            its, tot = pm_items(s, e, deadline=min(back_end, time.monotonic() + max(0.0, time_left() - 60)))
        except Budget as ex:   # 어림보다 느림(쪽 사이에서 멈춤) — 이 묶음은 저장 안 함
            log(f"  부산 입항 선박: {str(ex)[:120]} — 나머지는 다음 실행에서")
            break
        except NetError as ex:   # v1.13 오류 원문(…Error) 대신 갈래만 — 블록은 받았으니 12:23 점검이 알릴 일이 아님
            log(f"  부산 입항 선박 지난 날({s}~{e}) 연결 안 됨 — 다음 실행에서: {net_why(ex)}{pm_drop_txt(*drop7)}")
            break
        except Exception as ex:   # 그 묶음만 이상(XML·결과 코드·건수) — 하루씩 다시 받아 문제 있는 날만 비움(뒤 묶음이 막히지 않게)
            n_bad += 1
            again = len(grp) > 1 and n_bad <= 3
            log(f"  부산 입항 선박 지난 날({s}~{e}) 받기 실패 — {'하루씩 다시' if again else '건너뛰고 다음 실행에서 다시'}: {str(ex)[:150]}")
            if again:
                solo.update(grp)
                miss = grp + miss
            continue
        spd, learned = max(spd, (time.monotonic() - t_g) / len(grp)), True
        got = pm_days(its, s, e)
        older = e.isoformat() < min(days, default="9999")   # 모은 날보다 앞(보관 기간 경계 쪽)
        if tot == 0 and older:   # 0척 — 보관 기간이 끝난 것인지 60일 앞 하루로 확인, 두 실행 연달아 같으면 경계로 확정
            chk = s - datetime.timedelta(days=60)
            try:
                tot2 = pm_items(chk, chk)[1]
            except Exception as ex:
                log(f"  부산 입항 선박 {s}~{e} 0척 — 확인 요청 "
                    + (f"못 받음({net_why(ex)}), 다음 실행에서" if isinstance(ex, NetError) else f"실패, 다음 실행에서: {str(ex)[:120]}"))
                continue
            if tot2 == 0 and pend and min(days, default="9999") >= pend:   # 지난 실행에서도 경계 후보(그사이 더 앞 날이 들어오지 않음) → 여기부터 자료 없음 · 다시 안 물음
                no_before = (e + datetime.timedelta(days=1)).isoformat()
                log(f"  부산 입항 선박: {s}~{e} 자료 없음(60일 앞도 없음 · 두 번째) — {no_before}부터만 모음")
                miss = [x for x in miss if x > e]
                continue
            if tot2 == 0:   # 처음 본 경계 후보 — 한 번은 넘겨 두고 다음 실행에서 확인(한때의 빈 응답으로 앞 기록을 잃지 않게)
                new_pend = (e + datetime.timedelta(days=1)).isoformat()
                log(f"  부산 입항 선박: {s}~{e} 자료 없음(60일 앞도 없음) — 경계 후보 {new_pend}, 다음 실행에서 확인")
                miss = [x for x in miss if x > e]
                continue
            log(f"  부산 입항 선박 {s}~{e} 0척인데 60일 앞({chk})은 {tot2}척 — 응답 이상으로 봐 다음 실행에서")
            continue
        if tot < PM_MIN_DAY * len(grp) / 2 and not (older and got and tot >= PM_MIN_DAY * len(got) / 2):
            # 사이에 낀 빈 날·응답 이상 — 저장 안 하고 다음 실행에서 다시(경계에 걸친 묶음은 자료 있는 날만 저장)
            log(f"  부산 입항 선박 지난 날({s}~{e}) 입항이 {tot}척뿐 — 응답 이상으로 봐 저장 안 함(다음 실행에서)")
            continue
        days.update(got)
        n_back += len(got)
    keep_lo = max(lo, no_before or lo)
    keep = sorted(k for k in days if keep_lo <= k <= yday.isoformat())
    if not keep:
        raise RuntimeError("모은 날이 없음")
    f0 = datetime.date.fromisoformat(keep_lo)
    miss_n = sum(1 for k in range((yday - f0).days + 1) if (f0 + datetime.timedelta(days=k)).isoformat() not in days)   # 아직 빈 날(시작일~어제)
    if n_back or miss_n:
        log(f"  부산 입항 선박: 이번에 지난 날 {n_back}일 채움 · 아직 빈 날 {miss_n}일 · 모은 날 {len(keep)}일({keep[0]}~{keep[-1]})"
            + (" · 지난 날 받는 중" + pm_drop_txt(*drop7) if PM_DROP != drop7 else ""))
    out = {"days": [[k] + days[k] for k in keep], "from": keep_lo, "missing": miss_n, "stay_cap": PM_STAY_CAP}
    if no_before:
        out["no_data_before"] = no_before
    if new_pend and not no_before:
        out["nd_pending"] = new_pend
    return out


# ───────────────────────── 실행 ─────────────────────────
def net_why(e):
    """v1.3 연결 오류(NetError)의 갈래 — 다시 받을 줄에는 오류 원문(…Error·HTTPSConnectionPool) 대신 이것만 씀"""
    m = str(e)
    return ("연결 시험에서 막힘" if m in DGK_BLOCKED.values() else "서버 응답 오류(5xx)" if "HTTP 5" in m else
            "이번 실행 시간을 다 씀" if "시간 초과 —" in m else "같은 기관 서버가 앞에서 안 됨" if "같은 기관" in m else
            "요청 중 연결 끊김·시간 초과")


def run_block(key, label, fn, prev_all, out, status, fails, defer=False, head=True):
    """블록 하나 — 성공하면 새 값(fetched = 오늘), 실패하면 이전 값 + stale_since(마지막 정상 수집일).
    이전 값도 없으면(값 없음) fails[1][key]에 처음 실패한 날을 남김(해협·항만은 항목별 'key:이름') — 기준일이 지나면 경고.
    defer=True면 연결 오류(NetError)일 때 아무것도 기록하지 않고 False — main이 다른 자료를 다 받은 뒤 한 번 더 부름.
    head=False면 '[이름]' 머리 줄을 쓰지 않음(v1.6 PortWatch — 받을 때 pw_first가 이미 씀)"""
    prev = prev_all.get(key)
    prev = prev if isinstance(prev, dict) else None   # 손상된 이전 값(목록·글자)은 없는 것으로
    fs_old, fs_new = fails
    today = today_kst().isoformat()
    if head:
        log(f"[{label}]")
    try:
        blk = fn(prev)
    except Exception as e:
        if defer and isinstance(e, NetError):
            log(f"  {label}: {net_why(e)} — 다른 자료를 받은 뒤 한 번 더")   # v1.3 오류 원문(…Error)은 12:23 점검이 오류로 읽어 갈래만
            return False
        dgk_net = key in DGK_ALL and isinstance(e, NetError)
        if isinstance(e, PwKept):   # v1.6 PortWatch 서버 오류 — 이전 값이 기준일 안이라 알릴 일이 아님(v1.7 원본에 자료 없음도 · v1.8 이미 알린 항목도)
            log(f"  {label}: 이번 실행 모두 못 받음({getattr(e, 'why', 'PortWatch 서버 오류')}) · {'이전 값 유지' if prev else '값 없음'}")
        elif dgk_net and NET_QUIET:   # v1.3 알릴 때가 아님(다시 받기가 남음·막힌 첫날) — [WARN]·'실패'·오류 원문(…Error) 없이 갈래만
            log(f"  {label}: 공공데이터포털 {net_why(e)} — {NET_QUIET} · {'이전 값 유지' if prev else '값 없음'}")
        elif dgk_net and key in MOF_KEYS and MOF_DEFER:   # v1.13 마지막 차례 해수부 자료 — 알릴지는 다른 자료 결과까지 본 뒤 실행 끝에(main · MOF_ERR)
            MOF_ERR[key] = (label, str(e)[:200], bool(prev))
            log(f"  {label}: 해수부 서버 {net_why(e)}{pm_drop_txt()} — 알릴지는 실행 끝에 정함 · {'이전 값 유지' if prev else '값 없음'}")
        elif key in ONCE_KEYS and not dgk_net and not str(e).startswith("인증키 오류") and customs_quiet(key, prev, fs_old):
            # v1.10 관세청 자료 — 기준일 안이거나 이 기간에 이미 알림: '실패'·[WARN] 없이(알리는 날·연결 오류·인증키 오류는 그대로)
            log(f"  {label}: 이번 실행 못 받음 — {calm(e)} · {customs_quiet(key, prev, fs_old)}")
        else:
            log(f"  [WARN] {label} 실패 — {str(e)[:200]}" + (" · 이전 값 유지" if prev else " · 값 없음"))
            if key in ONCE_KEYS:
                ONCE_WARNED.add(key)   # v1.10 값 없음은 이 줄이 알림 — 이 날만 기록
        if dgk_net and key not in NETFAIL:
            NETFAIL.append(key)   # v1.3 새 서버에서 다시 받을 대상
        carry = {k: v for k, v in fs_old.items() if k.startswith(key + ":")}   # 값 없는 해협·항만 항목 — 처음 실패한 날 유지
        fs_new.update(carry)
        if prev:
            blk = dict(prev)
            if "items" in blk and not isinstance(blk["items"], list):
                blk["items"] = []   # 손상된 이전 값
            blk["stale_since"] = prev.get("stale_since") or prev.get("fetched") or today
            blk.pop("pw_quiet", None)
            upd = getattr(e, "upd", None)
            if isinstance(upd, dict) and isinstance(blk.get("items"), list):   # v1.14 PortWatch 항목 freeze(원본 갱신 멈춤 최신 날짜)·chk·cnt — 값이 없으면 칸을 지움
                blk["items"] = [{**{a: b for a, b in x.items() if a not in upd[x["id"]]}, **{a: b for a, b in upd[x["id"]].items() if b is not None}}
                                if isinstance(x, dict) and x.get("id") in upd else x for x in blk["items"]]
            if getattr(e, "quiet", False):   # v1.14 PortWatch 원본 갱신 멈춤·이미 알린 항목뿐 — '절반 이상'에서 뺌(다시 받기 차례도 이 기록으로)
                blk["pw_quiet"] = True
            if isinstance(getattr(e, "gap", None), list):   # v1.7 원본에 자료 없는 항목 — 이전 값 블록에도 이번 실행 기준으로
                blk.pop("gap", None)
                if e.gap:
                    blk["gap"] = e.gap
            out[key] = blk
            status["kept"].append(label)
            if carry:   # 화면 '값 없음' 줄이 이 날도 보이게
                status["failed"].append(f"{label}({'·'.join(k.split(':', 1)[1] for k in carry)})")
        else:
            status["failed"].append(label)
            fs_new[key] = fs_old.get(key) or today
            if getattr(e, "gap", None):   # v1.7 원본에 자료 없는 항목 — 이전 값 블록이 없으니 '값 없음' 실패 표시의 까닭으로(main gaps)
                PW_BLK_GAP[key] = list(e.gap)
        return True
    inner = blk.pop("kept", []) or []
    bad = blk.pop("failed", []) or []
    blk["fetched"] = today
    blk["label"] = label
    out[key] = blk
    if inner:   # 해협·항만: 일부 항목만 이전 값
        status["kept"].append(f"{label}({'·'.join(inner)})")
    if bad:     # 해협·항만: 일부 항목은 값 없음
        status["failed"].append(f"{label}({'·'.join(bad)})")
        for nm in bad:
            fs_new[f"{key}:{nm}"] = fs_old.get(f"{key}:{nm}") or fs_old.get(key) or today   # 블록째 값 없던 날부터
    if not inner and not bad:
        status["ok"].append(label)
    return True


def env_int(name, default):
    try:
        return max(1, int(os.environ.get(name, "") or default))
    except ValueError:
        return default


def main():
    global T_END, PW_DOWN, DGK_NOKEY, RUNNER, NET_QUIET, MOF_DEFER
    T_END = time.monotonic() + RUN_LIMIT
    PW_DOWN, DGK_NOKEY = "", False
    PW_ROWS.clear()
    PW_DUR.clear()
    PW_LAYER_STOP.clear()
    PW_ALLBAD.clear()
    PW_NREQ_L.clear()
    PW_COUNT.clear()
    PW_CNT_BAD.clear()
    PW_CNT_RUN[:] = [0, 0]
    PW_GAP.clear()
    PW_NCNT_L.clear()
    PW_GAP_ROW.clear()
    PW_BLK_GAP.clear()
    PW_TOLD.clear()
    PW_SRC.clear()
    PW_QAT.clear()
    PW_FREEZE.clear()
    PW_FRESH_N[0], PW_CNT_OFF[0] = 0, ""
    ONCE_TOLD.clear()
    ONCE_WARNED.clear()
    PW_NREQ[0], PW_FLOOR[0] = 0, 0
    DGK_DOWN.clear()
    DGK_AUTH.clear()
    DGK_BLOCKED.clear()
    NETFAIL.clear()
    PM_DROP[:] = [0, 0]
    MOF_ERR.clear()
    # v1.3 몇 번째 차례인지(update.yml: 1차 작업 1/3 → 새 서버 다시 받기 2/3·3/3). 환경 변수가 없으면 1/1(혼자 실행 — 경고를 바로 셈)
    attempt, attempts = env_int("LOGI_ATTEMPT", 1), env_int("LOGI_ATTEMPTS", 1)
    attempts = max(attempts, attempt)
    final = attempt >= attempts or not os.environ.get("GITHUB_OUTPUT")   # 다음 작업에 넘길 길이 없으면 이번이 마지막
    retry_keys = None
    if attempt > 1:   # 다시 받기 — 앞 차례가 연결 오류로 못 받은 공공데이터포털 자료만
        want = {x.strip() for x in os.environ.get("LOGI_RETRY_KEYS", "").split(",") if x.strip()}
        retry_keys = [k for k in LABELS if k in want and k in DGK_ALL]
        if not retry_keys:
            log(f"[다시 받기 {attempt}/{attempts}] 다시 받을 자료 없음(LOGI_RETRY_KEYS 비어 있음) — 끝")
            return
    RUNNER = runner_where()
    log(f"GitHub 서버: {RUNNER or 'IP 확인 못 함'} · 차례 {attempt}/{attempts}"
        + (f" · 다시 받기: {', '.join(LABELS[k] for k in retry_keys)}" if retry_keys else ""))
    dgk_precheck(attempt)
    prev_all = {}
    if os.path.exists(OUT):
        try:
            with open(OUT, encoding="utf-8") as f:
                prev_all = json.load(f)
        except Exception as e:
            log(f"[WARN] 이전 {OUT} 읽기 실패: {str(e)[:120]}")
    if not isinstance(prev_all, dict):
        log(f"[WARN] 이전 {OUT} 형식이 다름 — 이전 값 없이 받음")
        prev_all = {}
    PW_PREV[0] = prev_all   # v1.14 다시 물어 받은 값이 받아 둔 값과 같은 옛 날짜인지(pw_frozen)
    run_id = os.environ.get("GITHUB_RUN_ID", "")
    pc = prev_all.get("dgk_conn") if isinstance(prev_all.get("dgk_conn"), dict) else {}
    if retry_keys and run_id and pc.get("run") != run_id:
        log("  앞 작업 결과가 이 브랜치 파일에 없음(브랜치 시험이거나 커밋 실패) — 지금 파일 위에 다시 받은 자료만 바꿈")
    since0 = pc.get("since") if isinstance(pc.get("since"), str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", pc["since"]) else None
    # 연결 오류 줄의 [WARN]은 알릴 때만 — 다음 차례가 다시 받거나, 마지막 차례라도 막힌 첫날(내일도 막히면 그때 알림)
    NET_QUIET = ("새 서버에서 다시 받기 예정" if not final else
                 "" if since0 and since0 < today_kst().isoformat() else "서버를 바꿔도 안 됨 — 내일도 안 되면 알림")
    MOF_DEFER = final   # v1.13 마지막 차례 — 해수부 자료 연결 오류 줄은 알릴지 정한 뒤 실행 끝에
    fs0 = prev_all.get("failed_since")
    fs_old = {k: v for k, v in fs0.items() if isinstance(v, str)} if isinstance(fs0, dict) else {}
    told0 = gap_told_load(prev_all)   # v1.8 이미 알린 PortWatch 항목(지난 실행 기록 · v1.9 까닭과 상관없이)
    seen0 = gap_seen_load(prev_all)   # v1.8 이 이전 값 기간에 원본 자료 없음으로 가려진 적 있는 항목(지난 실행 기록 — 실패 표시의 까닭)
    PW_TOLD.update(pw_told_prev(prev_all, fs_old, told0))
    ONCE_TOLD.update(customs_told_prev(prev_all, fs_old, told0))   # v1.10 이미 알린 관세청 자료(지난 실행 기록 · 옛 파일이면 지난 실행 날 기준)
    fails = (fs_old, {})
    out = {"generated_at": datetime.datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"), "war_start": WAR_START,
           "base_period": [BASE_FROM, BASE_TO]}
    status = {"ok": [], "kept": [], "failed": []}
    fns = {}
    for key, ds, name, unit in KCS:
        fns[key] = (name, lambda p, ds=ds, name=name, unit=unit: fetch_kcs_one(ds, name, unit))
    for key, ds, url, carg in VOL:   # v1.2 공공데이터포털 오픈 API
        fns[key] = (LABELS[key], lambda p, key=key, ds=ds, url=url, carg=carg: fetch_vol(key, ds, url, carg, p))
    fns["busan_calls"] = (LABELS["busan_calls"], fetch_portmis)
    if retry_keys:
        # 다시 받기 — 다른 자료·상태·'값 없음' 날짜는 1차 작업이 저장한 그대로 두고, 다시 받는 자료만 바꿈
        rl = {LABELS[k] for k in retry_keys}
        for k in LABELS:
            if k not in retry_keys and isinstance(prev_all.get(k), dict):
                out[k] = prev_all[k]
        pst = prev_all.get("status") if isinstance(prev_all.get("status"), dict) else {}
        for g in status:
            status[g] = [x for x in (pst.get(g) or []) if isinstance(x, str) and x.split("(")[0] not in rl]
        fails[1].update({k: v for k, v in fs_old.items() if k.partition(":")[0] not in retry_keys})
        log(f"[다시 받기 {attempt}/{attempts}] 새 서버에서 공공데이터포털 자료 {len(retry_keys)}개")
        for key in retry_keys:
            run_block(key, fns[key][0], fns[key][1], prev_all, out, status, fails)
    else:
        later = []
        kcs_up = urlsplit(KCS_PAGE).hostname not in DGK_BLOCKED   # v1.3 연결 시험에서 막힌 서버면 실행 끝에 한 번 더 받지 않음(같은 IP)
        for key, ds, name, unit in KCS:
            if not run_block(key, name, fns[key][1], prev_all, out, status, fails, defer=kcs_up):
                later.append(key)
        run_block("kcci", LABELS["kcci"], fetch_kcci, prev_all, out, status, fails)
        pw_st = {}
        try:
            pw_src_check()   # v1.14 원본 갱신 시각 — 그대로면 받아 둔 값을 씀(pw_fresh)
        except Exception as e:
            log(f"  PortWatch 원본 갱신 시각 확인 중 오류 — 예전처럼 모두 물음: {calm(e)[:120]}")
        for kind in PW_KINDS:   # v1.6 처음 한 번씩(자리 그대로) — 기록은 실행 끝 다시 받기 뒤에
            try:
                pw_first(kind, pw_st, prev_all.get(kind), prev_all)
            except Exception as e:   # 받은 데까지만 — 나머지는 pw_block이 이전 값·값 없음으로
                log(f"  [WARN] {LABELS[kind]} 받기 중 오류 — {str(e)[:150]}")
        run_block("glp", LABELS["glp"], fetch_glp, prev_all, out, status, fails)
        for key, *_ in VOL:
            run_block(key, *fns[key], prev_all, out, status, fails)
        run_block("busan_calls", *fns["busan_calls"], prev_all, out, status, fails)
        if later:
            log(f"[다시 받기] 처음에 연결되지 않은 관세청 자료 {len(later)}개")
            for key in later:
                run_block(key, *fns[key], prev_all, out, status, fails)
        rh = False
        try:
            rh = pw_retry(pw_st, prev_all)   # v1.6 PortWatch 서버 오류로 못 받은 항목 — 남은 시간 동안 다시
        except Exception as e:
            log(f"  [WARN] PortWatch 다시 받기 중 오류 — {str(e)[:150]}")
        pw_gap_note(pw_st, head=not rh)   # v1.7 원본에 자료 없어 다시 묻지 않은 항목 — 조용한 한 줄
        if not PW_DOWN:   # 질의마다 따로 실패하면(약 70%) 하나도 못 받을 일은 드묾 — 층이 바뀌었거나 고장(처음 날부터 알림)
            # v1.7 행 질의가 답한 '원본에 자료 없음'(PW_GAP_ROW)도 받은 답 — 건수 0건은 행 질의를 안 했으니 빼고(행 질의가 모두 막혀도 첫날 알림) ·
            # 질의 수는 행 질의만(건수 질의 PW_NCNT_L은 뺌 — 0.2초에 거의 늘 받음)
            got = {k[0] for k in PW_ROWS} | PW_GAP_ROW
            nrow = {ly: n - PW_NCNT_L.get(ly, 0) for ly, n in PW_NREQ_L.items()}
            whole = sum(nrow.values()) >= 10 and not got and not PW_FRESH_N[0]   # v1.14 받아 둔 값을 쓴 날은 몇 곳만 물음 — 층 규칙만
            for ly, n in sorted(nrow.items()):
                if n > 0 and ly not in got and ly not in PW_LAYER_STOP and (whole or n >= PW_ALLBAD_N):
                    PW_ALLBAD.add(ly)
                    log(f"  [WARN] PortWatch {PW_LAYER_KO.get(ly, ly)} 질의 {n}번 모두 못 받음 — 질의·주소가 바뀌었을 수 있음")
        for kind in PW_KINDS:
            run_block(kind, LABELS[kind], lambda p, kind=kind: pw_block(kind, pw_st.get(kind) or {}, p),
                      prev_all, out, status, fails, head=False)
    out = {k: out[k] for k in ["generated_at", "war_start", "base_period"] + list(LABELS) if k in out}   # 다시 받은 자료도 원래 순서로
    rank = {lb: n for n, lb in enumerate(LABELS.values())}
    for g in status:   # v1.6 상태 줄도 자료 순서로(PortWatch 기록이 실행 끝으로 옮겨도 화면 '일부 실패' 줄 순서 그대로)
        status[g].sort(key=lambda x: rank.get(x.split("(")[0], len(rank)))
    out["status"] = status
    out["failed_since"] = fails[1]
    # v1.3 공공데이터포털 연결 기록 — tries = 이번 워크플로우 실행의 차례별 서버(같은 실행이면 이어 붙임) · since = 서버를 다 바꿔도 막힌 첫날
    today = today_kst()
    net = [k for k in LABELS if k in NETFAIL]
    ptries = []
    if attempt > 1:   # 앞 차례들 — update.yml이 작업 출력(conn_tries)으로 넘김(브랜치 시험처럼 커밋이 안 된 때도), 없으면 같은 실행의 파일
        try:
            ptries = json.loads(os.environ.get("LOGI_PREV_TRIES") or "null")
        except ValueError:
            ptries = None
        if not isinstance(ptries, list):
            ptries = pc.get("tries") if run_id and pc.get("run") == run_id and isinstance(pc.get("tries"), list) else []
    tries = [t for t in ptries if isinstance(t, dict)][-4:] + [
        {"n": attempt, "where": RUNNER, "ok": not net,
         "blocked": bool(net) and all((urlsplit(KCS_PAGE).hostname if k not in DGK_BLOCKS else "apis.data.go.kr") in DGK_BLOCKED for k in net),
         "at": datetime.datetime.now(KST).strftime("%m-%d %H:%M")}]   # blocked = 못 받은 자료의 주소가 모두 연결 시험에서 막힘(아니면 요청 중 오류·5xx·시간)
    since = since0
    if not net:
        since = None                       # 이번 차례에 받음 — 연결 문제 풀림
    elif final:
        since = since or today.isoformat()   # 마지막 차례까지 막힘 — 처음 막힌 날(이미 있으면 그대로)
    conn = {"run": run_id, "tries": tries}
    if since:
        conn["since"] = since
    if net:
        conn["keys"] = net
    out["dgk_conn"] = conn
    retry = bool(net) and not final
    allb = all(t.get("blocked") is True for t in tries)
    # v1.13 해수부 선박입출항 장애 기록 dgk_conn.mof {since: 이 장애에서 처음 마지막 차례까지 못 받은 날, at: 알린 날} — 이번 차례에 물었는데 연결 오류가 아니면
    # (받음·다른 오류) 지움 · 묻지 않은 차례(다른 자료만 다시 받기)·마지막이 아닌 차례는 그대로 넘김(마지막 차례가 정함) · 공공데이터포털 연결 기록(since)이 없으면 지움.
    # 해수부 서버 쪽 장애(mof) = 마지막 차례에 연결 오류가 해수부 자료뿐 · 같은 포털의 관세청 오픈 API가 연결 오류 없이 답함(이번 또는 앞 차례) · 모든 서버가 연결 시험에서
    # 막힌 날 아님 → 첫날 조용히, 둘째 날 한 번 알림, 그 뒤 받을 때까지 조용히(이 장애 동안 해수부 자료의 '오래된 이전 값·값 없음'도 따로 알리지 않음)
    pm0 = mof_load(pc)
    m_net = [k for k in MOF_KEYS if k in net]
    m_ran = any(not retry_keys or k in retry_keys for k in MOF_KEYS)
    peer_ok = not DGK_NOKEY and any(k not in net for k in MOF_PEERS)
    mof = bool(m_net) and final and set(net) <= set(MOF_KEYS) and not allb and peer_ok
    mrec = pm0 if (m_net or not m_ran) else {}
    mof_tell = mof_day1 = False
    nd_m = 0
    if m_net and final:
        mrec = {"since": pm0.get("since") or today.isoformat()}
        if pm0.get("at"):
            mrec["at"] = pm0["at"]
        try:
            nd_m = (today - datetime.date.fromisoformat(mrec["since"])).days
        except ValueError:
            nd_m = 1
        if mof and not mrec.get("at"):
            mof_tell, mof_day1 = nd_m >= 1, nd_m < 1
            if mof_tell:
                mrec["at"] = today.isoformat()
    if not since and not (m_net and not final):
        mrec = {}
    if mrec:
        conn["mof"] = mrec
    defer = set(net) if retry else set()   # 다음 차례가 다시 받을 자료 — 이번 차례에서는 경고를 셈하지 않음

    def days_since(d):
        try:
            return (today - datetime.date.fromisoformat(str(d)[:10])).days
        except ValueError:
            return None   # 날짜 모양이 틀림 — 오래된 것으로 봄

    def judged(key):   # 이번 차례가 기준일 경고를 셈하는 자료 — 다시 받기는 자기 자료만, 다음 차례로 넘긴 자료는 빼고
        return (not retry_keys or key in retry_keys) and key not in defer

    def over(d, lim):   # 이 날부터 이전 값이 기준일을 넘음(날짜가 없으면 새로 받은 값)
        n = days_since(d) if d else 0
        return n is None or n > lim

    def gaps(key):   # v1.7 PortWatch 원본에 자료 없는 항목 이름(블록 gap — 이번 실행 기준 · 이전 값도 없이 블록째 못 받았으면 PW_BLK_GAP)
        g = out[key].get("gap") if isinstance(out.get(key), dict) else PW_BLK_GAP.get(key)
        return g if isinstance(g, list) else []

    # v1.8 알림 한 번 판단의 원본 자료 없음 = 이번 이전 값(값 없음) 기간에 한 번이라도 가려진 항목(gap_seen — 이번 실행 gap + 지난 실행 gap +
    # since가 같은 지난 기록) — 이번 실행엔 서버 오류로 못 가렸을 수 있음(LA/롱비치는 행 질의가 4번 다 400인 날이 약 24% — 며칠 이어 못 가려도
    # '그 밖'으로 알리고 다음 날 또 알리지 않게) · 새 값을 받았거나 since가 바뀐 항목은 지움 · 판단하지 않는 자료(다시 받기 차례)는 그대로 넘김 ·
    # 쓰는 곳은 새 값을 못 받은 항목뿐
    seen = {k: v for k, v in seen0.items() if not judged(k.partition(":")[0])}
    for key in PW_KINDS:
        if not judged(key):
            continue
        blk = out.get(key) if isinstance(out.get(key), dict) else {}
        pg = prev_all.get(key).get("gap") if isinstance(prev_all.get(key), dict) else None
        g = set(gaps(key)) | ({x for x in pg if isinstance(x, str)} if isinstance(pg, list) else set())
        cur = [(x.get("name"), x.get("stale_since") or blk.get("stale_since"))
               for x in (blk.get("items") if isinstance(blk.get("items"), list) else []) if isinstance(x, dict)]
        cur += [(k.partition(":")[2], d) for k, d in fails[1].items() if k.partition(":")[0] == key and k.partition(":")[2]]
        for nm, s in cur:
            if nm and s and (nm in g or seen0.get(f"{key}:{nm}") == str(s)):
                seen[f"{key}:{nm}"] = str(s)

    def gaps_ep(key):
        return set(gaps(key)) | {k.partition(":")[2] for k in seen if k.partition(":")[0] == key}

    # v1.8 '오래된 이전 값·값 없음' 실패 표시(아래 끝에서 씀)를 저장 전에 셈 — v1.9 PortWatch는 까닭과 상관없이 한 기간에 한 번만 알리고
    # 기록(gap_told)을 함께 저장. 기록은 지난 실행 것(told0)에서 이번 실행 since와 같은 것만 이어 감(새 값을 받음·항목이 없어짐·since가 바뀜 =
    # 지움) · 판단하지 않는 자료(다시 받기 차례의 PortWatch)는 그대로 넘김
    td = today.isoformat()
    pday = told_pday(prev_all)   # v1.9 기록 표시가 없는 옛 파일에서 처음 넘어올 때만 — 지난 실행이 이미 알린 항목(pw_told_at)
    cpday = customs_pday(prev_all)   # v1.10 관세청 기록 표시가 없는 옛 파일에서 처음 넘어올 때만
    told = {k: v for k, v in told0.items() if not judged(k.partition(":")[0])}
    for k, (at0, s0) in ONCE_TOLD.items():   # v1.10 이 차례가 판단하지 않는 관세청 자료(다시 받기로 넘김) — 옛 파일 추정분까지 기록으로 넘김(다시 받기 차례는 기록으로만)
        if not judged(k):
            told.setdefault(f"{k}:", {"since": s0, "at": at0})
    old = []
    for key, blk in out.items():
        if key not in STALE_ALERT or not isinstance(blk, dict) or not judged(key):
            continue
        if key in MOF_KEYS and mof:   # v1.13 해수부 서버 쪽 장애 — 연결 알림(둘째 날 한 번)이 맡음
            continue
        its = [x for x in (blk.get("items") if isinstance(blk.get("items"), list) else []) if isinstance(x, dict)]
        pw = key in PW_KINDS
        for x in its if pw else []:   # v1.8 이미 알린 항목 — 같은 이전 값 기간이면 기록을 이어 감
            s0 = x.get("stale_since") or blk.get("stale_since")
            at = pw_told_at(told0, pday, key, x.get("name"), s0)
            if at:
                told[f"{key}:{x.get('name')}"] = {"since": str(s0), "at": at}
        ss = [blk.get("stale_since")] + [x.get("stale_since") for x in its]
        ss = sorted(str(x) for x in ss if x)
        n, lim = (days_since(ss[0]) if ss else 0), STALE_ALERT[key]
        if key in ONCE_KEYS and blk.get("stale_since"):   # v1.10 관세청 자료 — 같은 이전 값 기간에 이미 알렸으면 기록만 이어 가고 알리지 않음
            s0 = str(blk["stale_since"])
            at = pw_told_at(told0, cpday, key, "", s0)
            if at:
                told[f"{key}:"] = {"since": s0, "at": at}
                continue
            if n is None or n > lim:   # 오늘 알림 — 기록
                told[f"{key}:"] = {"since": s0, "at": td}
        if n is None or n > lim:   # v1.7 기준일을 넘은 항목이 원본에 자료 없는 항목이면 까닭을 함께 — v1.9 그 밖 항목도 늘 이름을(PortWatch)
            ov = [(x.get("name"), x.get("stale_since") or blk.get("stale_since")) for x in its
                  if over(x.get("stale_since") or blk.get("stale_since"), lim)]
            hid = [nm for nm, _ in ov if pw and f"{key}:{nm}" in told]   # v1.9 이미 알림(까닭과 상관없이) — 빼고
            why = [nm for nm, _ in ov if pw and nm not in hid and nm in gaps_ep(key)]
            etc = [str(nm) for nm, _ in ov if pw and nm not in hid and nm not in why]
            for nm, s0 in ov if pw else []:   # v1.9 오늘 알리는 항목 — 까닭과 상관없이 기록
                told.setdefault(f"{key}:{nm}", {"since": str(s0), "at": td})
            if hid and not why and not etc:
                continue   # 기준일을 넘은 항목이 모두 이미 알림 — 이 블록은 알리지 않음
            first = sorted(str(s0) for nm, s0 in ov if nm not in hid)[0] if hid else ss[0]
            old.append(f"{LABELS[key]}({first}부터 · 기준 {lim}일" + (f" · PortWatch 원본에 자료 없음: {'·'.join(why)}" if why else "")
                       + (f" · {'그 밖 ' if why else ''}이전 값: {'·'.join(etc)}" if etc else "")
                       + (f" · 이미 알린 {len(hid)}곳 뺌" if hid else "")
                       + (f" · PortWatch 원본 갱신 멈춤(최신 날짜 {max(fzd)[5:10]})" if (fzd := [str(x.get("freeze")) for x in its
                          if pw and x.get("freeze") and x.get("name") in why + etc]) else "") + ")")
    for k, d in sorted(fails[1].items()):
        key, _, item = k.partition(":")
        if not judged(key) or (key in MOF_KEYS and mof):   # v1.13 해수부 서버 쪽 장애 — 연결 알림(둘째 날 한 번)이 맡음
            continue
        n, lim = days_since(d), STALE_ALERT.get(key, 7)
        g = [] if item else gaps(key)   # v1.7 블록째 값 없음 — 원본에 자료 없는 항목 이름을 함께(PW_BLK_GAP)
        if key in PW_KINDS or (key in ONCE_KEYS and not item):   # v1.9 값 없음 — 이미 알렸으면 빼고, 아니면 오늘 알림(첫날 '실패 … 값 없음' 줄 ·
            at = pw_told_at(told0, cpday if key in ONCE_KEYS else pday, key, item, d)   # 블록째는 [WARN] 줄 — 까닭과 상관없이)으로 기록(기록 이름은
            # '블록:항목' · 블록째는 '블록:') · v1.10 관세청 자료도 같게(블록째 '블록:') — 다만 오늘 [WARN] 줄을 실제로 썼거나 아래 실패 표시로
            # 알리는 날만(조용한 연결 오류 날 — NET_QUIET — 은 기록 안 함: 다음 실패 날 [WARN] 줄이 알림)
            if at or key in PW_KINDS or key in ONCE_WARNED or n is None or n > lim:
                told[f"{key}:{item}"] = {"since": d, "at": at or td}
            if at:
                continue
        if n is None or n > lim:
            old.append(f"{LABELS.get(key, key)}{f'({item})' if item else ''} 값 없음({d}부터 · 기준 {lim}일"
                       + (" · PortWatch 원본에 자료 없음" if item and item in gaps_ep(key) else
                          f" · PortWatch 원본에 자료 없음: {'·'.join(g)}" if g else "") + ")")
    out["gap_told"] = told
    out["gap_seen"] = seen
    if all(judged(k) for k in PW_KINDS) or prev_all.get(TOLD_ALL) is True:   # v1.9 기록 표시 — PortWatch를 판단한 실행이 씀(다시 받기 차례는 지난 값 그대로)
        out[TOLD_ALL] = True
    out[TOLD_CUSTOMS] = True   # v1.10 관세청 기록 표시 — 판단하지 않은 관세청 자료도 위에서 기록(옛 파일 추정분 포함)을 넘기므로 늘 씀
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    if retry:   # update.yml 다음 작업(새 서버)이 이 자료만 다시 받음 · 차례 기록도 넘김(한 줄 JSON)
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"retry_keys={','.join(net)}\nconn_tries={json.dumps(tries, separators=(',', ':'))}\n")
    mine = (lambda x: x.split("(")[0] in {LABELS[k] for k in retry_keys}) if retry_keys else (lambda x: True)
    blk_kept = [x for x in status["kept"] if "(" not in x and mine(x)]
    blk_failed = [x for x in status["failed"] if "(" not in x and mine(x)]
    part_bad = {x.split("(")[0] for x in status["failed"] if "(" in x and mine(x)} - set(blk_kept) - set(blk_failed)   # 블록 수 — 값 없는 항목이 있음
    part_old = {x.split("(")[0] for x in status["kept"] if "(" in x and mine(x)} - set(blk_kept) - set(blk_failed) - part_bad   # 이전 값 항목만
    n_ok = len([x for x in status["ok"] if mine(x)])
    log(f"수집 결과{f'(다시 받기 {attempt}/{attempts})' if retry_keys else ''}: 정상 {n_ok} · 이전 값 {len(blk_kept)} · 일부 항목 이전 값 {len(part_old)} · 일부 항목 값 없음 {len(part_bad)} · 값 없음 {len(blk_failed)}")
    log(f"saved {OUT}")
    wh = "; ".join(t.get("where") or "IP 확인 못 함" for t in tries)
    why_net = ((f"GitHub 서버 {len(tries)}대 모두 막힘" if len(tries) > 1 else "GitHub 서버에서 막힘") + f"({wh})" if allb else
               f"연결 오류·서버 오류(5xx)·시간 초과(GitHub 서버 {len(tries)}대에서 시도: {wh}) — 포털 쪽 문제일 수 있음")
    why_mof = (f"해수부 서버(선박입출항) 연결 끊김·시간 초과(GitHub 서버 {len(tries)}대에서 시도: {wh}) — 같은 포털의 관세청 오픈 API는 받음 · "
               "해수부 서버 쪽 문제로 보임")
    if net:
        log(f"공공데이터포털 연결 오류로 못 받음: {', '.join(LABELS[k] for k in net)} — "
            + (f"새 서버에서 다시 받기({attempt + 1}/{attempts})" if retry else
               f"{why_mof} · {mrec.get('since')}부터"
               + (f" · {mrec['at'][5:10]}에 알림 — 받을 때까지 다시 알리지 않음" if mrec.get("at") and not mof_tell else
                  " · 내일도 못 받으면 한 번 알림" if mof_day1 else "") if mof else f"{why_net} · {since}부터"))
    for key, (lb, err, had) in MOF_ERR.items():   # v1.13 미룬 해수부 자료 줄 — 해수부 서버 쪽 장애로 알리지 않는 날은 [WARN]·'실패'·오류 원문 없이
        if mof and not mof_tell:
            log(f"  {lb}: 해수부 서버 연결 끊김·시간 초과 — "
                + (f"{mrec['at'][5:10]}에 알린 장애 그대로 · 받을 때까지 다시 알리지 않음" if mrec.get("at") else "내일도 못 받으면 한 번 알림")
                + f" · {'이전 값 유지' if had else '값 없음'}")
        else:
            log(f"  [WARN] {lb} 실패 — {err}" + (" · 이전 값 유지" if had else " · 값 없음"))
    if not retry:
        # 한 실행 '절반 이상' — 기존 8개(오픈 API 3개 빼고), 다시 받기가 끝난 차례에서 합친 상태로 셈(1차 결과 + 다시 받은 자료).
        # v1.3 이 서버가 연결 시험에서 막혀 못 받은 관세청 파일은 뺌(연결 알림이 따로 · 분모는 8 그대로) — 5xx·요청 중 오류는 셈
        base = [LABELS[k] for k in LABELS if k not in DGK_BLOCKS]
        skip = {LABELS[k] for k in net if k not in DGK_BLOCKS} if urlsplit(KCS_PAGE).hostname in DGK_BLOCKED else set()
        known = {LABELS[k] for k in ONCE_KEYS if f"{k}:" in told and k not in DGK_BLOCKS}   # v1.10 기록이 있는 관세청 자료(이미 알렸거나 오늘 '오래된 이전 값'으로 알림)
        skip |= known
        pq = {LABELS[k] for k in PW_KINDS if isinstance(out.get(k), dict) and out[k].get("pw_quiet")}   # v1.14 원본 갱신 멈춤·이미 알린 PortWatch 블록
        skip |= pq
        whole = [x for x in status["kept"] + status["failed"] if "(" not in x]
        n_all, n_bad = len(base), len([x for x in whole if x in base and x not in skip])
        if n_bad * 2 >= n_all:   # 8개 중 4개 이상(v1의 7개 중 '절반 넘게'와 같은 4개)
            bad_all = status["kept"] + status["failed"]
            extra = [x for x in bad_all if x.split("(")[0] not in base or x in skip]   # 기준 밖 — 따로 적음
            extra = [x for x in extra if x not in known and x not in pq]   # v1.10 이미 알린 관세청 자료는 이름 대신 개수만(v1.14 PortWatch도)
            nk = len([x for x in bad_all if x in known])
            npq = len([x for x in bad_all if x in pq])
            soft_fail(f"물류 자료 {n_all}개 중 {n_bad}개 못 받음 — " + ", ".join(x for x in bad_all if x not in extra and x not in known and x not in pq)
                      + (f" (기준 밖 공공데이터포털도 못 받음: {', '.join(extra)})" if extra else "")
                      + (f" · 이미 알린 관세청 자료 {nk}개 뺌" if nk else "")
                      + (f" · 원본 갱신 멈춤·이미 알린 PortWatch {npq}개 뺌" if npq else ""))
    if DGK_NOKEY:   # v1.2 키가 이 단계에 안 넘어옴 — 저장소 설정 문제(포털 문제 아님)
        soft_fail(f"공공데이터포털 인증키 없음 — GitHub Secrets {DGK_KEY_ENV} 등록과 update.yml 물류 단계 env 줄 확인")
    elif DGK_AUTH:   # v1.2 인증키 오류는 기다려도 안 풀림 — 바로 알림(공공데이터포털 마이페이지에서 활용신청·기간 확인)
        soft_fail("공공데이터포털 인증키 오류(" + ", ".join(dict.fromkeys(DGK_AUTH)) + ") — 마이페이지 활용신청 상태·기간 확인")
    if mof_tell:   # v1.13 해수부 서버 쪽 장애 — 이 장애에 한 번만(그 뒤 받을 때까지 조용히)
        soft_fail(f"공공데이터포털 연결 오류 {nd_m + 1}일째({mrec['since']}부터) — 오늘 {why_mof} · 이전 값 유지: "
                  f"{', '.join(LABELS[k] for k in m_net)} · 받을 때까지 다시 알리지 않음")
    if net and final and since and not mof:   # v1.3 서버를 다 바꿔도 막힌 날이 이틀째 — 하루는 운이 나쁠 수 있어 기다림
        try:
            nd = (today - datetime.date.fromisoformat(since)).days
        except ValueError:   # v1.13 손상된 날짜 — 알리는 쪽
            nd = 1
        if nd >= 1:   # 머리말은 화면(수집 상태)과 같게 — 모두 막힘이면 '연결 안 됨', 아니면 '연결 오류'
            soft_fail(f"공공데이터포털 연결 {'안 됨' if allb else '오류'} {nd + 1}일째({since}부터) — 오늘 {why_net} · "
                      f"이전 값 유지: {', '.join(LABELS[k] for k in net)}")

    if old:
        soft_fail("오래된 이전 값·값 없음: " + ", ".join(old))


if __name__ == "__main__":
    main()
