"""Audio converter API — FastAPI + ffmpeg.

POST /convert : upload an audio file, pick a target format, get the
                converted file back.
GET  /health  : liveness check.

Safety basics:
- target format comes from a fixed allowlist, never from raw input;
- upload size is capped while streaming, not after loading it all;
- ffmpeg runs with an argument list (no shell), so filenames and
  form values can never become commands;
- temporary files live in a per-request directory that is removed
  after the response is sent.
"""

import os
import shutil
import subprocess
import tempfile

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

app = FastAPI(title="Audio Converter API")

# format -> (ffmpeg codec args, media type)
FORMATS = {
    "wav": (["-codec:a", "pcm_s16le"], "audio/wav"),
    "mp3": (["-codec:a", "libmp3lame", "-q:a", "2"], "audio/mpeg"),
    "ogg": (["-codec:a", "libvorbis", "-q:a", "5"], "audio/ogg"),
}

MAX_UPLOAD_BYTES = 25 * 1024 * 1024  # 25 MB
CHUNK = 1024 * 1024


@app.get("/health")
def health():
    return {"status": "ok", "ffmpeg": shutil.which("ffmpeg") is not None}


@app.post("/convert")
async def convert(file: UploadFile = File(...), to: str = Form(...)):
    target = to.lower().strip()
    if target not in FORMATS:
        raise HTTPException(
            status_code=422,
            detail=f"format tujuan harus salah satu dari: {', '.join(sorted(FORMATS))}",
        )
    if shutil.which("ffmpeg") is None:
        raise HTTPException(status_code=503, detail="ffmpeg tidak ditemukan di server")

    workdir = tempfile.mkdtemp(prefix="audio-convert-")
    cleanup = BackgroundTask(shutil.rmtree, workdir, ignore_errors=True)
    try:
        # Keep the original extension only as a hint for ffmpeg probing;
        # the stored name itself is fixed, never user-controlled.
        _, ext = os.path.splitext(file.filename or "")
        ext = ext.lower() if ext and len(ext) <= 10 and ext[1:].isalnum() else ".bin"
        src = os.path.join(workdir, "input" + ext)
        dst = os.path.join(workdir, "output." + target)

        size = 0
        with open(src, "wb") as out:
            while True:
                chunk = await file.read(CHUNK)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail=f"file terlalu besar, maksimal {MAX_UPLOAD_BYTES // (1024 * 1024)} MB",
                    )
                out.write(chunk)
        if size == 0:
            raise HTTPException(status_code=422, detail="file kosong")

        codec_args, media_type = FORMATS[target]
        proc = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", src, "-vn", *codec_args, dst],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if proc.returncode != 0 or not os.path.exists(dst):
            raise HTTPException(
                status_code=422,
                detail="file tidak bisa dikonversi, pastikan itu file audio yang valid",
            )

        stem = os.path.splitext(os.path.basename(file.filename or "audio"))[0] or "audio"
        return FileResponse(
            dst,
            media_type=media_type,
            filename=f"{stem}.{target}",
            background=cleanup,
        )
    except HTTPException:
        shutil.rmtree(workdir, ignore_errors=True)
        raise
