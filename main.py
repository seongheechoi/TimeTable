"""
대화형 주간 시간표 웹 서비스 - FastAPI Backend
================================================
- SQLite 기반 데이터 영구 저장
- 스케줄 CRUD API 제공
- React 프런트엔드 정적 파일 서빙
"""

import json
import sqlite3
import os
from contextlib import asynccontextmanager, contextmanager
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# ──────────────────────────────────────────────
# Pydantic Models
# ──────────────────────────────────────────────

class ScheduleBlock(BaseModel):
    id: Optional[int] = None
    day: str               # "월", "화", ... "일"
    start_time: str        # "09:00"
    end_time: str          # "10:00"
    subject: str           # "수학"
    color: str             # "#4CAF50"
    note: Optional[str] = ""

class ScheduleList(BaseModel):
    schedule: List[ScheduleBlock]

# ──────────────────────────────────────────────
# Database
# ──────────────────────────────────────────────

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schedule.db")

@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def init_db():
    """데이터베이스 초기화 및 테이블 생성"""
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS schedule (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                day TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                subject TEXT NOT NULL,
                color TEXT NOT NULL DEFAULT '#4CAF50',
                note TEXT DEFAULT ''
            )
        """)
        conn.commit()

        # 데이터가 없으면 초기 데이터 삽입
        count = conn.execute("SELECT COUNT(*) FROM schedule").fetchone()[0]
        if count == 0:
            print("📋 초기 데이터를 삽입합니다...")
            insert_initial_data(conn)
            print(f"✅ 초기 데이터 삽입 완료")
        else:
            print(f"✅ 기존 데이터 {count}개 유지 (초기화 건너뜀)")

def insert_initial_data(conn):
    """이미지 기반 초기 시간표 데이터 삽입"""
    initial_data = [
        # ── 월요일 (Monday) ──
        ("월", "07:00", "08:00", "피아노", "#9333EA", ""),
        ("월", "09:00", "10:30", "검정고시", "#22C55E", ""),
        ("월", "13:00", "15:00", "피아노", "#9333EA", ""),
        ("월", "15:30", "17:00", "작곡 숙제", "#22C55E", ""),
        ("월", "17:00", "17:30", "수학", "#F97316", ""),
        ("월", "18:20", "20:30", "피아노 레슨 및 연습", "#7C3AED", ""),
        ("월", "20:30", "22:20", "수영", "#06B6D4", ""),
        ("월", "22:30", "23:30", "EBS", "#EAB308", ""),

        # ── 화요일 (Tuesday) ──
        ("화", "07:00", "08:00", "피아노", "#9333EA", ""),
        ("화", "12:30", "15:00", "뮤플", "#F97316", ""),
        ("화", "15:30", "19:00", "작곡 레슨", "#4F46E5", ""),
        ("화", "22:30", "23:30", "EBS", "#EAB308", ""),

        # ── 수요일 (Wednesday) ──
        ("수", "07:00", "08:00", "피아노", "#9333EA", ""),
        ("수", "13:00", "15:00", "피아노", "#9333EA", ""),
        ("수", "15:30", "17:00", "작곡 숙제", "#22C55E", ""),
        ("수", "17:30", "18:20", "수학", "#F97316", ""),
        ("수", "18:30", "20:30", "피아노", "#9333EA", ""),
        ("수", "20:30", "22:20", "수영", "#06B6D4", ""),
        ("수", "22:30", "23:30", "EBS", "#EAB308", ""),

        # ── 목요일 (Thursday) ──
        ("목", "07:00", "08:00", "피아노", "#9333EA", ""),
        ("목", "13:00", "15:00", "피아노", "#9333EA", ""),
        ("목", "15:30", "17:00", "작곡 숙제", "#22C55E", ""),
        ("목", "17:30", "18:20", "수학", "#F97316", ""),
        ("목", "18:30", "20:30", "피아노 레슨 및 연습", "#7C3AED", ""),
        ("목", "20:30", "22:20", "수영", "#06B6D4", ""),
        ("목", "22:30", "23:30", "EBS", "#EAB308", ""),

        # ── 금요일 (Friday) ──
        ("금", "07:00", "08:00", "피아노", "#9333EA", ""),
        ("금", "15:30", "19:30", "작곡 레슨", "#4F46E5", ""),
        ("금", "22:30", "23:30", "EBS", "#EAB308", ""),

        # ── 토요일 (Saturday) ──
        ("토", "07:00", "08:00", "피아노", "#9333EA", ""),

        # ── 일요일 (Sunday) ──
        ("일", "05:00", "10:30", "예배 및 성가대", "#3B82F6", ""),
        ("일", "10:30", "12:00", "피아노", "#9333EA", ""),
        ("일", "12:00", "13:00", "낮잠 및 휴식", "#34D399", ""),
        ("일", "15:00", "19:00", "작곡 레슨", "#EC4899", ""),
    ]

    conn.executemany(
        "INSERT INTO schedule (day, start_time, end_time, subject, color, note) VALUES (?, ?, ?, ?, ?, ?)",
        initial_data
    )
    conn.commit()

# ──────────────────────────────────────────────
# FastAPI Application
# ──────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app):
    init_db()
    yield

app = FastAPI(title="주간 시간표 서비스", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── 프런트엔드 서빙 ──

@app.get("/", response_class=HTMLResponse)
def serve_frontend():
    frontend_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend", "index.html")
    if not os.path.exists(frontend_path):
        raise HTTPException(status_code=404, detail="프런트엔드 파일을 찾을 수 없습니다.")
    with open(frontend_path, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

# ── API Endpoints ──

@app.get("/get_schedule", response_model=ScheduleList)
def get_schedule():
    """전체 시간표 조회"""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT id, day, start_time, end_time, subject, color, note FROM schedule ORDER BY day, start_time"
        ).fetchall()
        schedule = [
            ScheduleBlock(
                id=row["id"],
                day=row["day"],
                start_time=row["start_time"],
                end_time=row["end_time"],
                subject=row["subject"],
                color=row["color"],
                note=row["note"] or ""
            )
            for row in rows
        ]
    return ScheduleList(schedule=schedule)

@app.post("/save_schedule", response_model=ScheduleList)
def save_schedule(data: ScheduleList):
    """전체 시간표 저장 (기존 데이터 교체)"""
    with get_db() as conn:
        conn.execute("DELETE FROM schedule")
        for block in data.schedule:
            conn.execute(
                "INSERT INTO schedule (day, start_time, end_time, subject, color, note) VALUES (?, ?, ?, ?, ?, ?)",
                (block.day, block.start_time, block.end_time, block.subject, block.color, block.note or "")
            )
        conn.commit()
    return get_schedule()

@app.post("/add_block", response_model=ScheduleBlock)
def add_block(block: ScheduleBlock):
    """개별 시간 블록 추가"""
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO schedule (day, start_time, end_time, subject, color, note) VALUES (?, ?, ?, ?, ?, ?)",
            (block.day, block.start_time, block.end_time, block.subject, block.color, block.note or "")
        )
        conn.commit()
        block.id = cursor.lastrowid
    return block

@app.put("/update_block/{block_id}", response_model=ScheduleBlock)
def update_block(block_id: int, block: ScheduleBlock):
    """개별 시간 블록 수정"""
    with get_db() as conn:
        result = conn.execute(
            "UPDATE schedule SET day=?, start_time=?, end_time=?, subject=?, color=?, note=? WHERE id=?",
            (block.day, block.start_time, block.end_time, block.subject, block.color, block.note or "", block_id)
        )
        conn.commit()
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="블록을 찾을 수 없습니다.")
    block.id = block_id
    return block

@app.delete("/delete_block/{block_id}")
def delete_block(block_id: int):
    """개별 시간 블록 삭제"""
    with get_db() as conn:
        result = conn.execute("DELETE FROM schedule WHERE id=?", (block_id,))
        conn.commit()
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="블록을 찾을 수 없습니다.")
    return {"message": "삭제 완료", "id": block_id}

@app.delete("/reset_schedule")
def reset_schedule():
    """시간표 초기화 (초기 데이터로 복원)"""
    with get_db() as conn:
        conn.execute("DELETE FROM schedule")
        conn.commit()
        insert_initial_data(conn)
    return {"message": "초기 데이터로 복원되었습니다."}


# ──────────────────────────────────────────────
# Run
# ──────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    print("=" * 50)
    print("  주간 시간표 서비스 시작")
    print("  http://localhost:8000 에서 접속하세요")
    print("=" * 50)
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)
