import json
import boto3
import tempfile
import os
from openai import OpenAI

s3 = boto3.client("s3")

# ── Config ─────────────────────────────────────────────────────────────────────
BUCKET         = os.environ["S3_BUCKET_NAME"]
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]


def get_secret(name):
    client = boto3.client("secretsmanager", region_name="eu-north-1")
    return client.get_secret_value(SecretId=name)["SecretString"]

def lambda_handler(event, context):
    try:
        body = json.loads(event.get("body", "{}"))
        file_key = body.get("fileKey")
        bucket   = body.get("bucket", BUCKET)

        if not file_key:
            return response(400, {"error": "fileKey is required"})

        # Download audio from S3
        print(f"Downloading audio: {bucket}/{file_key}")
        obj = s3.get_object(Bucket=bucket, Key=file_key)
        audio_bytes = obj["Body"].read()
        print(f"Audio size: {len(audio_bytes)} bytes")

        if len(audio_bytes) < 500:
            return response(400, {"error": "Audio too short, please record again"})

        # Save to Lambda /tmp storage
        tmp_path = "/tmp/audio.webm"
        with open(tmp_path, "wb") as f:
            f.write(audio_bytes)

        client = OpenAI(api_key=OPENAI_API_KEY)

        # Step 1 — Transcribe with Whisper
        print("Sending to Whisper...")
        with open(tmp_path, "rb") as audio_file:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                language="en"
            )
        question = transcript.text
        print(f"Transcribed: {question}")

        if not question.strip():
            return response(400, {"error": "Could not hear audio clearly, please try again"})

        # Step 2 — Answer with GPT-4o
        print("Sending to GPT-4o...")
        result = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system",
                    "content": """You are a knowledgeable agricultural advisor helping local farmers.
Give practical, actionable advice in simple language.
Keep answers concise — 3 to 5 sentences maximum.
If the question is not about farming, politely redirect to farming topics."""
                },
                {
                    "role": "user",
                    "content": question
                }
            ],
            max_tokens=512
        )
        answer = result.choices[0].message.content
        print(f"Answer: {answer[:100]}")

        return response(200, {
            "question": question,
            "answer": answer,
            "fileKey": file_key
        })

    except Exception as e:
        print(f"ERROR: {e}")
        return response(500, {"error": str(e)})


def response(status, body):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Allow-Methods": "POST,OPTIONS"
        },
        "body": json.dumps(body)
    }