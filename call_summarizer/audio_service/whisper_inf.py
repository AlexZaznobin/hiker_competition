import torch
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor, pipeline
from pydub import AudioSegment
import pandas as pd
import os
import sys
sys.path.append('/home/ubuntu/call_summarizer')
from utils import s3_connector
from dotenv import load_dotenv, find_dotenv

def get_whisper_pipe():
    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    torch_dtype = torch.float16 if torch.cuda.is_available() else torch.float32

    model_id = "openai/whisper-large-v3-turbo"

    model = AutoModelForSpeechSeq2Seq.from_pretrained(
        model_id, torch_dtype=torch_dtype, low_cpu_mem_usage=True
    )
    model.to(device)

    processor = AutoProcessor.from_pretrained(model_id)

    pipe = pipeline(
        "automatic-speech-recognition",
        model=model,
        tokenizer=processor.tokenizer,
        feature_extractor=processor.feature_extractor,
        chunk_length_s=30,
        batch_size=16,  # batch size for inference - set based on your device
        torch_dtype=torch_dtype,
        device=device,
    )
    return pipe


def get_whisper_pipe_s3 (s3_bucket_name=None,
                         s3_path="whisper/models/zeroshot") :
    # Define the local model directory
    local_model_dir = "whisper_model"

    # If model is not downloaded locally, fetch from S3
    if not os.path.exists(local_model_dir) :
        print(f"Model not found locally. Downloading from S3...")
        # Download the model from S3 using the available function
        s3_connector.download_folder_from_s3(bucket_name=s3_bucket_name, s3_folder_path=s3_path,
                                             local_folder_path=local_model_dir)

    # Set device and dtype for Whisper model
    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    torch_dtype = torch.float16 if torch.cuda.is_available() else torch.float32

    # Load Whisper model and processor from the local directory
    model = AutoModelForSpeechSeq2Seq.from_pretrained(local_model_dir, torch_dtype=torch_dtype, low_cpu_mem_usage=True)
    model.to(device)

    processor = AutoProcessor.from_pretrained(local_model_dir)

    # Create and return the inference pipeline
    pipe = pipeline(
        "automatic-speech-recognition",
        model=model,
        tokenizer=processor.tokenizer,
        feature_extractor=processor.feature_extractor,
        chunk_length_s=30,
        batch_size=16,  # Adjust batch size as needed
        torch_dtype=torch_dtype,
        device=device,
    )

    return pipe


if __name__ == '__main__':

    load_dotenv(find_dotenv())

    # pipe =get_whisper_pipe()
    pipe = get_whisper_pipe_s3(s3_bucket_name=os.getenv("S3_BUCKET_NAME"), s3_path="whisper/models/zeroshot")

    file_name='AUD-20240531-WA0008.m4a'

    relative_audio_path = f'{file_name}'
    sound = AudioSegment.from_file(relative_audio_path, format='m4a')
    result_df = pd.DataFrame(columns=['transcript', 'confidence', 'seconds'])
    for index, audio_segment in enumerate(sound.split_to_mono()) :
        wav_filename = f'{file_name[:-4]}_{index}.wav'
        wav_relative_audio_path = f'{wav_filename}'
        audio_segment.export(wav_relative_audio_path, format='wav')
        current_directory = os.getcwd()
        audio_path = os.path.join(current_directory, wav_relative_audio_path.lstrip('/'))
        result=pipe(audio_path)
        print(result["text"])