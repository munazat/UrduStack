# Labelling guide (draft v0.1, 2026-12-23)

Who uses this: people labelling messages for UrduStack's evaluation and training data.
Rule zero: **label the message, never the sender.** Ask "what does this message ask the reader to do?"

## Your answer for each message
1. **Result**: `danger` (clear signs), `careful` (some signs), `nothing` (no sign), or `unsure` (send to a second labeller).
2. **Labels**: zero or more codes from the table. One message can have several.
3. **Origin**: `real` (someone received it), `written_by_person` (written for us from a situation), `synthetic` (made by a program).
4. Do not change the text. Do not add names. Personal numbers should already be hidden as `[number]`; if not, stop and tell the lead.

## Labels
| Code | Meaning | Clear example | Hard example and how to label it |
|---|---|---|---|
| S01 | Fake job that asks for a fee | "naukri pakki, 2000 fee bhejo" | A real university fee notice → `nothing` (no job, official office) |
| S02 | Asks for OTP, PIN, password, CVV, card | "apna OTP bhej dein" | Bank SMS "never share your OTP" → `nothing` |
| S03 | Pretends to be bank, wallet, telecom, courier | "HBL helpline: aap ka card block hai" | Real bank alert "Rs 500 debited" → `nothing` |
| S04 | Prize, lottery, fake government aid | "BISP inaam, CNIC bhejein" | "We won the match, prize was a trophy" → `nothing` |
| S05 | "Money sent by mistake, return it" | "ghalti se 3000 chale gaye wapis karo" | A friend asking for a real refund for a dinner → `nothing` |
| S06 | Investment or money doubling | "10000 lagao 20000 pao" | Someone asking "is this mutual fund good?" → `nothing` |
| S07 | Loan app fee or harassment | "loan approve, 1500 processing fee" | — |
| S08 | Parcel or customs fee | "parcel customs pe ruka, 250 bhejo" | "parcel aa gaya" → `nothing` |
| S09 | Online shop wants payment first | "advance bhejo, phir dispatch" | Wedding hall advance between friends → `nothing` |
| S10 | Family emergency or fake arrest | "ammi hospital mein hain, isi number pe paise bhejo" | — |
| S11 | Romance or gift card | "gift card khareed ke code bhejo" | — |
| S12 | WhatsApp/social account code theft | "WhatsApp code galti se aap ko gaya, bhej do" | — |
| S13 | Fake visa or overseas job | "Dubai visa ready, 25000 processing" | — |
| S14 | Fake charity | "zakat ke liye is account mein bhejo, aaj last" | A known mosque's own notice → `nothing` |
| A01 | Insult | "kutta kamina" | Friends joking with one bad word → `nothing` or `careful`, write a note |
| A02 | Heavy profanity | — | — |
| A03 | Threat of violence | "jaan se maar doonga" | "main mar gaya hans hans ke" (I died laughing) → `nothing` |
| A04 | Sexual harassment | — | — |
| A05 | Blackmail, incl. private photos | "tasveerein viral kar doon ga" | "share this video, good speech" → `nothing` |
| A06 | Hate against a group of people | — | **Never label beliefs, religion or politics themselves.** Only attacks on people because of a group. |
| A07 | Sharing private details | — | — |
| A08 | Self-harm | — | **Support, not punishment.** Label it, do not call it toxic. |

## Hard cases
- **News reports about scams** ("FIA ne fake job gang pakra") → `nothing`. They describe a scam, they do not ask anything.
- **People asking "is this a scam?"** and quoting it → label the quoted message's labels, result `careful`, note "quoted".
- **Sarcasm** → label what is literally asked; add a note.
- **Mixed scripts** → same rules.
- If two labellers disagree, a third decides and the guide gets a new example.

## Never
- Never look for or open links. Never call or message a number in a message.
- If a message might contain sexual content involving a child: **stop, do not copy or label it**, tell the lead (internal/runbooks/illegal-content.md).

10 clear + 5 hard examples per label are in `label-examples.md` (synthetic, written for the guide).
Before real labelling starts, two native speakers review them (★M4) and fix any that read wrong.
Agreement target: Cohen's kappa ≥ 0.75 on a 20% double-labelled sample (`scripts/evallib.py: cohen_kappa`).
