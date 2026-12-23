# Model card: multi-label safety model v1 (not trained yet)

- **Base:** FacebookAI/xlm-roberta-base @ e73636d, LoRA r=16 on query/value. 22 outputs, one per label (S01–S14, A01–A08).
- **Training data:** `scripts/build_train_set.py` v1. 953 rows, all **synthetic**: templates plus 127 hand-written messages (329 harmless, incl. short texts,
  numbers, real-looking notices, scam news, jokes). Rows within 0.8 5-gram Jaccard of any test case are dropped (4 dropped).
  Real messages are added only with written permission (★M3).
- **Splits:** grouped by template/source/person and near-duplicate clusters; no group in two splits.
- **Calibration:** per-label temperature and threshold, chosen on the dev split only. The locked set is never read in training.
- **Intended use:** one input to the rules-first policy. A label is shown only when its measured precision on real data is ≥ 0.80.
  Until then the model can only raise a weak signal to "Be careful", never decide "Danger" alone.
- **Not for:** judging people, politics or religion, automatic blocking, reporting to anyone.
- **Known limits:** synthetic data only; Urdu script under-represented; no voice data. Scores here are not accuracy claims.
- **Status:** CPU smoke test passed (tiny model, 4 steps). Full training needs the Colab notebook `notebooks/train_multilabel_colab.ipynb` (★M5).
