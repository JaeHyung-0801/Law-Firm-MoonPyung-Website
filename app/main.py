import os
import shutil
from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException, Request, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .database import get_db, engine, SessionLocal
from .models import Base, Consultation, Case
from .schemas import (
    ConsultationCreate, ConsultationResponse,
    CaseCreate, CaseUpdate, CaseResponse,
)
from .seed_data import CASES_SEED

# DB 테이블 자동 생성
Base.metadata.create_all(bind=engine)

app = FastAPI(title="법무법인 문평 API")

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST", "GET", "PUT", "DELETE"],
    allow_headers=["*"],
)

# 환경변수
ADMIN_KEY        = os.getenv("ADMIN_KEY",        "")
ADMIN_SECRET_URL = os.getenv("ADMIN_SECRET_URL", "")


# ──────────────────────────────────────────
#  서버 시작 시 초기 데이터 삽입
# ──────────────────────────────────────────
@app.on_event("startup")
def seed_cases():
    """cases 테이블이 비어 있을 때만 19개 초기 사건 데이터를 삽입합니다."""
    db = SessionLocal()
    try:
        if db.query(Case).count() == 0:
            for data in CASES_SEED:
                db.add(Case(**data))
            db.commit()
    finally:
        db.close()


# ──────────────────────────────────────────
#  PUBLIC API — 사건 목록 / 상세
# ──────────────────────────────────────────
@app.get("/api/cases")
def list_cases(db: Session = Depends(get_db)):
    """공개 사건 목록 반환 (sort_order 오름차순)"""
    rows = (
        db.query(Case)
        .filter(Case.is_published == True)
        .order_by(Case.sort_order, Case.id)
        .all()
    )
    return [CaseResponse.from_orm(r) for r in rows]


@app.get("/api/cases/{ref}")
def get_case(ref: str, db: Session = Depends(get_db)):
    """단일 사건 반환 — ref 는 정수 ID 또는 case_key 문자열 모두 허용"""
    try:
        case_id = int(ref)
        case = db.query(Case).filter(Case.id == case_id).first()
    except ValueError:
        case = db.query(Case).filter(Case.case_key == ref).first()

    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return CaseResponse.from_orm(case)


# ──────────────────────────────────────────
#  PUBLIC API — 상담 신청 접수
# ──────────────────────────────────────────
@app.post("/api/consult")
def create_consultation(data: ConsultationCreate, db: Session = Depends(get_db)):
    consultation = Consultation(
        name=data.name,
        phone=data.phone,
        region=data.region,
        message=data.message,
        created_at=datetime.now(),
    )
    db.add(consultation)
    db.commit()
    db.refresh(consultation)
    return {"status": "ok", "id": consultation.id}


# ──────────────────────────────────────────
#  ADMIN API — 상담 신청 관리
# ──────────────────────────────────────────
@app.get("/api/admin/consults")
def get_consultations(key: str, db: Session = Depends(get_db)):
    if key != ADMIN_KEY:
        raise HTTPException(status_code=403, detail="Forbidden")
    rows = db.query(Consultation).order_by(Consultation.created_at.desc()).all()
    return [ConsultationResponse.from_orm(r) for r in rows]


