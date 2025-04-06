from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
import requests
import os
import tempfile
import json

app = FastAPI()

TRANSCRIBER_URL = "http://transcription_service:8000/transcribe/"
GEMINI_URL = "http://transcription_service:8000/summarize/"  # or gemini_service if separate

@app.post("/analyze_video/")
async def analyze_video(file: UploadFile = File(...)):
    try:
        # ✅ Save .webm file to /tmp
        suffix = os.path.splitext(file.filename)[1] or ".webm"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp_file:
            file_path = tmp_file.name
            tmp_file.write(await file.read())

        # ✅ Send video path to transcriber
        transcribe_payload = {"video_path": file_path}
        transcribe_resp = requests.post(TRANSCRIBER_URL, json=transcribe_payload)

        if transcribe_resp.status_code != 200:
            raise HTTPException(status_code=500, detail=f"Transcriber error: {transcribe_resp.text}")

        transcription = transcribe_resp.json().get("transcription", "")
        if not transcription:
            raise HTTPException(status_code=500, detail="Empty transcription")

        # ✅ Summarize via Gemini
        gemini_payload = {"text": transcription}
        gemini_resp = requests.post(GEMINI_URL, json=gemini_payload)

        if gemini_resp.status_code != 200:
            raise HTTPException(status_code=500, detail=f"Gemini error: {gemini_resp.text}")

        summary = gemini_resp.json()
        return JSONResponse(content={"summary": summary})

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)

@app.get("/")
def health_check():
    return {"message": "Video analysis service is ready"}



if __name__ == "__main__" :
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
