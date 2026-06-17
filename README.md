# 실버오더 Pro Release

노약자 친화형 키오스크 주문 연습 웹앱입니다.  
이번 버전은 **버튼 수를 줄이고**, 세부 선택은 **새 창처럼 뜨는 선택창** 안에서 한 단계씩 진행하도록 정리했습니다.

## 실행 방법 1: 프론트엔드만 확인

압축을 풀고 아래 파일을 브라우저로 열면 됩니다.

```text
public/index.html
```

이 경우 주문 저장은 브라우저 안에서만 연습용으로 처리됩니다.

## 실행 방법 2: Flask 백엔드까지 실행

Windows:

```bat
run_windows.bat
```

직접 실행:

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python app.py
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

브라우저에서 아래 주소로 접속합니다.

```text
http://127.0.0.1:5000
```

## 주요 기능

- 첫 화면 버튼 2개 중심: `연습하기`, `도움이 필요해요`
- 모드 선택, 주문 방식, 메뉴 종류, 결제 방법은 모달 창에서 단계별 선택
- 메뉴 사진과 배너 이미지 포함
- 이미지가 잘리지 않도록 CSS에서 `object-fit: contain` 적용
- 장바구니, 수량 변경, 주문 확인, 결제 연습, 주문 완료
- 주문번호와 걸린 시간 표시
- 큰 글씨, 음성 안내, 어르신 모드 설정
- Flask API 연동 시 주문 저장과 연습 로그 저장

## 보안 설계 포인트

- 프론트엔드가 보낸 가격을 서버가 믿지 않음
- 서버가 메뉴 ID와 옵션을 기준으로 금액 재계산
- CSRF 토큰 검증
- 요청 크기 제한
- 간단한 IP 기준 rate limit
- SQLite 파라미터 바인딩 사용
- 보안 헤더 적용
- `innerHTML` 대신 `textContent`, `createElement()` 중심 렌더링
- 개인정보를 수집하지 않는 연습 로그 구조

## 폴더 구조

```text
silverorder_pro_release/
├─ app.py
├─ requirements.txt
├─ run_windows.bat
├─ run_mac_linux.sh
├─ README.md
├─ SECURITY_NOTES.md
├─ DEPLOYMENT_CHECKLIST.md
├─ data/
│  └─ menus.json
└─ public/
   ├─ index.html
   ├─ style.css
   ├─ script.js
   └─ images/
      ├─ banner.jpg
      ├─ bulgogi.png
      ├─ chicken.png
      └─ ...
```

## 다음 확장 아이디어

- 관리자 통계 대시보드
- 단계별 소요 시간 분석
- 자주 막히는 단계 자동 추천
- 매장별 메뉴 관리 페이지
- 실제 결제 API 대신 연습용 결제 시뮬레이터

## 2026 UI/UX·보안 버그 수정 릴리스

이번 릴리스에서는 수행평가 시연과 실제 배포 가정을 동시에 고려해 다음 문제를 수정했습니다.

- 상단에 명확한 `처음으로` 버튼을 추가했습니다. 기존 로고 버튼만으로는 홈 이동 기능이 잘 드러나지 않는 문제가 있었습니다.
- 연습 화면 상단에도 `처음으로` 버튼과 현재 미션 요약을 추가했습니다.
- 매장/포장 선택을 놓치거나 잘못 골랐을 때 다시 선택할 수 있도록 `매장/포장 다시 선택` 버튼을 추가했습니다.
- 메뉴 종류 선택과 결제 단계로 넘어가기 전에 주문 방식이 비어 있으면 먼저 주문 방식을 선택하도록 막았습니다.
- 모달이 화면보다 커질 때 스크롤되도록 수정해 작은 화면에서 버튼이 잘리는 문제를 줄였습니다.
- 배너, 메뉴, 마스코트 이미지는 `object-fit: contain`을 기준으로 표시해 잘림을 최소화했습니다.
- 결과 전송 중 중복 클릭으로 같은 세션이 여러 번 완료 요청되는 것을 막기 위해 제출 잠금 상태를 추가했습니다.
- 배포 환경에서 메모리 기반 rate-limit 버킷이 과도하게 커지지 않도록 오래된 버킷 정리 로직을 추가했습니다.

수행평가 발표에서는 “처음에는 기능을 많이 넣었지만, 노약자 UI에서는 한 화면에 많은 버튼이 오히려 방해가 된다고 판단해 버튼을 단계별 모달로 묶고, 처음으로 이동과 매장/포장 재선택 같은 회복 기능을 추가했다”고 설명하면 됩니다.
