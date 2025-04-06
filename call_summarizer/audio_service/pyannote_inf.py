import os
import datetime
import torch
import json
from pyannote.audio import Pipeline
from model_backuper import get_pyannote_pipe_from_s3
from dotenv import load_dotenv, find_dotenv
from pydub import AudioSegment
from audio_service.whisper_inf import get_whisper_pipe, get_whisper_pipe_s3
import pandas as pd
import boto3
from botocore.client import Config
def get_s3_client():
    endpoint_url = 'https://storage.yandexcloud.net'
    access_key = os.environ.get("YANDEX_KEY_ID")
    secret_key = os.environ.get("YANDEX_KEY")

    session = boto3.session.Session()
    return session.client(
        service_name='s3',
        endpoint_url=endpoint_url,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        config=Config(signature_version='s3v4')
    )

def convert_to_mp3(audio_file):
    """
    Convert .m4a to .mp3 if needed.
    """
    if audio_file.endswith('.m4a'):
        base_name = os.path.splitext(audio_file)[0]
        wav_file = f"{base_name}.wav"
        audio = AudioSegment.from_file(audio_file, format="m4a")
        audio.export(wav_file, format='wav')
        # audio.export(mp3_file, format="mp3")
        print(f"Converted {audio_file} to {wav_file}")
        return wav_file
    return audio_file
def upload_file_to_s3(local_file_path, bucket_name, s3_path):
    """
    Загрузка текстового файла в Яндекс Облако.

    :param local_file_path: Путь к локальному файлу.
    :param bucket_name: Название S3-бакета.
    :param s3_path: Путь внутри S3, куда загрузить файл.
    """
    try:
        s3_client=get_s3_client()
        s3_client.upload_file(local_file_path, bucket_name, f"{s3_path}/{local_file_path}")
        print(f"Файл {local_file_path} успешно загружен в s3://{bucket_name}/{s3_path}")
    except Exception as e:
        print(f"Ошибка загрузки файла {local_file_path}: {e}")

def get_json(metadata_text,base_name):
    json_file = f"{base_name}_ner.json"
    ner_format = [{"data" : {"text" : meta["text"]}} for meta in metadata_text]
    with open(json_file, "w", encoding="utf-8") as f :
        json.dump(ner_format, f, indent=4, ensure_ascii=False)
    return json_file


def get_csv(transcriptions,metadata,base_name) :
    for i, transcription in enumerate(transcriptions) :
        metadata[i]["text"] = transcription["text"]
    csv_file = f"{base_name}_transcriptions.csv"
    csv_data = pd.DataFrame(metadata)
    csv_data.to_csv(csv_file, index=False, encoding="utf-8")
    return metadata , csv_file
def make_segments(audio,annotation):
    segments = []
    metadata = []
    for segment, track, label in annotation.itertracks(yield_label=True) :
        start_ms = int(segment.start * 1000)  # Convert seconds to milliseconds
        end_ms = int(segment.end * 1000)
        segments.append(audio[start_ms :end_ms])
        metadata.append({"speaker" : label, "start" : segment.start, "end" : segment.end})
    return segments,metadata
def delete_temp_path(segment_paths):
    # Delete temp files
    for path in segment_paths :
        os.remove(path)
    os.rmdir("temp_segments")
def prepare_temp_path(segments):
    segment_paths = []
    for i, segment in enumerate(segments) :
        segment_path = f"temp_segments/segment_{i}.wav"
        segment.export(segment_path, format="wav")
        segment_paths.append(segment_path)
    return segment_paths
def get_transcription(audio_file):
    # Convert to .mp3 if necessary
    audio_file = convert_to_mp3(audio_file)

    base_name = os.path.splitext(os.path.basename(audio_file))[0]
    # hf_token = os.getenv("HF_TOKEN")
    audio = AudioSegment.from_file(audio_file)
    print(f"\n\nLoad start {datetime.datetime.now()}")
    # Check device
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    load_dotenv(find_dotenv())
    S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME")
    # Load the pipeline
    pipeline =get_pyannote_pipe_from_s3(s3_bucket_name=S3_BUCKET_NAME, s3_path="pyannote/models", local_model_dir="pyannote_model")
    pipeline.to(device)
    annotation = pipeline(audio_file)
    
    # Extract segments based on annotations

    segments , metadata=make_segments(audio, annotation)
    
    os.makedirs("temp_segments", exist_ok=True)
    segment_paths=prepare_temp_path( segments)
    load_dotenv(find_dotenv())

    # pipe =get_whisper_pipe()
    wpipe = get_whisper_pipe_s3(s3_bucket_name=os.getenv("S3_BUCKET_NAME"), s3_path="whisper/models/zeroshot")

    
    transcriptions = wpipe(segment_paths, batch_size=4 , generate_kwargs={"language": "Russian"})
    print(f"\n\nFinish result {datetime.datetime.now()}\n\n")
    delete_temp_path(segment_paths)
    metadata_text ,csv_file_name=get_csv(transcriptions, metadata, base_name)
    json_file_name= get_json(metadata_text, base_name)
    s3_bucket_name = os.environ.get("S3_BUCKET_NAME")
    upload_file_to_s3(csv_file_name, bucket_name=s3_bucket_name, s3_path='csv')
    upload_file_to_s3(json_file_name, bucket_name=s3_bucket_name, s3_path='json_for_labeling')

    return transcriptions
if __name__ == '__main__':
    load_dotenv(find_dotenv())
    audio_files_list=['+78464821609--_20241022100912.m4a',
     '89120121141--_20241023144238.m4a',
     '89251730545--_20241022102624.m4a',
     'AUD-20240531-WA0008.m4a',
     'AUD-20241022-WA0010.m4a',
     'AUD-20241023-WA0005.mp3',
     'AUD-20241023-WA0006.mp3',
     'AUD-20241023-WA0007.mp3',
     'call_record_0.mp3',
     'call_record_1.mp3',
     'call_record_2.mp3',
     'call_record_3.mp3' ]
    for audio_file in audio_files_list:
        result =get_transcription(audio_file)
        print(result)

