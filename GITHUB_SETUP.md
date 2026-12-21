# GitHub repository setup

## Recommended repository settings

- Repository name: `aquilume` (provisional project name; see `TRADEMARKS.md`).
- Visibility: **Private**.
- Initial branch: `main`.
- Do not initialise the repository with a README, licence, or `.gitignore` because
  those files are already included in this project.
- Do not add real API keys, `.streamlit/secrets.toml`, `.env` files, customer
  documents, or production data.

## Push from macOS or Linux

Run these commands from the extracted project directory after creating an empty
private repository under the GitHub account you control:

```bash
git init -b main
git add .
git status --short
git commit -m "Initial proprietary release of AQUILUME RAG Studio"
git remote add origin https://github.com/subroy77/aquilume.git
git push -u origin main
```

Authenticate using
Git Credential Manager, GitHub CLI, or an SSH key. Never paste a personal access
token into this file or commit it to the repository.

## Verify before pushing

```bash
git status --short
git check-ignore .streamlit/secrets.toml .env
```

The second command should show that local secrets are ignored. Review `git
status` and confirm that no customer-confidential files, secrets, `.venv`, or
compiled Python cache files are staged.

## Access control

Keep the repository private. Invite only collaborators who need source access.
Repository access does not grant permission to deploy, copy, rebrand, redistribute,
or commercialise the software. Use a separate written agreement to grant any
such permission.
