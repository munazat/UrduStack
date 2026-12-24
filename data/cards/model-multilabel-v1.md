# Model card: multi-label safety model v1 (trained twice, not in the product)

- **Base:** FacebookAI/xlm-roberta-base @ e73636d, LoRA r=16 on query/value. 22 outputs, one per label (S01–S14, A01–A08).
- **Training data:** `scripts/build_train_set.py`. 1,176 rows, all **synthetic**: templates plus 352 hand-written messages
  (`data/train/handwritten_v1.jsonl` 128, `handwritten_v2.jsonl` 224), 408 harmless (short texts, numbers, real-looking bank,
  courier and OTP notices, scam news, jokes, idioms like "thakan se mar gaya"). Rows within 0.8 5-gram Jaccard of any test or
  locked case are dropped (6 dropped). Real messages are added only with written permission (★M3).
- **Splits:** whole groups (template, person, near-duplicate cluster); no group in two splits. Stratified so every label with
  3+ groups has dev examples: 1,000 train / 176 dev. A06, A07, A02 have only 2 dev examples each.
- **Calibration (dev only):** per-label temperature, then the threshold that catches most while flagging at most 2% of dev rows
  without that label. Labels with fewer than 3 dev examples are **not tuned** (threshold 0.95) and listed as such in
  `calibration.json`. The locked set is never read in training.
- **Intended use:** one input to the rules-first policy. A label is shown only when its measured precision on real data is ≥ 0.80.
  Until then the model can only raise a weak signal to "Be careful", never decide "Danger" alone.
- **Not for:** judging people, politics or religion, automatic blocking, reporting to anyone.
- **Known limits:** synthetic data only; Urdu script under-represented; no voice data. Dev scores are not accuracy claims.

## Runs

| Run | Data | Result on dev | Decision |
|---|---|---|---|
| run2 (2026-12-24, Colab T4) | 953 rows, random group split, 124 dev | Good on S01, S08, S03, S12; many false alarms (S05 50, S02 15, S14 13, S04 11, S09 10 on 124 dev rows); 8 labels had no dev example | **Not used.** Causes: thresholds tuned on 0–2 examples, too few A-label rows |
| run3 (2026-12-24, Colab T4) | 1,176 rows, stratified split, 2% false-alarm cap per label | Harmless dev rows flagged by any label 17/62 (27%); risky flagged 71/114 (62%). Good: S01, S09, S12, S13. Weak: S02, S03, S08, all A labels | **Not used.** Worse than the rules engine on false alarms; next try needs real messages (★M3) |

Details and commands: `docs/RESULTS.md`.
