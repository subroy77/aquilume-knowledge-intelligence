# AQUILUME Deployment Guide

## Target deployment

- GitHub repository: `subroy77/aquilume`
- GitHub visibility: **Private** (keep it private)
- Streamlit Community Cloud app visibility: **Public** after deployment
- Entrypoint: `app.py`
- Branch: `main`
- Recommended Python: `3.12`
- Suggested Streamlit subdomain: `aquilume-knowledge-demo` (subject to availability)

A private GitHub repository and a public Streamlit app are separate visibility settings. Community Cloud supports deploying from a private repository; after deployment, change the app's Sharing setting to public. Do not change the GitHub repository to public.

## A. Connect Streamlit Community Cloud to GitHub

1. Open https://share.streamlit.io/ and sign in with the GitHub account `subroy77`.
2. Connect/authorize your GitHub account.
3. Because AQUILUME is in a private repository, open your Streamlit workspace settings and find **Linked accounts → Source control**. Use **Connect here / Authorize Streamlit** to grant private-repository access.
4. Approve the requested GitHub permissions. Community Cloud requires repository admin permission to deploy; the connected account has admin permission on `subroy77/aquilume`.
5. Keep the repository itself private.

Official guidance:
- https://docs.streamlit.io/deploy/streamlit-community-cloud/get-started/connect-your-github-account
- https://docs.streamlit.io/deploy/streamlit-community-cloud/status

## B. Create the application

1. In the Streamlit workspace, click **Create app**.
2. Select **Yup, I have an app**.
3. Choose:
   - Repository: `subroy77/aquilume`
   - Branch: `main`
   - Main file path: `app.py`
   - Custom subdomain: try `aquilume-knowledge-demo` (must be available).
4. Open **Advanced settings**:
   - Python version: `3.12`
   - Secrets: paste the TOML settings described below.
5. Click **Deploy** and wait for the application to finish building.

## C. Configure secrets safely

Never commit API keys or a real `.streamlit/secrets.toml` file to GitHub. Add secrets only in the Streamlit deployment UI under **Advanced settings → Secrets** (or later in the app's settings).

For a customer demo that uses a shared Gemini API key and a simple access code:

```toml
APP_ACCESS_CODE = "REPLACE_WITH_A_LONG_RANDOM_DEMO_CODE"
GEMINI_API_KEY = "REPLACE_WITH_YOUR_GEMINI_API_KEY"
```

Alternatively, use OpenAI:

```toml
APP_ACCESS_CODE = "REPLACE_WITH_A_LONG_RANDOM_DEMO_CODE"
OPENAI_API_KEY = "REPLACE_WITH_YOUR_OPENAI_API_KEY"
```

You may configure both provider keys. Do not put real values in GitHub, chat messages, screenshots or customer documents. Generate a unique access code and share it with intended demo attendees through a separate channel.

With `APP_ACCESS_CODE` configured, visitors must enter the shared code before using the public URL. This is a basic demo gate, not enterprise authentication or per-customer identity management. If no access code is configured, the public app is open to anyone who can reach the URL.

A shared server-side model API key can incur charges. Monitor provider usage, rotate the key when needed, and disable/remove it after a public demo if no longer required. Voice questions send the recorded WAV to Gemini for transcription; spoken-answer playback uses browser-native speech synthesis. The app does not currently enforce per-user token budgets or robust rate limits.

## D. Make the deployed app public while keeping GitHub private

1. Wait until the app finishes deploying.
2. Open the app's **Share** menu or **App settings → Sharing**.
3. Under **Who can view this app**, select **This app is public and searchable**.
4. Save the setting.
5. Confirm the GitHub repository remains **Private** under GitHub Settings → General → Danger Zone / Change visibility (do not change it).

The Streamlit app will now have a shareable `https://<chosen-subdomain>.streamlit.app` URL. Copy the actual URL from the deployed app; the suggested subdomain is not guaranteed to be available.

Official guidance:
- https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy
- https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app

## E. Pre-customer validation

Run through all of these tests using synthetic data before sharing:

- [ ] App opens from a signed-out/incognito browser.
- [ ] Access-code gate appears and accepts the configured code.
- [ ] Sample knowledge pack loads.
- [ ] PDF, DOCX, XLSX, CSV, TXT and LOG documents upload successfully.
- [ ] Index builds and document/passages counts appear.
- [ ] Gemini/OpenAI generation returns an answer when configured.
- [ ] Local hybrid mode clearly labels its output as an evidence preview (not LLM generation).
- [ ] Retrieved passages show correct file and page/sheet/row/line references.
- [ ] Clear workspace removes the current session's uploaded document state.
- [ ] Another browser session cannot see the first session's uploaded documents or conversation.
- [ ] The app works after a reboot/redeploy.

## Important data and security limitations

- The app is a presales prototype, not a production enterprise document platform.
- Uploaded files, extracted text and chat history are held in Streamlit session memory; there is no durable multi-tenant document store.
- A public URL plus a shared access code is not a substitute for SSO, per-customer authentication, robust abuse prevention, contractual data controls or a security assessment.
- Do not upload confidential customer files unless the customer has explicitly approved the use and the data flow.
- When Gemini/OpenAI generation or embeddings are enabled, questions and retrieved text excerpts are transmitted to the chosen provider.
- Scanned/image-only PDF OCR, embedded chart/image extraction and deep spreadsheet formula interpretation are not included in this version.
- Do not use the prototype's answers as sole evidence for legal, safety, quality-release or other high-impact decisions.

## Streamlit Community Cloud notes

- Community Cloud requires admin permission on the source repository.
- To access a private repository, Community Cloud must be authorized for private repository access through Linked accounts / Source control.
- An app deployed from a private repo is initially private; its app visibility can be changed to public independently of GitHub repo visibility.
- Community Cloud's sharing model currently limits a workspace to one private app at a time; changing this app to public avoids keeping it as a private app.
- For public demos, use synthetic documents and a demo access code. Keep API secrets in Streamlit's Secrets settings only.
