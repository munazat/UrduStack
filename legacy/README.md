# Legacy — not part of the product

These files are from the hackathon version (September 2026). They are kept for reference only.
They are not installed, not tested in CI and must not be imported from `app/`.

| File | Why it left the product |
|---|---|
| `playground.py` | Gradio demo. Shared one global "last result" between all users, so the PDF button could leak another person's message (audit C6). Showed scores and "Looks safe" style wording. |
| `pdf_report.py` | Part of the same leak path. |
| `demo_job_scam.py` | Separate Gradio demo with "Looks legitimate" wording (U4). |
| `whatsapp_bot.py` | No Twilio signature check, Flask development server, raw error text sent to users (C8). A new bot comes in Phase 7, switched off by default. |
| `scripts/consume_feedback.py` | Merged public feedback straight into training data, trusting a confidence value sent by the user (X4). Feedback now goes to quarantine only. |
| `notebooks/launch_demo.ipynb` | Public Gradio link from Colab. A temporary link is not a deployment. |
| `docs/SUBMISSION_SUMMARY.md` | Hackathon form text with numbers that cannot be traced to a recorded run (H14, U8). |
| `tests/*` | Called the removed `/risk-score` endpoint over HTTP, or tested the old keyword layer. `test_adversarial_ci.py` also labelled a real fee notice as "medium" (H5). Replaced by `tests/test_f1_cases.py`. |

To run one of them you need the `legacy` dependency group: `uv sync --group legacy --group ml`.
