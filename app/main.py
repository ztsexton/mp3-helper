# app/main.py
import os
import tempfile
import shutil
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import yt_dlp

import firebase_admin
from firebase_admin import credentials, auth as fb_auth

BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = BASE_DIR / "app" / "templates"

# --- Firebase init ---
cred_file = os.getenv("FIREBASE_CREDENTIALS_FILE")
if not cred_file or not os.path.exists(cred_file):
    raise RuntimeError(
        "FIREBASE_CREDENTIALS_FILE env var must point to your Firebase service "
        "account JSON file (e.g. /secrets/firebase-service-account.json)."
    )

cred = credentials.Certificate(cred_file)
firebase_admin.initialize_app(cred)

app = FastAPI(title="YouTube to MP3 Downloader")

# If you ever serve the frontend from another origin, CORS will help.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten this in real deployments
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class DownloadRequest(BaseModel):
    url: str


@app.get("/", response_class=HTMLResponse)
async def index():
    index_file = TEMPLATES_DIR / "index.html"
    return index_file.read_text(encoding="utf-8")


def verify_firebase_token(authorization: Optional[str]) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")

    id_token = authorization.split(" ", 1)[1].strip()
    try:
        decoded = fb_auth.verify_id_token(id_token)
        return decoded  # contains uid, email, etc.
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired Firebase ID token")


@app.post("/api/download")
async def download_audio(
    body: DownloadRequest,
    authorization: Optional[str] = Header(None),
):
    # 1. Verify Firebase auth
    user_info = verify_firebase_token(authorization)
    # You could use user_info["uid"], user_info.get("email"), etc. for logging

    url = body.url.strip()
    if not url:
        raise HTTPException(status_code=400, detail="URL is required")

    # 2. Create a temp directory for this download
    tmpdir = tempfile.mkdtemp(prefix="yt_dlp_")

    try:
        # 3. Configure yt-dlp to grab bestaudio and convert to mp3
        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": os.path.join(tmpdir, "%(title)s.%(ext)s"),
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ],
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            output_path = ydl.prepare_filename(info)
            # prepare_filename returns the pre-postprocessed name,
            # but the extension is now mp3 after postprocessing
            base, _ = os.path.splitext(output_path)
            mp3_path = base + ".mp3"

        if not os.path.exists(mp3_path):
            raise HTTPException(status_code=500, detail="Failed to create MP3 file")

        filename = os.path.basename(mp3_path)

        # 4. Return MP3 as download
        # NOTE: we’re not deleting tmpdir here so the file exists while streaming.
        # In production, you’d run a cleanup job to remove old temp dirs.
        return FileResponse(
            path=mp3_path,
            media_type="audio/mpeg",
            filename=filename,
        )

    except yt_dlp.utils.DownloadError as e:
        raise HTTPException(status_code=400, detail=f"Download error: {e}") from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}") from e
    # (Optional) finally: clean up temp dir after streaming using a background task
