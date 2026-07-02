# ── Base image — AWS Lambda Python 3.12 ──────────────────────────────────────
FROM public.ecr.aws/lambda/python:3.12

# ── Install dependencies ───────────────────────────────────────────────────────
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ── Copy Lambda function ───────────────────────────────────────────────────────
COPY former-weather-lambda.py ${LAMBDA_TASK_ROOT}/former-weather-lambda.py

# ── Handler ───────────────────────────────────────────────────────────────────
CMD ["former-weather-lambda.lambda_handler"]