from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean
from datetime import datetime
from .database import Base


# ─────────────────────────────────────────────────────────────
#  상담 신청 테이블
# ─────────────────────────────────────────────────────────────
class Consultation(Base):
    __tablename__ = "consultations"

    id         = Column(Integer, primary_key=True, index=True)
    name       = Column(String(50),  nullable=False)
    phone      = Column(String(30),  nullable=False)
    region     = Column(String(50),  nullable=True)
    message    = Column(Text,        nullable=False)
    is_read    = Column(Boolean,     default=False)
    created_at = Column(DateTime,    default=datetime.now)


# ─────────────────────────────────────────────────────────────
#  주요 수행 사건 테이블
# ─────────────────────────────────────────────────────────────
class Case(Base):
    __tablename__ = "cases"

    id           = Column(Integer,     primary_key=True, index=True)
    case_key     = Column(String(50),  unique=True, index=True, nullable=True)
    # "형사" | "민사" | "노동" | 추가 분류 자유롭게 지정
    filter       = Column(String(20),  nullable=False)
    # 세부 카테고리 (예: "공무집행방해", "손해배상" 등)
    category     = Column(String(100), nullable=False)
    title        = Column(String(500), nullable=False)
    subtitle     = Column(String(1000),nullable=False, default="")
    result       = Column(String(200), nullable=False)
    description  = Column(Text,        nullable=False, default="")
    # 이미지 경로 목록 — JSON 배열 문자열로 저장
    # 예: '["cases/사건 1.avif", "cases/사건 1-2.avif"]'
    images       = Column(Text,        nullable=False, default="[]")
    sort_order   = Column(Integer,     default=0)
    is_published = Column(Boolean,     default=True)
    created_at   = Column(DateTime,    default=datetime.now)
