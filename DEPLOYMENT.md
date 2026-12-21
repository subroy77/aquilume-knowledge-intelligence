# AQUILUME Deployment Checklist

## Streamlit Community Cloud

- [ ] Create a GitHub repository owned by the deploying organization.
- [ ] Review and remove all sample/customer files that should not be public.
- [ ] Confirm `.gitignore` excludes `.streamlit/secrets.toml`, `.env`, local virtual environments and databases.
- [ ] Push the complete application source and sample pack.
- [ ] Connect the GitHub repository to Streamlit Community Cloud.
- [ ] Set the main file path to `app.py`.
- [ ] Choose Python 3.12 (or 3.11) in Advanced settings.
- [ ] Add `GEMINI_API_KEY` or `OPENAI_API_KEY` through Streamlit's secrets settings if shared server-side generation is intended.
- [ ] Add a long random `APP_ACCESS_CODE` for a limited customer demo; do not treat this as enterprise authentication.
- [ ] Deploy and test upload, indexing, Q&A, citations, clear workspace, and simultaneous sessions.
- [ ] Check memory use and provider API budgets before inviting external attendees.

## Pre-customer safety check

- [ ] Use synthetic/public files only unless the customer has explicitly approved the data flow.
- [ ] Confirm whether generation or semantic embedding sends retrieved text to a third-party API provider.
- [ ] Verify file-size limits, session reset and access code.
- [ ] Confirm actual source citations open the matching file/location references.
- [ ] Explain scanned PDF OCR, chart/image extraction and legacy `.doc` limitations.
- [ ] Never claim that generated answers are guaranteed correct.
