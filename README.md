# FUTAQORA — Football Intelligence

Premium, mobile-friendly Streamlit application for football fixtures, live scores, provider predictions and AI-assisted match explanations.

## Files
- `app.py` — application
- `requirements.txt` — Python dependencies
- `.gitignore` — excludes local secrets and temporary files

## Deploy on Streamlit Community Cloud
1. Push these files to the existing `futaqora` GitHub repository.
2. In Streamlit Community Cloud, select the existing app connected to `luckyDaveed/futaqora`.
3. Set the main file path to `app.py` if asked.
4. Streamlit normally detects GitHub commits and rebuilds the app automatically.

## Add secrets safely
In the Streamlit app dashboard, open **App settings → Secrets** and add:

```toml
API_FOOTBALL_KEY = "paste_your_api_football_key_here"
GEMINI_API_KEY = "paste_your_gemini_api_key_here"
GEMINI_MODEL = "gemini-2.5-flash"
```

Save the secrets and reboot the app if Streamlit does not restart it automatically.

**Never commit API keys to GitHub.** This repository is public. Keep keys only in Streamlit Secrets.

## Data coverage and limits
- API-Football supplies fixtures, live fixtures, team/player data and its prediction endpoint where available.
- Free plans have request limits and may have restricted competition/season coverage. This application cannot guarantee every worldwide league or continuous real-time updates on a free plan.
- Fixtures are cached for 5 minutes; provider predictions and player profiles are cached for 1 hour to reduce API calls.
- Use refresh buttons to clear the relevant fixture cache.

## AI analysis
Gemini explains the provider prediction payload. It is not a proprietary trained prediction model and does not guarantee outcomes. AI output is constrained to the data returned by the provider; missing information should be called out rather than invented.

## Troubleshooting
- If the app says the API key is missing, add `API_FOOTBALL_KEY` to Streamlit Secrets.
- If AI analysis is unavailable, add `GEMINI_API_KEY` and confirm `GEMINI_MODEL` is available to your Google AI Studio project.
- If there are no fixtures, try another date or check provider coverage and plan limits.
