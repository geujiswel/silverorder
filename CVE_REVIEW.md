# CVE Review Notes

이 문서는 2026년 6월 기준으로 Flask 계열 의존성에서 특히 주의한 CVE 대응 메모입니다.

## 적용한 의존성 기준

```text
Flask>=3.1.3,<3.2
Werkzeug>=3.1.8,<3.2
Jinja2>=3.1.6,<3.2
```

## 반영한 판단

### Flask

Flask 3.1.2 이하에는 세션 접근 시 일부 경우 `Vary: Cookie` 헤더가 누락될 수 있는 CVE-2026-27205가 보고되었습니다. 수정 버전은 Flask 3.1.3입니다. 따라서 최소 버전을 3.1.3으로 올렸고, API/HTML 응답에는 `Cache-Control: no-store, private`와 `Vary: Cookie`도 명시했습니다.

### Jinja2

Jinja2 3.1.5 이전에는 샌드박스/템플릿 처리 관련 CVE-2024-56201, CVE-2024-56326이 보고되었습니다. 수정 버전은 3.1.5 이상이며, 현재 최신 3.1.6 기준으로 지정했습니다. 이 앱은 사용자 업로드 템플릿 기능도 제공하지 않습니다.

### Werkzeug

Werkzeug는 Flask의 WSGI 계층에서 중요합니다. 2024년에는 Windows/Python 특정 조건에서 안전 경로 처리 관련 CVE가 있었고, 최신 안정 버전 계열을 사용하도록 `Werkzeug>=3.1.8,<3.2`로 지정했습니다.

## 운영 전 점검 명령

```bash
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
pip-audit
bandit -r . -x .venv
python -m py_compile app.py wsgi.py
```

주의: CVE 데이터는 계속 바뀝니다. 배포 직전에는 반드시 다시 `pip-audit`을 실행해야 합니다.
