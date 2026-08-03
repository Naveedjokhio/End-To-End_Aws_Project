

import os
import json
import urllib.request
import urllib.error
from datetime import datetime, timezone

import boto3

S3_BUCKET = os.environ["S3_BUCKET"]
API_KEY = os.environ["CRICKET_API_KEY"]
BASE_URL = os.environ.get("CRICKET_API_BASE_URL", "https://api.cricapi.com/v1")

s3_client = boto3.client("s3")


def fetch_endpoint(path: str) -> dict:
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


def is_truly_live(match: dict) -> bool:
    """Sirf woh match jo shuru ho chuka hai aur khatam nahi hua."""
    return bool(match.get("matchStarted")) and not bool(match.get("matchEnded"))


def lambda_handler(event, context):
    now = datetime.now(timezone.utc)
    timestamp = now.strftime("%Y-%m-%dT%H-%M-%S")
    date_partition = now.strftime("%Y/%m/%d")

    current = fetch_endpoint("/currentMatches")

    if current.get("error"):
        save_to_s3(f"bronze/streaming/_errors/currentMatches_{timestamp}.json", current)
        return {"statusCode": 500, "body": json.dumps(current)}

    save_to_s3(
        f"bronze/streaming/current_matches/{date_partition}/current_{timestamp}.json",
        current,
    )

    matches = current.get("data", [])

    live_matches = [m for m in matches if is_truly_live(m)]

    if not live_matches:
        print(f"Koi truly live match nahi mila. Total matches in response: {len(matches)}")
        return {"statusCode": 200, "body": json.dumps({"live_matches_found": 0})}

    scorecard_results = []
    for match in live_matches:
        match_id = match.get("id") or match.get("matchId")
        if not match_id:
            continue

        
        scorecard = fetch_endpoint(f"/match_info?id={match_id}")
        s3_key = (
            f"bronze/streaming/scorecards/{date_partition}/"
            f"{match_id}_{timestamp}.json"
        )
        save_to_s3(s3_key, scorecard)

        
        full_scorecard = fetch_endpoint(f"/match_scorecard?id={match_id}")
        full_s3_key = (
            f"bronze/streaming/full_scorecard/{date_partition}/"
            f"{match_id}_{timestamp}.json"
        )
        save_to_s3(full_s3_key, full_scorecard)

        scorecard_results.append({
            "match_id": match_id,
            "s3_key": s3_key,
            "full_scorecard_s3_key": full_s3_key,
        })

    print(json.dumps(scorecard_results, indent=2))

    return {
        "statusCode": 200,
        "body": json.dumps({"matches_polled": len(scorecard_results)}),
    }