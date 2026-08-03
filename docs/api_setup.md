# CricketData.org API Setup

## Step 1: Account Banao
1. Browser mein https://cricketdata.org kholo
2. "Sign Up" / "Register" par click karo
3. Email verify karo

## Step 2: API Key Lo
1. Login karne k baad Dashboard pe jao
2. "My Account" ya "API Keys" section mein apni key milegi
3. Yeh key copy kar lo — isko kabhi bhi GitHub ya kahin public mat karna

## Step 3: Available Endpoints (commonly free tier mein)
- `/currentMatches` — abhi chal rahe matches ki list
- `/matches` — sab upcoming/recent matches
- `/match_scorecard` — kisi specific match ka pura scorecard
- `/series` — series/tournament list
- `/players` — player info/stats

(Exact endpoint names API version k hisab se thodi different ho sakti hain —
signup k baad dashboard pe unki latest docs/playground check kar lena.)

## Step 4: Test Karo (curl se)
```bash
curl "https://api.cricketdata.org/v1/currentMatches?apikey=YOUR_API_KEY"
```

Agar JSON response mile with match data, to setup sahi hai.

## Rate Limits Yaad Rakho
- Free tier: roughly 100 requests/day (dashboard pe exact number confirm karo)
- Har live poll ek request count hoti hai — is liye 60 sec interval
  matlab 1 hour match = ~60 requests. Poore din k liye budget plan karo.

## API Key Kahan Store Karni Hai
- Local testing: `.env` file mein (never commit to git)
- AWS mein: AWS Secrets Manager ya Lambda environment variable (encrypted)
  Terraform config isi tarah se set hai (`terraform.tfvars` mein daalo)
