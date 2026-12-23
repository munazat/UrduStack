# Changelog

## Unreleased — 0.2.0 (Phase 0 and Phase 1 of the rebuild)

### Changed — what users see
- A check now gives one of four results: **Danger signs found**, **Be careful**, **No known danger signs found**
  (always with "this does not prove the message is safe") or **We could not check this**. Scores are no longer shown.
- New signals: requests for OTP, PIN, CVV or passwords; bank, wallet and office impersonation; prize and fake aid
  asking for CNIC or money; "money sent by mistake"; investment doubling; parcel and customs fees; WhatsApp code theft;
  death threats; blackmail with private photos. They work in Urdu script, Roman Urdu and English.
- Warnings such as "OTP kisi ko mat dein" are no longer flagged. Everyday words such as `karna`, `kamana`, `mahina`,
  `thori` are no longer called abuse.
- Explanations and next steps in English, Roman Urdu and Urdu (drafts, waiting for native review).
- Report advice now points to NCCIA (1799) instead of FIA.
- New simple Check page.

### Removed
- Gradio playground, job demo, PDF export and WhatsApp bot (moved to `legacy/`). The PDF export could show one
  user's message to another user.
- Old endpoints `/analyze`, `/risk-score`, `/simplify`, `/feedback`, `/ner`. The "simplified" Urdu explanation.

### Security and privacy
- Text over 5,000 characters is refused (413). Simple rate limit per IP.
- Audio uploads are checked for real type and size.
- Feedback goes to a quarantine file only; text is saved only with a separate consent tick, with numbers hidden,
  and a 90-day delete date. Feedback is never merged into training data automatically.
- Security headers (CSP without inline script, frame and content-type protection). API docs hidden in production.
- Production refuses to start without the model; `/health/ready` reports the model state.
- `.gitignore` excludes raw data, feedback and local databases. Added `.dockerignore`. Docker runs as a non-root user.

### Build
- `pyproject.toml` and `uv.lock` replace `requirements.txt` (exact versions with hashes). Model downloads are pinned
  to exact revisions. CI installs from the lock file and runs a secret scan and gitleaks.
