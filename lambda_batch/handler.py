"""
Batch Lambda: Cricket schedules, series aur players data fetch karke
S3 /bronze/batch/ mein save karta hai. EventBridge se daily/weekly trigger hota hai.
"""

import os
import json
import urllib.request
import urllib.error
from datetime import datetime, timezone

import boto3

S3_BUCKET = os.environ["S3_BUCKET"]
API_KEY = os.environ["CRICKET_API_KEY"]
BASE_URL = os.environ.get("CRICKET_API_BASE_URL", "https://api.cricketdata.org/v1")

s3_client = boto3.client("s3")

# Yeh endpoints batch mein fetch honge — dashboard pe apni API ki exact
# endpoint list confirm karke yahan update kar lena
BATCH_ENDPOINTS = {
    "matches": "/matches",
    "series": "/series",
    "players": "/players",
}


def fetch_endpoint(path: str) -> dict:
    """Ek endpoint ko call karke JSON response deta hai."""
    separator = "&" if "?" in path else "?"
    url = f"{BASE_URL}{path}{separator}apikey={API_KEY}"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"error": True, "status_code": e.code, "message": str(e)}
    except urllib.error.URLError as e:
        return {"error": True, "message": str(e)}


def save_to_s3(key: str, data: dict) -> None:
    s3_client.put_object(
        Bucket=S3_BUCKET,
        Key=key,
        Body=json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"),
        ContentType="application/json",
    )


def lambda_handler(event, context):
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%S")
    date_partition = datetime.now(timezone.utc).strftime("%Y/%m/%d")

    results_summary = {}

    for name, path in BATCH_ENDPOINTS.items():
        data = fetch_endpoint(path)
        s3_key = f"bronze/batch/{name}/{date_partition}/{name}_{timestamp}.json"

        if data.get("error"):
            results_summary[name] = {"status": "failed", "detail": data}
            # Error bhi S3 mein log karo taake baad mein debug ho sake
            save_to_s3(f"bronze/batch/_errors/{name}_{timestamp}.json", data)
            continue

        save_to_s3(s3_key, data)
        results_summary[name] = {"status": "success", "s3_key": s3_key}

    print(json.dumps(results_summary, indent=2))

    return {
        "statusCode": 200,
        "body": json.dumps(results_summary),
    }