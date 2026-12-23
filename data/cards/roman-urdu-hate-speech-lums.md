# roman_urdu_hate_speech (LUMS)
- Link: https://huggingface.co/datasets/community-datasets/roman_urdu_hate_speech
- Licence: MIT, via the original repository (not yet checked directly). Citation: Rizwan, Shakeel, Karim, EMNLP 2020, "Hate-speech and offensive language detection in Roman Urdu".
- Collection: 10,000 tweets randomly sampled from 50,000; labelled by 3 annotators, majority vote.
- Labels: coarse 0 = Abusive/Offensive, 1 = Normal (inverted vs our convention). Fine: Religious Hate, Sexism, Profane/Untargeted.
- **Rule A5.4: never use the "Religious Hate" label.** Use coarse labels only; drop fine-grained columns at load time.
- Personal data: tweets; may contain handles. Redact `@handles` before use.
- Sizes on card and viewer disagree (train 7,209 vs 7.21k / valid 2,003 vs 800 / test 801 vs 2k). Recount on download.
- Status: quarantine until repo licence read.
- **Leak in source:** Fine_Grained validation == train (same SHA-256). See README.
