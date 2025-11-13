import os
from pathlib import Path
from typing import List

from fastapi import FastAPI, Request, UploadFile, Form, File, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from sqlmodel import SQLModel, Session, create_engine, select
from models import Photo

# --- 基础配置 ---
BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = BASE_DIR / "photos.db"
engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})

app = FastAPI(title="Photo Notes")

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# 初始化数据库
def init_db():
    SQLModel.metadata.create_all(engine)

@app.on_event("startup")
def on_startup():
    init_db()

# --- 页面路由 ---
@app.get("/")
def index(request: Request):
    with Session(engine) as session:
        photos = session.exec(select(Photo).order_by(Photo.created_at.desc())).all()
    return templates.TemplateResponse("index.html", {"request": request, "photos": photos})

@app.get("/upload")
def upload_page(request: Request):
    return templates.TemplateResponse("upload.html", {"request": request})

# --- 上传接口 ---
@app.post("/upload")
async def upload_photo(
    caption: str = Form(...),
    file: UploadFile = File(...)
):
    # 简单校验
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="请上传图片文件")

    # 生成不重复文件名
    suffix = Path(file.filename).suffix.lower()
    safe_suffix = suffix if suffix in {".jpg", ".jpeg", ".png", ".gif", ".webp"} else ".jpg"
    from uuid import uuid4
    filename = f"{uuid4().hex}{safe_suffix}"
    dest_path = UPLOAD_DIR / filename

    # 保存文件
    content = await file.read()
    with open(dest_path, "wb") as f:
        f.write(content)

    # 记录数据库
    with Session(engine) as session:
        photo = Photo(filename=filename, caption=caption)
        session.add(photo)
        session.commit()

    return RedirectResponse(url="/", status_code=303)

# --- API：获取照片列表（如果你未来要做前后端分离/无限滚动可用）---
@app.get("/api/photos")
def api_photos():
    with Session(engine) as session:
        photos = session.exec(select(Photo).order_by(Photo.created_at.desc())).all()
    return JSONResponse([{
        "id": p.id,
        "url": f"/static/uploads/{p.filename}",
        "caption": p.caption,
        "created_at": p.created_at.isoformat()
    } for p in photos])
