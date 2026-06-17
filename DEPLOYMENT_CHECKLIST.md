# DEPLOYMENT_CHECKLIST

## 배포 전 확인

- [ ] `SILVERORDER_SECRET_KEY`를 랜덤 값으로 설정했다.
- [ ] Flask `debug=False` 상태다.
- [ ] 서버가 HTTPS 뒤에서 동작한다.
- [ ] 실제 개인정보를 저장하지 않는다.
- [ ] 메뉴 가격은 서버에서만 최종 계산한다.
- [ ] `/api/stats`는 관리자 토큰으로 보호한다.
- [ ] DB 파일 백업 정책을 정했다.
- [ ] 이미지 파일 용량이 너무 크지 않은지 확인했다.
- [ ] 모바일 화면에서 버튼이 너무 많아 보이지 않는지 확인했다.
- [ ] 어르신 모드에서 버튼 높이와 글씨 크기가 충분한지 확인했다.

## 운영 구조 예시

```text
사용자 브라우저
↓ HTTPS
Nginx 또는 배포 플랫폼
↓
Flask 앱
↓
SQLite 또는 MySQL/PostgreSQL
```

## 나중에 MySQL로 바꿀 때

현재 SQLite 저장 코드를 분리해서 repository 계층으로 빼면 좋습니다.  
포트폴리오에서는 `SQLite로 먼저 만들고, 이후 MySQL로 교체 가능한 구조로 설계했다`고 설명할 수 있습니다.
