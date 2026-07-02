import json
import boto3
import base64
import os
from openai import OpenAI

s3 = boto3.client("s3")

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

        # Download image from S3
        print(f"Downloading from S3: {bucket}/{file_key}")
        obj = s3.get_object(Bucket=bucket, Key=file_key)
        image_bytes = obj["Body"].read()
        b64_image = base64.b64encode(image_bytes).decode("utf-8")

        # Detect content type from key extension
        ext = file_key.split(".")[-1].lower()
        mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg",
                "png": "image/png", "webp": "image/webp"}.get(ext, "image/jpeg")

        # Call GPT-4o Vision
        client = OpenAI(api_key=OPENAI_API_KEY)
        result = client.chat.completions.create(
            model="gpt-4o",
            messages=[{
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime};base64,{b64_image}"
                        }
                    },
                    {
                        "type": "text",
                        "text": """You are an expert agricultural plant pathologist.
Analyze this crop photo and respond in this exact format:

DISEASE: [name or 'None detected']
SEVERITY: [Low / Medium / High / None]
SYMPTOMS: [what you see in the image]
TREATMENT: [specific steps to treat]
PREVENTION: [how to prevent in future]
URGENCY: [Act immediately / Monitor closely / Routine care]"""
                    }
                ]
            }],
            max_tokens=1024
        )

        analysis = result.choices[0].message.content
        print(f"Analysis done: {analysis[:100]}")

        return response(200, {"analysis": analysis, "fileKey": file_key})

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