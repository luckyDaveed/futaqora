# FUTAQORA

FUTAQORA is a Streamlit football data and AI-analysis application.

## Features
- Fixtures by date and live fixtures from API-Football.
- Match selection and provider prediction/comparison data where available.
- Gemini-generated match explanations grounded in the returned provider data.
- Player photo gallery using API-Football player records.
- Dark charcoal and neon-green sports-tech interface.

## Deploy on Streamlit Community Cloud
1. Push `app.py`, `requirements.txt`, `README.md`, and `.gitignore` to your GitHub repository.
2. In Streamlit Community Cloud, create an app from that repository.
3. Set the main file path to `app.py`.
4. Before running the app, open the app's **Settings → Secrets** and add:

```toml
API_FOOTBALL_KEY = "your_api_football_key"
GEMINI_API_KEY = "your_gemini_api_key"
GEMINI_MODEL = "gemini-3.8-flash"
```

5. Save and reboot the app.

If the selected Gemini model is unavailable on your API key's tier, change `GEMINI_MODEL` to a model shown as available in your Google AI Studio project. Free-tier model access and quotas vary by account, region and model.

## Security
- Never commit API keys to GitHub.
- Store keys only in Streamlit Secrets.
- If a key is accidentally published, revoke it at the provider and create a replacement.

## API limits and coverage
The app caches fixture responses for five minutes and player/prediction responses for one hour to reduce API calls. API-Football free plans have daily request limits and competition/season coverage restrictions. The app cannot guarantee every worldwide competition, uninterrupted live updates, or unlimited use.

## Notes
- Live fixture data is only as complete and current as the provider's coverage.
- Player photos are displayed only when the provider returns a photo.
- AI analysis must not be treated as a guaranteed prediction or betting advice.
