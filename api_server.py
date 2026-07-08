import shutil
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from seedance_i2v import OUTPUT_DIR, generate_videos

APP_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = APP_DIR / "frontend"
UPLOAD_DIR = APP_DIR / "storage" / "uploads"
VIDEO_DIR = APP_DIR / OUTPUT_DIR

app = FastAPI(title="Seedance Image To Video API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

VIDEO_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/videos", StaticFiles(directory=str(VIDEO_DIR)), name="videos")
app.mount("/frontend", StaticFiles(directory=str(FRONTEND_DIR)), name="frontend")


@app.get("/")
def index():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/generate-video")
def generate_video(
    text: str = Form(...),
    images: list[UploadFile] = File(...),
    api_key: str = Form(""),
):
    if not text.strip():
        raise HTTPException(status_code=400, detail="Text is required.")
    if not images:
        raise HTTPException(status_code=400, detail="At least one image is required.")

    request_dir = UPLOAD_DIR / uuid.uuid4().hex
    request_dir.mkdir(parents=True, exist_ok=True)
    image_paths = []

    try:
        for index, image in enumerate(images, start=1):
            suffix = Path(image.filename or "").suffix or ".jpg"
            image_path = request_dir / f"image-{index}{suffix}"
            with image_path.open("wb") as file:
                shutil.copyfileobj(image.file, file)
            image_paths.append(image_path)

        result = generate_videos(
            text=text,
            image_paths=image_paths,
            api_key=api_key.strip() or None,
            output_dir=VIDEO_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return {
        "latest": result["latest"],
        "latest_url": "/videos/final.mp4",
        "videos": result["videos"],
        "video_urls": [f"/videos/{Path(path).name}" for path in result["videos"]],
        "resolution": result["resolution"],
        "duration": result["duration"],
        "image_count": result["image_count"],
        "used_image_count": result["used_image_count"],
    }
