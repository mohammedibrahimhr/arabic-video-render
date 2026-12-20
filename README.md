# Arabic video render repo

Triggered by the n8n workflow "Arabic Content Engine - V2". Do not run by hand except to test.

## Setup
1. Make this repo **public** (free Actions minutes + public release URL the n8n workflow downloads).
2. Settings > Secrets and variables > Actions, add:
   - AZURE_SPEECH_KEY, AZURE_SPEECH_REGION (S0 resource, e.g. uaenorth, for monetised content)
   - CLOUDFLARE_ACCOUNT_ID, CLOUDFLARE_API_TOKEN (Workers AI) - optional; without them ai_image scenes fall back to motion graphics
3. Create a fine-grained token for this repo (Actions: read and write) and put it in the n8n credential "GitHub Actions Token".

## Local test
    pip install -r requirements.txt && npm install
    export AZURE_SPEECH_KEY=... AZURE_SPEECH_REGION=uaenorth
    python render.py payload.json     # see payload.example.json
