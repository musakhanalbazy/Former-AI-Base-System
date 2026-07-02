import json
import boto3
import urllib.request
from openai import OpenAI
import os

BUCKET         = os.environ["S3_BUCKET_NAME"]
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
WEATHER_API_KEY = os.environ["WEATHER_API_KEY"]
def get_secret(name):
    client = boto3.client("secretsmanager", region_name="eu-north-1")
    return client.get_secret_value(SecretId=name)["SecretString"]

def lambda_handler(event, context):
    try:
        params = event.get("queryStringParameters") or {}
        lat  = params.get("lat", "33.6")
        lon  = params.get("lon", "71.5")
        crop = params.get("crop", "general crops")

        print(f"Weather request: lat={lat} lon={lon} crop={crop}")

        # Fetch live weather from OpenWeatherMap
        
        url = (f"https://api.openweathermap.org/data/2.5/weather"
               f"?lat={lat}&lon={lon}&appid={WEATHER_API_KEY}&units=metric")

        with urllib.request.urlopen(url) as res:
            weather = json.loads(res.read())

        summary = f"""Location: {weather.get('name', 'Your area')}
Temperature: {weather['main']['temp']}°C (feels like {weather['main']['feels_like']}°C)
Humidity: {weather['main']['humidity']}%
Condition: {weather['weather'][0]['description'].title()}
Wind: {weather['wind']['speed']} m/s
Pressure: {weather['main']['pressure']} hPa"""

        print(f"Weather: {summary}")

        # Get farming advice from GPT-4o
        client = OpenAI(api_key=OPENAI_API_KEY)
        result = client.chat.completions.create(
            model="gpt-4o",
            messages=[{
                "role": "user",
                "content": f"""Current weather conditions:
{summary}

Crop being grown: {crop}

Give exactly 3 specific farming tips for today based on this weather.
Format each tip on a new line starting with a number.
Be practical and specific to the weather and crop."""
            }],
            max_tokens=512
        )
        advice = result.choices[0].message.content

        return response(200, {
            "weather": summary,
            "advice": advice,
            "location": weather.get("name", "")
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
            "Access-Control-Allow-Methods": "GET,OPTIONS"
        },
        "body": json.dumps(body)
    }