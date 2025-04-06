from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
import torch
from pyannote.audio import Pipeline
from whisper_inf import get_whisper_pipe
from pydub import AudioSegment
import pandas as pd
import json
import tempfile
import uvicorn
import uuid

# Load environment variables
from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())

app = FastAPI()

wpipe = None
pipeline = None

class AudioRequest(BaseModel):
    video_path: str

@app.on_event("startup")
async def load_models():
    global wpipe, pipeline

    # Load Whisper locally (no S3)
    wpipe = get_whisper_pipe()

    # Load PyAnnote diarization pipeline with HuggingFace token
    hf_token = os.getenv("HF_TOKEN")
    pipeline = Pipeline.from_pretrained("pyannote/speaker-diarization", use_auth_token=hf_token)
    pipeline.to(torch.device("cuda"))

    print("Pipelines loaded successfully.")

@app.post("/transcribe/")
async def transcribe_audio(request: AudioRequest):
    global wpipe, pipeline

    if wpipe is None or pipeline is None:
        raise HTTPException(status_code=500, detail="Models not initialized.")

    video_path = request.video_path

    if not os.path.exists(video_path):
        raise HTTPException(status_code=404, detail="Video file not found.")

    try:
        # Convert webm to wav
        audio = AudioSegment.from_file(video_path, format="webm")
        wav_path = os.path.splitext(video_path)[0] + ".wav"
        audio.export(wav_path, format="wav")

        # Diarization
        annotation = pipeline(wav_path)
        audio = AudioSegment.from_file(wav_path)
        segments, metadata = make_segments(audio, annotation)

        # Transcription
        segment_paths = prepare_temp_path(segments)
        transcriptions = wpipe(segment_paths, batch_size=4, generate_kwargs={"language": "Russian"})
        delete_temp_path(segment_paths)

        # Create CSV result
        base_name = os.path.splitext(os.path.basename(video_path))[0] + f"_{uuid.uuid4().hex}"
        metadata_text, csv_file = get_csv(transcriptions, metadata, base_name)

        return {
            "message": "Transcription successful",
            "transcription": "\n".join([entry["text"] for entry in metadata_text if "text" in entry]),
            "csv_file": csv_file
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def make_segments(audio, annotation):
    segments = []
    metadata = []
    for segment, _, label in annotation.itertracks(yield_label=True):
        start_ms = int(segment.start * 1000)
        end_ms = int(segment.end * 1000)
        segments.append(audio[start_ms:end_ms])
        metadata.append({"speaker": label, "start": segment.start, "end": segment.end})
    return segments, metadata

def prepare_temp_path(segments):
    os.makedirs("temp_segments", exist_ok=True)
    segment_paths = []
    for i, segment in enumerate(segments):
        path = f"temp_segments/segment_{i}.wav"
        segment.export(path, format="wav")
        segment_paths.append(path)
    return segment_paths

def delete_temp_path(paths):
    for path in paths:
        os.remove(path)
    os.rmdir("temp_segments")

def get_csv(transcriptions, metadata, base_name):
    for i, transcription in enumerate(transcriptions):
        text = transcription.get("text", "").replace("Субтитры создавал DimaTorzok", "")
        metadata[i]["text"] = text
    csv_file = f"{base_name}_transcriptions.csv"
    pd.DataFrame(metadata).to_csv(csv_file, index=False, encoding="utf-8")
    return metadata, csv_file

if __name__ == "__main__":
    uvicorn.run("text_extractor:app", host="0.0.0.0", port=8000, reload=False)
