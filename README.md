# 법무법인 문평 웹사이트

**Law Firm MoonPyung Official Website**

[https://www.moonpyung.net](https://www.moonpyung.net)

## 소개

법무법인 문평의 공식 웹사이트입니다. 법인 소개, 구성원 안내, 주요 수행 사건, 온라인 상담 신청 기능을 제공합니다.

## 주요 기능

- **법인 소개** - 법무법인 문평 소개 및 찾아오시는 길
- **구성원 소개** - 변호사 프로필 및 주요 경력
- **주요 수행 사건** - 형사/민사/노동 분야별 사건 목록 및 상세 페이지
- **온라인 상담 신청** - 이름, 연락처, 문의 내용 접수
- **관리자 대시보드** - 상담 신청 관리, 사건 등록/수정/삭제, 이미지 업로드

## 기술 스택

- **Backend**: FastAPI (Python)
- **Database**: SQLite
- **Frontend**: HTML / CSS / JavaScript (Vanilla)
- **Server**: AWS Lightsail (Ubuntu)
- **Web Server**: Nginx (Reverse Proxy, SSL)
- **ASGI**: Uvicorn

## 프로젝트 구조

```
├── app/
│   ├── main.py           # FastAPI 앱 + 관리자 페이지
│   ├── database.py       # DB 연결 설정
│   ├── models.py         # SQLAlchemy 모델 (Case, Consultation)
│   ├── schemas.py        # Pydantic 스키마
│   └── seed_data.py      # 초기 사건 데이터
├── static/
│   ├── index.html        # 메인 홈페이지
│   ├── members.html      # 구성원 소개
│   ├── news.html         # 주요 수행 사건 목록
│   ├── case.html         # 사건 상세
│   ├── style.css         # 스타일시트
│   └── main.js           # 공통 JavaScript
├── nginx.conf            # Nginx 설정 예시
├── requirements.txt      # Python 패키지 목록
└── .env.example          # 환경 변수 템플릿
```

## 환경 변수 (.env)

`.env.example`을 복사하여 `.env`로 저장 후 값을 설정합니다.

```env
ADMIN_KEY=관리자-비밀키
ADMIN_SECRET_URL=관리자-페이지-경로
DATABASE_URL=sqlite:///./moonpyung.db
```

## 실행 방법

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## 라이선스

All Rights Reserved. 이 프로젝트의 코드를 무단으로 복사, 수정, 배포할 수 없습니다.
