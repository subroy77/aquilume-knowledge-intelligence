# AQUILUME — Knowledge Intelligence Studio

**Private source repository. Proprietary software — all rights reserved.**

The complete AQUILUME RAG Studio source bundle is uploaded to this repository in a compressed bootstrap file. To expand the application into the repository root:

1. Open the **Actions** tab.
2. Select **Expand AQUILUME source**.
3. Click **Run workflow** on branch `main`.
4. Wait for the workflow to complete successfully.
5. Refresh the repository. The application entry point will be `app.py`.

After expansion, the repository will contain the complete Streamlit application, parsers, retrieval engine, provider adapters, synthetic sample pack, tests, launch scripts, documentation, and proprietary licence notices.

## Privacy and secrets

- Keep this GitHub repository **Private**.
- Do not commit API keys, `.env`, `.streamlit/secrets.toml`, customer documents, or production data.
- Configure Gemini/OpenAI API keys in the hosting platform's server-side secrets settings.
- The public demo URL can be deployed separately while this source repository remains private.

## Licence and ownership

The project is proprietary and is not open source. See `LICENSE`, `COPYRIGHT.md`, `THIRD_PARTY_NOTICES.md`, and `TRADEMARKS.md` after expansion. Third-party dependencies and materials remain subject to their own licences. The product name AQUILUME is a provisional working name and is not represented as a registered or cleared trademark.

Copyright notice and rights holder are subject to any applicable employment, consulting, client, assignment, and third-party rights.