@app.post("/api/admin/consults/{consult_id}/read")
def mark_read(consult_id: int, key: str, db: Session = Depends(get_db)):
    if key != ADMIN_KEY:
        raise HTTPException(status_code=403, detail="Forbidden")
    row = db.query(Consultation).filter(Consultation.id == consult_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    row.is_read = True
    db.commit()
    return {"status": "ok"}


# ──────────────────────────────────────────
#  ADMIN API — 사건 관리 CRUD
# ──────────────────────────────────────────
@app.get("/api/admin/cases")
def admin_list_cases(key: str, db: Session = Depends(get_db)):
    """관리자 전용 — 비공개 포함 전체 사건 목록"""
    if key != ADMIN_KEY:
        raise HTTPException(status_code=403, detail="Forbidden")
    rows = db.query(Case).order_by(Case.sort_order, Case.id).all()
    return [CaseResponse.from_orm(r) for r in rows]


@app.post("/api/admin/cases")
def create_case(data: CaseCreate, key: str, db: Session = Depends(get_db)):
    if key != ADMIN_KEY:
        raise HTTPException(status_code=403, detail="Forbidden")

    case = Case(
        case_key     = data.case_key,
        filter       = data.filter,
        category     = data.category,
        title        = data.title,
        subtitle     = data.subtitle,
        result       = data.result,
        description  = data.description,
        images       = data.images,
        sort_order   = data.sort_order,
        is_published = data.is_published,
        created_at   = datetime.now(),
    )
    db.add(case)
    db.commit()
    db.refresh(case)

    # case_key 미입력 시 자동 생성: "case-{id}"
    if not case.case_key:
        case.case_key = f"case-{case.id}"
        db.commit()
        db.refresh(case)

    return CaseResponse.from_orm(case)


@app.put("/api/admin/cases/{case_id}")
def update_case(case_id: int, data: CaseUpdate, key: str, db: Session = Depends(get_db)):
    if key != ADMIN_KEY:
        raise HTTPException(status_code=403, detail="Forbidden")
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(case, field, value)
    db.commit()
    db.refresh(case)
    return CaseResponse.from_orm(case)


@app.delete("/api/admin/cases/{case_id}")
def delete_case(case_id: int, key: str, db: Session = Depends(get_db)):
    if key != ADMIN_KEY:
        raise HTTPException(status_code=403, detail="Forbidden")
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Not found")
    db.delete(case)
    db.commit()
    return {"status": "ok"}


# ──────────────────────────────────────────
#  ADMIN API — 이미지 업로드
# ──────────────────────────────────────────
@app.post("/api/admin/upload-image")
async def upload_image(key: str, file: UploadFile = File(...)):
    """사건 이미지를 static/cases/ 폴더에 저장하고 경로를 반환합니다."""
    if key != ADMIN_KEY:
        raise HTTPException(status_code=403, detail="Forbidden")

    os.makedirs("static/cases", exist_ok=True)
    filename = file.filename
    save_path = f"static/cases/{filename}"

    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    return {"path": f"cases/{filename}", "filename": filename}


# ──────────────────────────────────────────
#  관리자 페이지 (비공개 URL — 환경변수 경로로 고정 등록)
# ──────────────────────────────────────────
@app.get(f"/{ADMIN_SECRET_URL}", response_class=HTMLResponse, include_in_schema=False)
def admin_page():
    admin_key = ADMIN_KEY
    html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>관리자 대시보드 | 법무법인 문평</title>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: 'Pretendard', 'Apple SD Gothic Neo', sans-serif; background: #f4f3ef; color: #1a1a2e; font-size: 16px; }}

    /* ── 레이아웃 ── */
    header {{ background: #1a2a4a; color: #fff; padding: 20px 36px; display: flex; align-items: center; justify-content: space-between; }}
    header h1 {{ font-size: 22px; font-weight: 700; }}
    header span {{ font-size: 14px; opacity: 0.65; }}
    .container {{ max-width: 1200px; margin: 36px auto; padding: 0 28px; }}

    /* ── 탭 ── */
    .tab-nav {{ display: flex; gap: 0; margin-bottom: 0; border-bottom: 2px solid #1a2a4a; }}
    .tab-btn {{ padding: 13px 32px; font-size: 16px; font-weight: 600; cursor: pointer; border: none;
                background: #e8e5df; color: #666; border-radius: 8px 8px 0 0; margin-right: 4px;
                transition: all .15s; }}
    .tab-btn.active {{ background: #1a2a4a; color: #fff; }}

    /* ── 통계 카드 ── */
    .stats {{ display: flex; gap: 16px; margin: 28px 0 24px; flex-wrap: wrap; }}
    .stat-card {{ background: #fff; border-radius: 10px; padding: 22px 28px; flex: 1; min-width: 130px;
                  box-shadow: 0 2px 12px rgba(0,0,0,.06); }}
    .stat-card .num {{ font-size: 36px; font-weight: 800; color: #1a2a4a; }}
    .stat-card .label {{ font-size: 15px; color: #888; margin-top: 4px; }}
    .stat-card.red .num {{ color: #c0392b; }}
    .stat-card.blue .num {{ color: #1a56db; }}
    .stat-card.green .num {{ color: #2e7d32; }}

    /* ── 테이블 ── */
    .tbl-wrap {{ background: #fff; border-radius: 10px; overflow: hidden;
                 box-shadow: 0 2px 12px rgba(0,0,0,.06); }}
    table {{ width: 100%; border-collapse: collapse; }}
    thead {{ background: #1a2a4a; color: #fff; }}
    th, td {{ padding: 16px 18px; text-align: left; font-size: 16px; border-bottom: 1px solid #f0ede8; }}
    th {{ font-weight: 600; font-size: 15px; letter-spacing: .3px; }}
    tr.unread {{ background: #fffbf5; }}
    tr:hover {{ background: #f9f8f5; }}
    td.msg {{ max-width: 300px; white-space: pre-wrap; word-break: break-all; font-size: 15px; }}
    td.title-cell {{ max-width: 260px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}

    /* ── 배지 ── */
    .badge {{ display: inline-block; padding: 5px 14px; border-radius: 20px; font-size: 14px; font-weight: 600; }}
    .badge.new  {{ background: #fde8e8; color: #c0392b; }}
    .badge.done {{ background: #e8f5e9; color: #2e7d32; }}
    .filter-badge {{ display: inline-block; padding: 5px 14px; border-radius: 12px; font-size: 14px; font-weight: 700; }}
    .filter-badge.형사 {{ background: #fde8e8; color: #c0392b; }}
    .filter-badge.민사 {{ background: #e8f0fe; color: #1a56db; }}
    .filter-badge.노동 {{ background: #e8f5e9; color: #2e7d32; }}
    .filter-badge.other {{ background: #f3e8ff; color: #7e22ce; }}
    .pub-badge {{ display: inline-block; padding: 5px 14px; border-radius: 20px; font-size: 14px; font-weight: 600; }}
    .pub-badge.on  {{ background: #e8f5e9; color: #2e7d32; }}
    .pub-badge.off {{ background: #f0ede8; color: #999; }}

    /* ── 버튼 ── */
    .btn {{ display: inline-flex; align-items: center; gap: 5px; padding: 8px 16px; border-radius: 6px;
            border: none; font-size: 14px; font-weight: 600; cursor: pointer; transition: all .15s; }}
    .btn-read  {{ background: #1a2a4a; color: #fff; }}
    .btn-read:hover {{ background: #2a3d6b; }}
    .btn-edit  {{ background: #e8f0fe; color: #1a2a4a; }}
    .btn-edit:hover {{ background: #c7d9ff; }}
    .btn-del   {{ background: #fde8e8; color: #c0392b; margin-left: 4px; }}
    .btn-del:hover {{ background: #fcc; }}
    .btn-add   {{ background: #1a2a4a; color: #fff; padding: 11px 24px; font-size: 15px; border-radius: 8px;
                  border: none; font-weight: 600; cursor: pointer; }}
    .btn-add:hover {{ background: #2a3d6b; }}
    .btn-pub   {{ padding: 7px 16px; border-radius: 5px; border: none; font-size: 14px; font-weight: 600;
                  cursor: pointer; }}
    .btn-pub.on  {{ background: #e8f5e9; color: #2e7d32; }}
    .btn-pub.off {{ background: #f0ede8; color: #999; }}

    /* ── 케이스 필터 탭 ── */
    .case-filter {{ display: flex; gap: 8px; margin-bottom: 18px; flex-wrap: wrap; }}
    .cf-btn {{ padding: 7px 20px; border-radius: 20px; border: 1.5px solid #ccc; background: #fff;
               font-size: 14px; font-weight: 600; cursor: pointer; transition: all .15s; }}
    .cf-btn.active {{ background: #1a2a4a; color: #fff; border-color: #1a2a4a; }}

    /* ── 모달 ── */
    .modal-overlay {{ display: none; position: fixed; inset: 0; background: rgba(0,0,0,.6);
                      z-index: 9999; align-items: center; justify-content: center; padding: 20px; }}
    .modal-overlay.open {{ display: flex; }}
    .modal-box {{ background: #fff; border-radius: 14px; padding: 36px; width: 100%; max-width: 700px;
                  max-height: 90vh; overflow-y: auto; box-shadow: 0 20px 60px rgba(0,0,0,.25); }}
    .modal-box h2 {{ font-size: 22px; font-weight: 700; color: #1a2a4a; margin-bottom: 28px; }}
    .form-row {{ margin-bottom: 18px; }}
    .form-label {{ display: block; font-size: 14px; font-weight: 700; color: #555; margin-bottom: 7px; letter-spacing: .3px; }}
    .form-input {{ width: 100%; padding: 11px 14px; border: 1.5px solid #ddd; border-radius: 7px; font-size: 15px; font-family: inherit; }}
    .form-input:focus {{ outline: none; border-color: #1a2a4a; }}
    .form-textarea {{ min-height: 160px; resize: vertical; line-height: 1.7; }}
    .form-row-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }}
    .form-footer {{ display: flex; gap: 10px; justify-content: flex-end; margin-top: 28px; padding-top: 22px; border-top: 1px solid #eee; }}
    .btn-save   {{ background: #1a2a4a; color: #fff; padding: 12px 30px; border-radius: 8px; border: none; font-size: 16px; font-weight: 700; cursor: pointer; }}
    .btn-save:hover {{ background: #2a3d6b; }}
    .btn-cancel {{ background: #f0ede8; color: #555; padding: 12px 24px; border-radius: 8px; border: none; font-size: 16px; font-weight: 600; cursor: pointer; }}

    /* ── 이미지 업로드 ── */
    .img-upload-area {{ border: 2px dashed #ccc; border-radius: 8px; padding: 16px 18px; background: #fafafa; }}
    .img-upload-inner {{ display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }}
    .img-chips {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }}
    .img-chip {{ display: inline-flex; align-items: center; gap: 6px; background: #e8f0fe; border-radius: 20px;
                 padding: 5px 13px; font-size: 13px; color: #1a2a4a; font-weight: 500; }}
    .img-chip button {{ background: none; border: none; cursor: pointer; color: #c0392b; font-size: 15px; line-height: 1; padding: 0 1px; }}
    .upload-btn {{ background: #1a2a4a; color: #fff; padding: 9px 18px; border-radius: 6px; border: none; font-size: 14px; font-weight: 600; cursor: pointer; white-space: nowrap; }}
    .upload-btn:disabled {{ opacity: .5; cursor: default; }}

    /* ── 기타 ── */
    .toolbar {{ display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; flex-wrap: wrap; gap: 10px; }}
    .empty {{ text-align: center; padding: 50px; color: #aaa; font-size: 16px; }}
    #loading {{ text-align: center; padding: 50px; color: #aaa; }}
    .tab-content {{ padding-top: 28px; }}
  </style>
</head>
<body>
<header>
  <h1>炆坪 &nbsp; 관리자 대시보드</h1>
  <span id="lastUpdate">로딩 중...</span>
</header>

<div class="container">

  <!-- 탭 네비게이션 -->
  <div class="tab-nav">
    <button class="tab-btn active" id="tab-consults" onclick="showTab('consults')">📋 상담 신청</button>
    <button class="tab-btn"        id="tab-cases"    onclick="showTab('cases')">⚖️ 수행 사건</button>
  </div>

  <!-- ════════════════════════════════════
       탭 1: 상담 신청 관리
  ════════════════════════════════════ -->
  <div id="section-consults" class="tab-content">
    <div class="stats">
      <div class="stat-card">       <div class="num" id="cTotal">-</div>  <div class="label">전체 신청</div></div>
      <div class="stat-card red">   <div class="num" id="cUnread">-</div> <div class="label">미확인</div></div>
    </div>
    <div id="cLoading">데이터를 불러오는 중...</div>
    <div class="tbl-wrap" id="cTableWrap" style="display:none">
      <table>
        <thead><tr><th>#</th><th>접수일시</th><th>이름</th><th>연락처</th><th>지역</th><th>문의내용</th><th>상태</th><th>처리</th></tr></thead>
        <tbody id="cTbody"></tbody>
      </table>
    </div>
    <p class="empty" id="cEmpty" style="display:none">아직 접수된 상담 신청이 없습니다.</p>
  </div>

  <!-- ════════════════════════════════════
       탭 2: 수행 사건 관리
  ════════════════════════════════════ -->
  <div id="section-cases" class="tab-content" style="display:none">
    <div class="stats">
      <div class="stat-card">        <div class="num" id="casTotal">-</div>  <div class="label">전체 사건</div></div>
      <div class="stat-card red">    <div class="num" id="casForm">-</div>   <div class="label">형사</div></div>
      <div class="stat-card blue">   <div class="num" id="casCivil">-</div>  <div class="label">민사</div></div>
      <div class="stat-card green">  <div class="num" id="casLabor">-</div>  <div class="label">노동</div></div>
    </div>

    <div class="toolbar">
      <div class="case-filter">
        <button class="cf-btn active" onclick="filterCases('all',this)">전체</button>
        <button class="cf-btn"        onclick="filterCases('형사',this)">형사</button>
        <button class="cf-btn"        onclick="filterCases('민사',this)">민사</button>
        <button class="cf-btn"        onclick="filterCases('노동',this)">노동</button>
      </div>
      <button class="btn-add" onclick="openCaseModal(null)">+ 새 사건 등록</button>
    </div>

    <div id="casLoading">데이터를 불러오는 중...</div>
    <div class="tbl-wrap" id="casTableWrap" style="display:none">
      <table>
        <thead><tr>
          <th style="width:46px">순서</th>
          <th style="width:64px">분류</th>
          <th style="width:90px">카테고리</th>
          <th>제목</th>
          <th style="width:150px">결과</th>
          <th style="width:64px">공개</th>
          <th style="width:100px">처리</th>
        </tr></thead>
        <tbody id="casTbody"></tbody>
      </table>
    </div>
    <p class="empty" id="casEmpty" style="display:none">등록된 사건이 없습니다.</p>
  </div>

</div><!-- /container -->


<!-- ════════════════════════════════════
     사건 등록·수정 모달
════════════════════════════════════ -->
<div class="modal-overlay" id="caseModal">
  <div class="modal-box">
    <h2 id="modalTitle">사건 등록</h2>
    <input type="hidden" id="editCaseId" value="">

    <div class="form-row-2">
      <div class="form-row">
        <label class="form-label">사건 키 (URL용, 미입력 시 자동)</label>
        <input class="form-input" id="fKey" placeholder="예: case-20">
      </div>
      <div class="form-row">
        <label class="form-label">순서 번호</label>
        <input class="form-input" id="fOrder" type="number" value="0">
      </div>
    </div>

    <div class="form-row-2">
      <div class="form-row">
        <label class="form-label">분류 *</label>
        <select class="form-input" id="fFilter">
          <option value="형사">형사</option>
          <option value="민사">민사</option>
          <option value="노동">노동</option>
          <option value="기타">기타</option>
        </select>
      </div>
      <div class="form-row">
        <label class="form-label">카테고리 *</label>
        <input class="form-input" id="fCategory" placeholder="예: 특경가법위반(횡령)">
      </div>
    </div>

    <div class="form-row">
      <label class="form-label">제목 *</label>
      <input class="form-input" id="fTitle" placeholder="사건 제목을 입력하세요">
    </div>

    <div class="form-row">
      <label class="form-label">부제목 (한 줄 요약)</label>
      <input class="form-input" id="fSubtitle" placeholder="결과를 포함한 한 줄 설명">
    </div>

    <div class="form-row">
      <label class="form-label">최종 결과 *</label>
      <input class="form-input" id="fResult" placeholder="예: 불기소(무혐의) 결정">
    </div>

    <div class="form-row">
      <label class="form-label">사건 경위 (상세 내용)</label>
      <textarea class="form-input form-textarea" id="fDesc" placeholder="사건의 배경, 변론 내용, 결과를 상세히 입력하세요..."></textarea>
    </div>

    <div class="form-row">
      <label class="form-label">공개 여부</label>
      <select class="form-input" id="fPublished" style="width:auto">
        <option value="true">공개</option>
        <option value="false">비공개</option>
      </select>
    </div>

    <div class="form-row">
      <label class="form-label">사건 이미지</label>
      <div class="img-upload-area">
        <div class="img-upload-inner">
          <input type="file" id="imgFileInput" accept=".jpg,.jpeg,.png,.avif,.webp,.gif" multiple style="font-size:14px; flex:1;">
          <button class="upload-btn" id="uploadBtn" onclick="uploadImages()">업로드</button>
        </div>
        <div class="img-chips" id="imgChips"></div>
      </div>
      <input type="hidden" id="fImages" value="[]">
    </div>

    <div class="form-footer">
      <button class="btn-cancel" onclick="closeCaseModal()">취소</button>
      <button class="btn-save"   onclick="saveCaseForm()">저장</button>
    </div>
  </div>
</div>


<script>
const ADMIN_KEY = '{admin_key}';
let allCases    = [];
let currentCaseFilter = 'all';
let currentImages = [];   // 현재 모달의 이미지 경로 배열

/* ═══════════════════════════════════
   탭 전환
═══════════════════════════════════ */
function showTab(tab) {{
  document.getElementById('section-consults').style.display = (tab === 'consults') ? '' : 'none';
  document.getElementById('section-cases').style.display    = (tab === 'cases')    ? '' : 'none';
  document.getElementById('tab-consults').classList.toggle('active', tab === 'consults');
  document.getElementById('tab-cases').classList.toggle('active',    tab === 'cases');
  if (tab === 'consults') loadConsults();
  else                    loadCases();
}}

/* ═══════════════════════════════════
   상담 신청 탭
═══════════════════════════════════ */
async function loadConsults() {{
  try {{
    const res  = await fetch('/api/admin/consults?key=' + ADMIN_KEY);
    if (!res.ok) {{ alert('인증 실패'); return; }}
    const data = await res.json();

    document.getElementById('cLoading').style.display = 'none';
    document.getElementById('cTotal').textContent  = data.length;
    document.getElementById('cUnread').textContent = data.filter(d => !d.is_read).length;
    document.getElementById('lastUpdate').textContent = '최종 갱신: ' + new Date().toLocaleString('ko-KR');

    if (data.length === 0) {{
      document.getElementById('cEmpty').style.display = 'block';
      return;
    }}
    document.getElementById('cTableWrap').style.display = '';
    const tbody = document.getElementById('cTbody');
    tbody.innerHTML = '';
    data.forEach(d => {{
      const dt = new Date(d.created_at).toLocaleString('ko-KR');
      const tr = document.createElement('tr');
      if (!d.is_read) tr.className = 'unread';
      tr.innerHTML = `
        <td>${{d.id}}</td>
        <td style="white-space:nowrap">${{dt}}</td>
        <td><strong>${{d.name}}</strong></td>
        <td>${{d.phone}}</td>
        <td>${{d.region || '-'}}</td>
        <td class="msg">${{d.message}}</td>
        <td><span class="badge ${{d.is_read ? 'done' : 'new'}}">${{d.is_read ? '확인완료' : '신규'}}</span></td>
        <td>${{!d.is_read ? `<button class="btn btn-read" onclick="markRead(${{d.id}},this)">확인</button>` : ''}}</td>
      `;
      tbody.appendChild(tr);
    }});
  }} catch(e) {{
    document.getElementById('cLoading').textContent = '오류: ' + e.message;
  }}
}}

async function markRead(id, btn) {{
  await fetch('/api/admin/consults/' + id + '/read?key=' + ADMIN_KEY, {{method:'POST'}});
  loadConsults();
}}

/* ═══════════════════════════════════
   수행 사건 탭
═══════════════════════════════════ */
async function loadCases() {{
  try {{
    const res  = await fetch('/api/admin/cases?key=' + ADMIN_KEY);
    if (!res.ok) {{ alert('인증 실패'); return; }}
    allCases   = await res.json();

    document.getElementById('casLoading').style.display = 'none';
    document.getElementById('lastUpdate').textContent = '최종 갱신: ' + new Date().toLocaleString('ko-KR');

    // 통계 업데이트
    document.getElementById('casTotal').textContent = allCases.length;
    document.getElementById('casForm').textContent  = allCases.filter(c => c.filter === '형사').length;
    document.getElementById('casCivil').textContent = allCases.filter(c => c.filter === '민사').length;
    document.getElementById('casLabor').textContent = allCases.filter(c => c.filter === '노동').length;

    renderCasesTable(currentCaseFilter);
  }} catch(e) {{
    document.getElementById('casLoading').textContent = '오류: ' + e.message;
  }}
}}

function renderCasesTable(filterTag) {{
  currentCaseFilter = filterTag;
  const list = filterTag === 'all' ? allCases : allCases.filter(c => c.filter === filterTag);

  document.getElementById('casTableWrap').style.display = list.length ? '' : 'none';
  document.getElementById('casEmpty').style.display     = list.length ? 'none' : 'block';

  const tbody = document.getElementById('casTbody');
  tbody.innerHTML = '';

  list.forEach(c => {{
    const fClass = ['형사','민사','노동'].includes(c.filter) ? c.filter : 'other';
    const pubClass = c.is_published ? 'on' : 'off';
    const pubLabel = c.is_published ? '공개' : '비공개';
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td style="text-align:center">${{c.sort_order}}</td>
      <td><span class="filter-badge ${{fClass}}">${{c.filter}}</span></td>
      <td style="font-size:12px">${{c.category}}</td>
      <td class="title-cell" title="${{c.title}}">${{c.title}}</td>
      <td style="font-size:12px">${{c.result}}</td>
      <td>
        <button class="btn-pub ${{pubClass}}" onclick="togglePublish(${{c.id}},${{c.is_published}})">${{pubLabel}}</button>
      </td>
      <td>
        <button class="btn btn-edit" onclick="openCaseModal(${{c.id}})">편집</button>
        <button class="btn btn-del"  onclick="deleteCase(${{c.id}})">삭제</button>
      </td>
    `;
    tbody.appendChild(tr);
  }});
}}

function filterCases(tag, btn) {{
  document.querySelectorAll('.cf-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  renderCasesTable(tag);
}}

/* ═══════════════════════════════════
   사건 모달 — 열기/닫기
═══════════════════════════════════ */
function openCaseModal(caseId) {{
  const modal = document.getElementById('caseModal');
  modal.classList.add('open');
  currentImages = [];

  if (caseId === null) {{
    // 신규 등록
    document.getElementById('modalTitle').textContent = '새 사건 등록';
    document.getElementById('editCaseId').value = '';
    document.getElementById('fKey').value       = '';
    document.getElementById('fOrder').value     = allCases.length + 1;
    document.getElementById('fFilter').value    = '형사';
    document.getElementById('fCategory').value  = '';
    document.getElementById('fTitle').value     = '';
    document.getElementById('fSubtitle').value  = '';
    document.getElementById('fResult').value    = '';
    document.getElementById('fDesc').value      = '';
    document.getElementById('fPublished').value = 'true';
    document.getElementById('fImages').value    = '[]';
    document.getElementById('imgFileInput').value = '';
    renderImgChips();
  }} else {{
    // 수정
    const c = allCases.find(x => x.id === caseId);
    if (!c) return;
    document.getElementById('modalTitle').textContent = '사건 수정';
    document.getElementById('editCaseId').value = c.id;
    document.getElementById('fKey').value       = c.case_key || '';
    document.getElementById('fOrder').value     = c.sort_order;
    document.getElementById('fFilter').value    = c.filter;
    document.getElementById('fCategory').value  = c.category;
    document.getElementById('fTitle').value     = c.title;
    document.getElementById('fSubtitle').value  = c.subtitle;
    document.getElementById('fResult').value    = c.result;
    document.getElementById('fDesc').value      = c.description;
    document.getElementById('fPublished').value = c.is_published ? 'true' : 'false';
    try {{ currentImages = JSON.parse(c.images || '[]'); }} catch(e) {{ currentImages = []; }}
    document.getElementById('fImages').value = JSON.stringify(currentImages);
    renderImgChips();
  }}
}}

function closeCaseModal() {{
  document.getElementById('caseModal').classList.remove('open');
}}

/* ═══════════════════════════════════
   이미지 업로드
═══════════════════════════════════ */
async function uploadImages() {{
  const input  = document.getElementById('imgFileInput');
  const btn    = document.getElementById('uploadBtn');
  const files  = input.files;
  if (!files || files.length === 0) {{ alert('업로드할 파일을 선택해 주세요.'); return; }}

  btn.disabled    = true;
  btn.textContent = '업로드 중...';

  for (const file of files) {{
    const formData = new FormData();
    formData.append('file', file);
    try {{
      const res  = await fetch('/api/admin/upload-image?key=' + ADMIN_KEY, {{
        method: 'POST',
        body:   formData,
      }});
      if (res.ok) {{
        const data = await res.json();
        if (!currentImages.includes(data.path)) {{
          currentImages.push(data.path);
        }}
      }} else {{
        alert('업로드 실패: ' + file.name);
      }}
    }} catch(e) {{
      alert('네트워크 오류: ' + e.message);
    }}
  }}

  document.getElementById('fImages').value    = JSON.stringify(currentImages);
  document.getElementById('imgFileInput').value = '';
  btn.disabled    = false;
  btn.textContent = '업로드';
  renderImgChips();
}}

function renderImgChips() {{
  const wrap = document.getElementById('imgChips');
  wrap.innerHTML = '';
  currentImages.forEach((path, idx) => {{
    const chip = document.createElement('span');
    chip.className = 'img-chip';
    chip.innerHTML = `${{path}} <button onclick="removeImg(${{idx}})" title="제거">×</button>`;
    wrap.appendChild(chip);
  }});
}}

function removeImg(idx) {{
  currentImages.splice(idx, 1);
  document.getElementById('fImages').value = JSON.stringify(currentImages);
  renderImgChips();
}}

/* ═══════════════════════════════════
   사건 저장 (신규/수정)
═══════════════════════════════════ */
async function saveCaseForm() {{
  const caseId   = document.getElementById('editCaseId').value;
  const payload  = {{
    case_key:     document.getElementById('fKey').value.trim() || null,
    filter:       document.getElementById('fFilter').value,
    category:     document.getElementById('fCategory').value.trim(),
    title:        document.getElementById('fTitle').value.trim(),
    subtitle:     document.getElementById('fSubtitle').value.trim(),
    result:       document.getElementById('fResult').value.trim(),
    description:  document.getElementById('fDesc').value.trim(),
    images:       document.getElementById('fImages').value || '[]',
    sort_order:   parseInt(document.getElementById('fOrder').value) || 0,
    is_published: document.getElementById('fPublished').value === 'true',
  }};

  if (!payload.filter || !payload.category || !payload.title || !payload.result) {{
    alert('분류, 카테고리, 제목, 결과는 필수 입력 항목입니다.');
    return;
  }}

  try {{
    let res;
    if (caseId) {{
      // 수정
      res = await fetch('/api/admin/cases/' + caseId + '?key=' + ADMIN_KEY, {{
        method:  'PUT',
        headers: {{'Content-Type': 'application/json'}},
        body:    JSON.stringify(payload),
      }});
    }} else {{
      // 신규
      res = await fetch('/api/admin/cases?key=' + ADMIN_KEY, {{
        method:  'POST',
        headers: {{'Content-Type': 'application/json'}},
        body:    JSON.stringify(payload),
      }});
    }}

    if (res.ok) {{
      closeCaseModal();
      loadCases();
    }} else {{
      const err = await res.json();
      alert('저장 실패: ' + (err.detail || res.status));
    }}
  }} catch(e) {{
    alert('네트워크 오류: ' + e.message);
  }}
}}

/* ═══════════════════════════════════
   사건 삭제
═══════════════════════════════════ */
async function deleteCase(id) {{
  const c = allCases.find(x => x.id === id);
  if (!confirm(`"${{c ? c.title : id}}" 사건을 삭제하시겠습니까?\n이 작업은 되돌릴 수 없습니다.`)) return;
  try {{
    const res = await fetch('/api/admin/cases/' + id + '?key=' + ADMIN_KEY, {{method:'DELETE'}});
    if (res.ok) {{ loadCases(); }}
    else {{ alert('삭제 실패'); }}
  }} catch(e) {{
    alert('네트워크 오류: ' + e.message);
  }}
}}

/* ═══════════════════════════════════
   공개 여부 토글
═══════════════════════════════════ */
async function togglePublish(id, current) {{
  try {{
    const res = await fetch('/api/admin/cases/' + id + '?key=' + ADMIN_KEY, {{
      method:  'PUT',
      headers: {{'Content-Type': 'application/json'}},
      body:    JSON.stringify({{is_published: !current}}),
    }});
    if (res.ok) {{ loadCases(); }}
  }} catch(e) {{
    alert('오류: ' + e.message);
  }}
}}

/* ═══════════════════════════════════
   모달 외부 클릭 시 닫기
═══════════════════════════════════ */
document.getElementById('caseModal').addEventListener('click', function(e) {{
  if (e.target === this) closeCaseModal();
}});

/* ── 초기 로드 ── */
loadConsults();
setInterval(loadConsults, 60000);
</script>
</body>
</html>"""
    return HTMLResponse(content=html)


# ──────────────────────────────────────────
#  정적 파일 서빙 (반드시 마지막에 마운트)
# ──────────────────────────────────────────
app.mount("/", StaticFiles(directory="static", html=True), name="static")
