# UrduStack

**Scam and abuse detection for code-switched Pakistani text: Roman Urdu, Urdu script and English, often in the same message.**

UrduStack checks a message for scam, threat and abuse signs, explains in plain words what the message asks for,
and says what to do next — in English, Roman Urdu or Urdu. It is self-hostable: a 4.5 MB LoRA
adapter on the open `xlm-roberta-base` model, with no third-party API calls.

Built for the Bano Qabil × Alibaba Cloud AI Hackathon 2026 (Urdu & Regional Tech track).

📄 [Technical report](docs/report/UrduStack_Technical_Report.pdf) (see [Report corrections](#report-corrections))

---

## Contents

- [The problem](#the-problem)
- [How it works](#how-it-works)
- [Results](#results)
- [Features and their status](#features-and-their-status)
- [Getting started](#getting-started)
- [API reference](#api-reference)
- [Model and data](#model-and-data)
- [Project structure](#project-structure)
- [Testing](#testing)
- [Known limitations](#known-limitations)
- [Roadmap](#roadmap)
- [Report corrections](#report-corrections)
- [Contributors](#contributors)

---

## The problem

Scam and harassment messages in Pakistan are usually written the way people actually type: Roman Urdu mixed
with English, sometimes Urdu script, often with deliberate misspellings.

```
job hai bhai 50000 per week fee bhejo
j0b availabl3, 50000 p3r w33k, s3nd pr0c3ssing f33
j o b  a v a i l a b l e,  s e n d  p r o c e s s i n g  f e e
```

English keyword filters don't know Roman Urdu vocabulary, and a single zero or space defeats them. Most Urdu NLP
models expect Urdu script. UrduStack is built for the mixed case.

> **Status (December 2026): being rebuilt after an audit.** The detection now uses written signals (what a message
> asks for) first, and gives one of four results: *Danger signs found*, *Be careful*, *No known danger signs found*
> (this never means "safe") or *We could not check this*. The numbers in [Results](#results) are from the hackathon
> version and will be replaced by a new, independent evaluation. Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## How it works

```mermaid
flowchart LR
    I[Message] --> L0[Intake<br/>empty, too short, too long,<br/>unsupported language]
    L0 -->|cannot check| X[We could not check this]
    L0 --> L1[Clean copy<br/>zero-width, look-alike letters,<br/>leetspeak, spaced letters, Urdu forms]
    L1 --> L2[Signals<br/>asks for OTP/PIN, money first,<br/>claims to be a bank, threat, blackmail]
    I --> L3[Trained model<br/>XLM-RoBERTa + LoRA,<br/>overlapping windows]
    L2 --> P[Policy v0]
    L3 --> P
    P --> R[One of four results<br/>+ why + what to do now]
```

- **Signals decide.** Signal word lists live in [`data/rules/signals.json`](data/rules/signals.json), in Urdu script,
  Roman Urdu and English. A signal describes what the message *asks for*, and a warning such as
  `OTP kisi ko mat dein` ("give the OTP to nobody") does not count as a request.
- **The model only helps.** Today's model gives high scores to many harmless messages (for example any Urdu-script
  text, or the word `salary`), so on its own it never flags a message. It can raise a weak signal to *Be careful*.
  See [docs/RESULTS.md](docs/RESULTS.md).
- **Explanations** are fixed, human-written sentences per signal in three languages
  ([`data/rules/explanations.json`](data/rules/explanations.json)), with the user's own words highlighted.
  They are drafts until a native reviewer approves them.
- **Without the model** the system can still report signals it found, but it never says *No known danger signs found*.
- **Links are never opened** by the server. They are compared with a list of official domains as text.

## Results

### Evaluation set (107 hand-written messages)

Full system (model + rules), threshold 0.4. Source: [`tests/eval_results_full_t0.4.csv`](tests/eval_results_full_t0.4.csv).

| | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|
| Rules only | 79.4% | 92.6% | 55.6% | 69.4% |
| **Model + rules** | **89.7%** | **92.5%** | **82.2%** | **87.1%** |

Adding the trained model raises recall by 27 points at the same precision. The rules-only row is reproduced by
scoring [`tests/eval_dataset.csv`](tests/eval_dataset.csv) with `app.utils.risk.compute_risk_score`.

| Category | Correct |
|---|---|
| Benign chat | 30 / 32 |
| Code-switched benign | 10 / 10 |
| Tricky benign (negation, money talk) | 18 / 19 |
| Scam (incl. one legitimate job ad) | 22 / 25 |
| Toxic | 16 / 21 |

Errors: 3 false alarms and 8 misses, all listed in the results CSV.

**How to read these numbers:**

- The set is small: 95% confidence interval for accuracy ≈ 82.5–94.2%, for recall ≈ 68.7–90.7%.
- All messages were written by the team, in Roman Urdu and English only. There are no Urdu-script cases yet.
- Ten of the messages are the adversarial cases below, and the rule layer was tuned on them. A few scam messages
  closely resemble the synthetic training templates. Treat this as a development benchmark, not a held-out test.

### Adversarial cases (12)

Leetspeak, character spacing, misspellings and mixed-script text. Source:
[`tests/adversarial_results_model.csv`](tests/adversarial_results_model.csv).

| | Correct |
|---|---|
| Model alone | 9 / 12 (misses the leetspeak and letter-spaced cases) |
| Model + rules | 12 / 12 at threshold 0.4 (10 scored HIGH, 2 MEDIUM) |

The rules catch the obfuscated cases because they contain the specific phrases in these tests. Obfuscated versions
of phrases the rules don't know depend on the model alone.

### New-phrase probe (11)

Phrases written after training, scored by the model alone. Source:
[`tests/novel_probe_results.csv`](tests/novel_probe_results.csv).

- **Caught (7):** a security-deposit scam, a bank-transfer request, an investment scam, an "easy money" offer, and
  three insults.
- **Missed (4):** a direct threat (`jaan se maar doonga`, 0.10), a Roman-Urdu fee request
  (`bhai fee bhej do job pakki hai`, 0.04), a "verification charges" scam (0.18), a gift-card romance scam (0.01).

## Features and their status

| Feature | Status |
|---|---|
| Check (`/v1/check`) | Core. Signals for fake job fees, OTP/PIN requests, bank/wallet impersonation, prizes and fake aid, wrong-transfer, investment, parcel fees, account-code theft, threats, blackmail, insults |
| Trained model | Loaded, but only used as a helper (see above). Retraining is planned |
| Explanations and advice | English, Roman Urdu, Urdu (drafts, need native review) |
| Feedback (`/v1/feedback`) | Goes to a quarantine file only. Text is saved only with a separate consent tick, numbers are hidden, deleted after 90 days. Never used for training automatically |
| Normalization (`/v1/normalize`) | Beta. Known errors: English words are transliterated, some words are wrong |
| Speech (`/v1/transcribe`) | Beta. Checks file type and size first. Whisper `base`: 55.1% word error rate on 50 FLEURS Urdu clips |
| Removed from the product | Gradio playground, job demo, PDF export, WhatsApp bot, simplifier (see [legacy/README.md](legacy/README.md)) |

## Getting started

Needs [uv](https://docs.astral.sh/uv/). Python 3.11 is installed by uv.

```bash
uv sync --group ml                       # runtime + model + test tools (exact versions from uv.lock)
uv run uvicorn app.main:app --port 8000  # website at http://127.0.0.1:8000/
```

The model (≈1.1 GB base download on first start) loads in the background; `/health/ready` says when it is ready.
To start without the model: `URDUSTACK_MODEL=off uv run uvicorn app.main:app`.
In production (`URDUSTACK_ENV=production`) the server refuses to start without the model, and `/docs` is hidden.

### Docker

```bash
docker build -t urdustack .
docker run -p 8000:8000 urdustack
```

### Configuration

| Variable | Purpose | Default |
|---|---|---|
| `URDUSTACK_ENV` | `development` or `production` | `development` |
| `URDUSTACK_MODEL` | `on` or `off` (not allowed in production) | `on` |
| `RISK_MODEL_PATH` | LoRA adapter folder | `models/risk_lora` |
| `URDUSTACK_MAX_CHARS` | Longest text for `/v1/check` | `5000` |
| `URDUSTACK_RATE_PER_MIN` | Requests per minute per IP on `/v1` | `30` |
| `URDUSTACK_PRIVATE_DIR` | Where quarantined feedback is written (never in git) | `data/private` |
| `CORS_ALLOW_ORIGINS` | Comma-separated allowed origins | none |

## API reference

| Method | Endpoint | Input | Output |
|---|---|---|---|
| GET | `/health/live` | — | process is running |
| GET | `/health/ready` | — | 200 when the model is loaded, 503 otherwise, with model state |
| POST | `/v1/check` | `{text, lang: en\|roman\|ur}` | `{result, title, labels, why, what_to_do, note?, self_checks?, already_paid?, check_id, versions}` |
| POST | `/v1/feedback` | `{check_id, shown_result, verdict, consent_to_store_text, text?}` | `{status}` |
| POST | `/v1/normalize` | `{text}` | beta |
| POST | `/v1/transcribe` | audio file (WAV, MP3, M4A, OGG, FLAC; 10 MB) | beta |

`result` is one of `danger`, `careful`, `nothing`, `cannot`. No scores are returned. Errors always look like
`{code, message, request_id, field}`. Text longer than 5,000 characters gets `413`.

```bash
curl -X POST http://127.0.0.1:8000/v1/check -H "Content-Type: application/json" \
  -d '{"text": "aap ka HBL account band ho gaya hai OTP bata dein", "lang": "roman"}'
```

## Model and data

### Training

| Setting | Value |
|---|---|
| Base model | `xlm-roberta-base` |
| Adapter | LoRA on attention `query` and `value`, r = 16, α = 32, dropout 0.1, classifier head trained (4.5 MB) |
| Optimisation | lr 2e-4, batch 16, up to 5 epochs, early stopping (patience 2, validation F1), class-weighted cross-entropy, FP16 on a Colab T4 |
| Split | 70k train / 5k validation / 5k test, max length 128 tokens |
| Calibration | Temperature scaling, grid search over 100 values in [0.5, 5.0] on validation: T = 1.41 |

Training script: [`scripts/train_risk_model.py`](scripts/train_risk_model.py); full pipeline:
[`notebooks/train_risk_model_colab.ipynb`](notebooks/train_risk_model_colab.ipynb).

### Datasets

| Dataset | Role |
|---|---|
| [`hafiz-hassaan-saeed/Roman-Urdu-Toxic-Corpus`](https://huggingface.co/datasets/hafiz-hassaan-saeed/Roman-Urdu-Toxic-Corpus) (72.7k) | Main toxic vs clean data (Roman Urdu) |
| [`community-datasets/roman_urdu_hate_speech`](https://huggingface.co/datasets/community-datasets/roman_urdu_hate_speech) | Extra abusive examples (coarse-grained labels, inverted to 1 = toxic) |
| [`hamza-amin/urdu-spam-dataset`](https://huggingface.co/datasets/hamza-amin/urdu-spam-dataset) | Spam examples |
| [`scripts/generate_scam_data.py`](scripts/generate_scam_data.py) | 1,500 synthetic scam messages from 60 templates (815 unique); 7 scam types; 70% Roman Urdu, 30% Urdu script |
| [`Mavkif/Roman-Urdu-Parl-split`](https://huggingface.co/datasets/Mavkif/Roman-Urdu-Parl-split) (6.37M pairs) | Source for an optional Roman → Urdu frequency map ([`scripts/build_normalizer_map.py`](scripts/build_normalizer_map.py)); built in Colab, not included in the repo |

## Project structure

```
UrduStack/
├── app/
│   ├── main.py              API app, security headers, rate limit, website
│   ├── config.py            All settings and absolute paths, pinned model revisions
│   ├── api/endpoints.py     /health, /v1 routes
│   ├── engine/              clean.py (L1), signals.py (L2, links), check.py (intake, policy, explanations)
│   ├── models/              risk_model.py (trained model), model_manager.py (loading, state), ner_model.py
│   └── utils/               normalization, transliteration, retrieval, transcription (beta), old rule layer
├── data/rules/              signals, official domains, common words, explanations, contacts
├── models/risk_lora/        Trained LoRA adapter + tokenizer
├── scripts/                 training, data, baseline and speed probes, secret scan
├── tests/                   pytest suites; tests/data has the starter cases and sample sets
├── static/                  Check page
├── legacy/                  Old demos, not part of the product
└── docs/                    Results log, report, diagrams
```

## Testing

```bash
uv run pytest -q -m "not model"   # fast suite, no model needed (CI runs this)
uv run pytest -q -m model         # same cases with the real trained model
uv run python scripts/baseline_probe.py   # record what the model says, saved under results/baseline/
```

Every measurement is logged in [docs/RESULTS.md](docs/RESULTS.md) with date, code version, hardware and command.

## Known limitations

**Detection**
- Misses some direct threats (`jaan se maar doonga` → 0.10) and Roman-Urdu fee requests without English keywords.
- Over-flags some short inputs: `salary` → 0.99, `50000 100000 25000` → 1.00, a university fee notice → 0.98.
  Likely learned from number patterns in the synthetic scam templates.
- The rule layer's fuzzy matching flags some everyday words (e.g. `karna`, `kaisa`, `mahina`, `thori`) as abusive,
  because they are within one or two letters of a listed insult. Because the final score is the higher of the two detectors, these produce MEDIUM verdicts on
  harmless messages.
- Not yet evaluated on Urdu-script text.

**Output**
- Urdu and Roman Urdu texts are drafts until reviewed by a native reader.
- Normalization transliterates English words (English-word detection does not trigger), and its "confidence" is the
  share of words changed, not accuracy.
- Entity character offsets can be wrong when a dictionary entry expands to two words.

**System**
- The trained model gives high scores to many harmless messages, including most Urdu-script text, so it is only a helper for now.
- Signal word lists are hand-written and will miss new wordings. They are tested on small team-written sets only.
- Speech-to-text uses the small Whisper `base` model: 55.1% word error rate on 50 FLEURS Urdu clips. FLEURS is clean read speech, so noisy voice notes may do worse. A larger or Urdu-tuned Whisper model is the planned upgrade.
- No measured latency or comparison against an LLM yet.

## Roadmap

1. Independent test set including Urdu script, labelled by people outside the team.
2. Retrain with threat vocabulary, real scam messages and varied harmless short texts.
3. Restrict fuzzy matching to unknown words; fix English-word detection.
4. Urdu and Roman-Urdu advice and explanations.
5. Always-on deployment and a pilot with a job group or university career office.
6. Benchmark against an LLM (e.g. Qwen) on the same evaluation set.

## Report corrections

The technical report was written at submission time. Where it differs from this README, this README is current:

- The evaluation set is hand-written and partly used for tuning; it is not a held-out set.
- The normalization dictionary has 481 entries and the retrieval index 597 phrases (report: 485 and 587).
- LoRA is applied to `query` and `value` only; early stopping uses validation F1.
- Normalization does not feed the classifier, and English words are not passed through unchanged.
- Of the 11 new-phrase probes, 6 match some rule-layer keywords (report: "none").
- Two of the 12 adversarial cases score MEDIUM rather than HIGH.
- The playground has 3 tabs (report: 4); speech confidence is not computed.
- Speech accuracy was not in the report. Measured later: 55.1% WER, 23.1% CER on 50 FLEURS Urdu test clips.

## Contributors

| Name | Role |
|---|---|
| Munaza Tariq | Development |
| Shahoud Shahid | Development |

## License

MIT. See [LICENSE](LICENSE).
