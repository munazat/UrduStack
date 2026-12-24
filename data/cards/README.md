# Dataset cards

One card per source. Licence facts were read from the Hugging Face pages on 2026-12-23. The original licence files
in linked repositories were **not** checked yet. Until they are, every source is marked `quarantine` for any paid
product use. A dataset being downloadable does not mean we may use it commercially.

| Source | Page licence | Card | Status | Allowed use now |
|---|---|---|---|---|
| Roman-Urdu-Toxic-Corpus | CC BY 4.0 | empty | quarantine | research and baseline only; credit needed |
| roman_urdu_hate_speech (LUMS) | MIT (via repo) | partial | quarantine | coarse labels only; **never the "Religious Hate" label (A5.4)** |
| urdu-spam-dataset | MIT | yes | quarantine, low value | synthetic, emergency-call domain; not for scam training |
| Roman-Urdu-Parl-split | Apache-2.0 (split only) | yes | quarantine | original corpus licence unknown |

## Original licence check and checksums (2026-12-23)

Revisions and file sizes come from the Hugging Face API. Full SHA-256 per file is in `data/raw/_manifest.json`
(git-ignored); the first 16 hex characters are shown here.

| Source | Revision | Original licence found | Result |
|---|---|---|---|
| community-datasets/roman_urdu_hate_speech | `d1e9fb2fc4d9` | Original repo github.com/haroonshakeel/roman_urdu_hate_speech: `LICENSE` first line "MIT License", Copyright (c) 2020 M. Haroon Shakeel. HF field "mit" matches. | Repo licence allows commercial use with the notice kept. **Unclear:** the texts are tweets, which may carry platform terms the MIT file cannot grant. Stays `quarantine` for paid training until the owners decide (★). Cite Rizwan, Shakeel & Karim, EMNLP 2020. |
| Mavkif/Roman-Urdu-Parl-split | `b9ef67066158` | Original corpus: Alam & Hussain, ACM TALLIP 21(1), 2022. No licence file or download page found. The Apache-2.0 field is the re-splitter's. | `quarantine`. Train file 1.19 GB, not downloaded. |
| hafiz-hassaan-saeed/Roman-Urdu-Toxic-Corpus | `87561e5d70cc` | Only the HF field "cc-by-4.0". README empty, no paper or source. | `quarantine`: provenance unknown. `RUT.parquet` sha `921aba2d95511917` |
| hamza-amin/urdu-spam-dataset | `1357f37811ff` | Only the HF field "MIT". Card: "synthetically generated", ~3,000 rows, emergency-helpline prank calls. | `quarantine`, low value: synthetic and off-domain. |

**Finding:** in roman_urdu_hate_speech, `Fine_Grained/validation` has the same size and SHA-256 (`00eadf726850f32b`)
as `Fine_Grained/train`. The published validation split **is** the training split. Never report a score on it.
Coarse_Grained splits are different files.
