from pydantic import BaseModel
from datetime import datetime
from typing import Optional


# ─────────────────────────────────────────────────────────────
#  상담 신청 스키마
# ─────────────────────────────────────────────────────────────
class ConsultationCreate(BaseModel):
    name:    str
    phone:   str
    region:  Optional[str] = None
    message: str


class ConsultationResponse(BaseModel):
    id:         int
    name:       str
    phone:      str
    region:     Optional[str]
    message:    str
    is_read:    bool
    created_at: datetime

    class Config:
        from_attributes = True


# ─────────────────────────────────────────────────────────────
#  주요 수행 사건 스키마
# ─────────────────────────────────────────────────────────────
class CaseCreate(BaseModel):
    case_key:     Optional[str] = None   # 미입력 시 서버에서 자동 생성
    filter:       str                    # "형사" | "민사" | "노동" | 기타
    category:     str
    title:        str
    subtitle:     str = ""
    result:       str
    description:  str = ""
    images:       str = "[]"             # JSON 배열 문자열
    sort_order:   int = 0
    is_published: bool = True


class CaseUpdate(BaseModel):
    case_key:     Optional[str]  = None
    filter:       Optional[str]  = None
    category:     Optional[str]  = None
    title:        Optional[str]  = None
    subtitle:     Optional[str]  = None
    result:       Optional[str]  = None
    description:  Optional[str]  = None
    images:       Optional[str]  = None
    sort_order:   Optional[int]  = None
    is_published: Optional[bool] = None


class CaseResponse(BaseModel):
    id:           int
    case_key:     Optional[str]
    filter:       str
    category:     str
    title:        str
    subtitle:     str
    result:       str
    description:  str
    images:       str
    sort_order:   int
    is_published: bool
    created_at:   datetime

    class Config:
        from_attributes = True
