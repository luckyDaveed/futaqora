# FUTAQORA

**Premium football intelligence platform**

FUTAQORA brings football fixtures, live match information, player profiles, statistical match markets and AI-assisted explanations into one Streamlit application.

## Features

- Fixtures by date and live match centre, using API-Football.
- Automatic Player Spotlight on the Overview page. It fetches real player profile photographs from API-Football and rotates the featured player every 12 seconds while the page remains open.
- Player Gallery with competition and season selection.
- Match Intelligence with the provider's 1X2 (home/draw/away) percentages, under/over goals forecast, team goal estimates and Double Chance derived from the provider's 1X2 data when available.
- Gemini-generated explanations of the underlying provider data.
- Dark charcoal and neon-green responsive interface.

## Streamlit Secrets

Add these keys in the Streamlit app's **Settings → Secrets** page. Keep the values private and never put them in GitHub.

```toml
API_FOOTBALL_KEY = "your_api_football_key"
GEMINI_API_KEY = "your_gemini_api_key"
GEMINI_MODEL = "gemini-3.5-flash-lite"
```

The app also defaults to `gemini-3.5-flash-lite` when `GEMINI_MODEL` is not set.

## Deployment

This repository is configured for Streamlit Community Cloud. Replace the existing `app.py`, `requirements.txt` and `README.md` files in the same FUTAQORA repository. Streamlit Community Cloud normally rebuilds after the GitHub commit is pushed.

## Important data limitations

- API-Football coverage, request quotas, player image availability and predictions depend on the subscription plan and the returned response.
- The Player Spotlight uses real API-Football player photos. If the provider does not return player profiles or photos for the selected competition/season, the app explains that no carousel images are available rather than displaying fabricated player images.
- The provider's prediction response includes 1X2 percentages and under/over data when available. Double Chance is calculated from the provider percentages when possible.
- The API-Football predictions endpoint does not consistently supply a direct Both Teams To Score (BTTS) selection. FUTAQORA shows BTTS only if a direct field is returned; it does not invent a pick or probability.
- These statistical forecasts are not bookmaker odds and cannot guarantee match outcomes.
- Gemini explains the data returned by API-Football. It is not a separate proprietary model trained by FUTAQORA.

## Dependencies

See `requirements.txt`.
