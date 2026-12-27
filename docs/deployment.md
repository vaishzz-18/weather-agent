# Optional Streamlit Community Cloud deployment

The CLI runs independently. For an optional hosted demonstration, use the existing `app.py` entry point.

1. Publish the repository to GitHub after reviewing its visibility and license.
2. Sign in at [Streamlit Community Cloud](https://share.streamlit.io/), create an app and select the repository, branch `main` and file `app.py`.
3. In Advanced settings, select Python 3.13 and enter the following in Secrets with your own values.

   ```toml
   GEMINI_API_KEY = "your-key-here"
   GEMINI_MODEL = "your-available-function-calling-model"
   ```

4. Deploy and ask a current-weather question followed by a forecast question. Check the weather cards and expand Tool activity. Record the actual URL only after this succeeds.

The root `requirements.txt` includes Streamlit and references the core dependencies. The app reads top-level Streamlit secrets and also supports local environment variables and `.env`. Environment variables take precedence. Never commit `.streamlit/secrets.toml` or `.env`.

## Public access and quota

The dashboard limits questions to 1,000 characters, 20 requests per session and a two-second minimum interval. The agent also bounds tool calls per question. These limits do not prevent new sessions or determined abuse. A public app using a personal key can consume your quota. Prefer a private demo or local CLI, or use a separately restricted project key with appropriate provider-side quotas. Review usage and access settings before making an app public. No paid infrastructure or billing is required by these instructions.

Cloud deployment has not been performed or verified.
