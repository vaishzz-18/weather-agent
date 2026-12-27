# GitHub publication

Proposed repository name is `weather-agent`. Proposed visibility is public for recruiter access, subject to the owner's approval. The target account is not yet known. No remote is configured and GitHub CLI was not installed during the audit.

Install [GitHub CLI](https://cli.github.com/), then sign in locally:

```powershell
gh auth login
gh api user --jq .login
gh repo view YOUR-USERNAME/weather-agent
```

Replace YOUR-USERNAME with the displayed account. If the repository exists, inspect it before adding a remote. A not-found response can also indicate missing access.

Review the account, visibility, existing MIT license and files. After explicit approval to publish publicly, and only if the repository does not already exist, run:

```powershell
gh repo create weather-agent --public --source . --remote origin --push --description "CLI-first weather assistant with native Gemini function calling and an optional Streamlit interface"
gh repo view --web
gh repo view --json url,visibility
```

If the repository already exists, add its URL as a remote only after confirming the target and push normally. Never force-push. For a private submission, choose `--private` instead and arrange reviewer access.

Suggested topics are python, gemini, function-calling, tool-calling, open-meteo, weather-api, streamlit and pytest. Add the repository URL to the submission draft only after verifying it.
