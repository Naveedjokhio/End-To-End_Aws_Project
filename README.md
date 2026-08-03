# Cricket Data Pipeline (AWS)

Yeh project cricket ka batch + live (near-real-time) data pipeline hai, jo free
**CricketData.org** (formerly CricAPI) API se data leta hai aur AWS pe process karta hai.

## Architecture (is phase mein)

```
CricketData.org API
        |
        |-- Batch Lambda (schedules, series, players) --> S3 /raw/batch/
        |
        |-- Live Lambda (poll every 60s during match)   --> S3 /raw/streaming/
```

Aage k phases mein yeh add hoga: Kinesis/Kafka streaming, Glue ETL,
Athena, dbt modeling, Streamlit dashboard, Bruin data quality checks.

## Is Phase Mein Kya Hai

1. `lambda_batch/` — Schedules, series, players data fetch karke S3 mein save karta hai
2. `lambda_live/` — Live match score poll karke S3 mein save karta hai (60 sec interval)
3. `terraform/` — S3 bucket, Lambda functions, EventBridge schedules, IAM roles
4. `docs/` — API key setup instructions

## Setup Steps

### 1. CricketData.org API Key Lena
1. https://cricketdata.org par jao
2. Free account signup karo
3. Dashboard se API key copy karo
4. `docs/api_setup.md` dekho detailed steps k liye

### 2. Environment Variables
`terraform/terraform.tfvars.example` ko copy karke `terraform.tfvars` banao aur apni values daalo:
```
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
```

### 3. Lambda Dependencies Install (local testing k liye)
```bash
cd lambda_batch
pip install -r requirements.txt -t package/
cd ../lambda_live
pip install -r requirements.txt -t package/
```

### 4. Terraform Deploy
```bash
cd terraform
terraform init
terraform plan
terraform apply
```

Isse yeh resources ban jayenge:
- S3 bucket (raw data k liye, folders: /raw/batch/ aur /raw/streaming/)
- 2 Lambda functions (batch + live)
- EventBridge rules (batch = daily, live = every 1 min, dono disabled by default —
  live wala tumhe match k time manually enable karna hoga cost bachane k liye)
- IAM roles/policies

## Next Steps (aage k phases)
- [ ] Kinesis Data Streams add karna (agar true streaming chahiye)
- [ ] Glue Crawler + ETL jobs (raw -> processed -> curated)
- [ ] Athena tables
- [ ] dbt-athena models (cricket_raw -> cricket_staging -> cricket_mart)
- [ ] Streamlit dashboard
- [ ] Bruin data quality pipeline
- [ ] Docker + full orchestration (Kestra/Airflow)

## Free Tier Limits (CricketData.org)
- ~100 requests/day free tier (verify current limit on their dashboard, plans change)
- Is liye live polling sirf match hours mein enable karo, warna daily limit khatam ho jayega
