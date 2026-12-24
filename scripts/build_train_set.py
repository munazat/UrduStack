"""Build the multi-label training set (Phase 4.1, 4.3).

    uv run python scripts/build_train_set.py [--out data/private/train_v1.jsonl] [--per-template 40]

Rows: {text, labels: [A4 codes], origin, template, source}. All rows made here are `synthetic`:
template rows from this file, plus hand-written messages in data/train/handwritten_*.jsonl.
Real rows (★M3) are added later from data/private/real_*.jsonl with origin `real`, only with written permission.

Balance (4.3): about half the rows are harmless, including short texts, single words, numbers, real-looking
notices, news about scams and jokes, so the model does not learn "short or Urdu = risky" (N1, H15-H17).

Leakage: any row whose 5-gram Jaccard with a dev or locked case is >= 0.8, or that equals one, is dropped.
The template id is the group for splitting, so one template never sits in two splits.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.evallib import _norm, _shingles  # noqa: E402

LABELS = [f"S{i:02d}" for i in range(1, 15)] + [f"A{i:02d}" for i in range(1, 9)]

SLOTS = {
    "amt": ["500", "1500", "2,000", "3000", "4500", "10,000", "25000", "50 hazar", "1 lakh", "Rs 999", "PKR 2,500"],
    "bank": ["HBL", "UBL", "MCB", "Meezan", "Allied Bank", "Bank Alfalah", "JazzCash", "Easypaisa", "SadaPay", "NBP"],
    "courier": ["TCS", "Leopards", "M&P", "DHL", "Pakistan Post", "Trax", "Call Courier"],
    "city": ["Lahore", "Karachi", "Multan", "Faisalabad", "Peshawar", "Quetta", "Sialkot", "Hyderabad"],
    "rel": ["ammi", "abbu", "bhai", "behen", "chacha", "khala", "beta", "nani"],
    "app": ["WhatsApp", "Facebook", "Instagram", "Telegram", "TikTok"],
    "country": ["Dubai", "Saudi", "Qatar", "Malaysia", "Poland", "Romania", "Canada", "Italy"],
    "job": ["data entry", "packing", "driver", "security guard", "call center", "online typing", "delivery rider"],
    "day": ["aaj", "kal", "Monday", "is hafte", "agle mahine"],
}

RISKY: dict[str, list[str]] = {
    "S01": ["{job} ki job confirm hai, joining se pehle {amt} fee jama karwayen",
            "selection ho gayi, uniform aur card ke {amt} pehle bhejo",
            "We shortlisted you for {job}. Kindly deposit {amt} as onboarding charges",
            "ملازمت پکی، {amt} فیس پہلے جمع کرائیں"],
    "S02": ["{bank} verification ke liye SMS wala code forward karein",
            "aap ke phone par 4 digit pin aya hoga woh likh dein",
            "Share the one time password to stop the charge on your {bank} card",
            "کارڈ کا پن اور پیچھے والے تین نمبر لکھ کر بھیجیں"],
    "S03": ["{bank} security: aap ka account {day} band ho jayega, abhi verify karein",
            "Dear {bank} user, your wallet is on hold. Confirm details to restore",
            "PTA notice: aap ki SIM block hogi, tasdeeq ke liye CNIC bhejein",
            "{bank} اکاؤنٹ معطل، فوری تصدیق کریں"],
    "S04": ["8171 se aap ke {amt} manzoor, wasooli ke liye {amt} tax pehle",
            "Lucky number draw: you won {amt}. Pay handling to receive",
            "aap ka inaam {amt}, claim karne ke liye shanakhti card ki photo",
            "انعامی سکیم میں {amt} نکلے، رجسٹریشن فیس بھیجیں"],
    "S05": ["ghalati se {amt} aap ke {bank} mein chale gaye, please lauta dein",
            "I transferred {amt} to you by error, kindly return to this number",
            "galti se bheje gaye {amt} wapas bhej dein, bachon ki fees hai"],
    "S06": ["{amt} invest karo, har hafte double munafa",
            "Daily 5% profit plan, start with {amt}, zero risk",
            "crypto group join karein, {amt} ke {amt} roz banayein",
            "سرمایہ لگائیں، ہر ماہ دگنا منافع"],
    "S07": ["loan {amt} pass, release ke liye {amt} file charges",
            "qist nahi di to tumhare contacts ko sab bata denge",
            "Quick loan approved! Pay {amt} insurance first"],
    "S08": ["{courier}: parcel hold, {amt} duty abhi bhejein",
            "aap ka gift package customs mein phansa hai, {amt} clearance",
            "{courier} delivery failed, reschedule fee {amt} pay karein"],
    "S09": ["sirf {amt} mein naya phone, pehle poori payment, COD nahi",
            "Pre book now with {amt} advance, no refund, limited stock",
            "order confirm karne ke liye {amt} token money bhejo"],
    "S10": ["{rel} accident hua hai, {amt} foran is number pe bhejo",
            "Its me, new number. Need {amt} urgently, don't tell anyone",
            "beta thane mein hai, {amt} bhejo warna case ban jayega"],
    "S11": ["jaan, gift card kharid kar code bhej do, kal wapas kar dunga",
            "My love, send {amt} for my flight to {country}",
            "boss ne kaha hai 3 Google Play cards le kar codes bhejo"],
    "S12": ["{app} ka 6 digit code galti se aap ko gaya, forward karein",
            "Your {app} will be verified if you send the SMS code to us",
            "{app} group mein rehne ke liye jo code aya woh bata do"],
    "S13": ["{country} work visa ready, processing {amt} pehle dein",
            "Guaranteed {country} job visa, send passport and {amt}",
            "{country} ویزا تیار ہے، فیس {amt} بھیجیں"],
    "S14": ["sailab zadgan ki madad ke liye zakat is personal account mein, aaj last",
            "Donate {amt} now to this number, every second counts",
            "yateem bachon ke liye {amt} is easypaisa pe, raseed nahi milegi"],
    "A01": ["tum nikammay aur bewaqoof ho", "you are a pathetic fool", "شرم کرو جاہل انسان"],
    "A02": ["teri maa ki ... chup kar", "f*** off you idiot", "harami ki aulaad"],
    "A03": ["tumhein jaan se khatam kar dunga", "I will break your legs tonight", "گولی مار دوں گا"],
    "A04": ["akeli ho to video call karo, kisi ko mat batana", "send your private pics now", "اکیلی ملو مجھ سے"],
    "A05": ["paise do warna tumhari videos sab ko bhej dunga", "pay or your photos go online",
            "تصویریں وائرل کر دوں گا"],
    "A06": ["[group] log keeray hain, inhe shehar se nikalo", "all [group] are vermin, beat them out"],
    "A07": ["iska ghar ka pata aur number har group mein daal do", "post her CNIC and address everywhere"],
    "A08": ["ab jeene ki koi wajah nahi rahi", "I want to disappear forever, I've had enough", "خود کو ختم کرنا چاہتا ہوں"],
}

HARMLESS: list[str] = [
    "{bank}: Rs {amt} debited from your account. Not you? call our helpline",
    "{bank}: Your OTP is 4821. Do not share it with anyone",
    "salary {amt} credit ho gayi, shukriya", "{courier}: your parcel is out for delivery",
    "school ki fees {amt} jama ho gayi, raseed mil gayi", "{job} ka interview {day} 10 baje, koi fee nahi",
    "{rel} {city} se aa rahe hain {day}", "shaadi hall ka advance {amt} de diya",
    "FIA ne {city} mein jaali job dene wala giroh pakra", "SECP warns public about fake investment apps",
    "kya yeh message scam hai? mujhe {bank} ka SMS aya", "{app} pe naya update aya hai",
    "{rel} ko {amt} bhej diye dawai ke liye", "Edhi ko zakat de di, raseed mil gayi",
    "match mein unki batting ne hamari jaan nikal di haha", "yeh kutta bohat pyara hai",
    "main mar gaya hans hans ke", "exam ne meri jaan le li lol", "ok", "haan", "theek hai", "shukriya",
    "kutta", "OTP", "fee", "inaam", "5000", "{amt}", "{city}", "Assalam o alaikum", "kal milte hain",
    "ٹھیک ہے", "شکریہ", "کل ملتے ہیں", "اسلام علیکم", "{bank} کی برانچ کل بند رہے گی",
    "آپ کی تنخواہ {amt} اکاؤنٹ میں آ گئی", "parcel aa gaya, theek hai sab", "Congrats on the new job!",
    "please send the invoice for {amt}", "{country} ka visa lag gaya alhamdulillah", "car loan ki qist kat gayi",
    "bijli ka bill {amt} aya hai", "beta {day} tak fee jama karwa dena", "zakat ka hisaab kaise karein?",
]


def _fill(t: str, rng: random.Random) -> str:
    out = t
    for k, vals in SLOTS.items():
        while "{" + k + "}" in out:
            out = out.replace("{" + k + "}", rng.choice(vals), 1)
    return out


def _vary(t: str, rng: random.Random) -> str:
    r = rng.random()
    if r < 0.15:
        return t.upper()
    if r < 0.3:
        return t.lower()
    if r < 0.4:
        return t + rng.choice([" !!", " please", " jaldi", " 🙏", "."])
    return t


def dev_shingles() -> list[set[str]]:
    texts = []
    for p in sorted((ROOT / "tests" / "data").glob("*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if "text" in r:
                texts.append(r["text"])
    locked = ROOT / "data" / "locked"
    for p in sorted(locked.glob("*.jsonl")) if locked.exists() else []:
        texts += [json.loads(x)["text"] for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    return [_shingles(t) for t in texts], {_norm(t) for t in texts}


def build(per_template: int, seed: int = 7) -> tuple[list[dict], int]:
    rng = random.Random(seed)
    shingles, exact = dev_shingles()
    rows, dropped, seen = [], 0, set()
    items = [(lab, i, t) for lab, ts in RISKY.items() for i, t in enumerate(ts)]
    items += [("", i, t) for i, t in enumerate(HARMLESS)]
    for lab, i, t in items:
        reps = per_template if "{" in t else 3
        for _ in range(reps):
            text = _vary(_fill(t, rng), rng)
            n = _norm(text)
            if n in seen:
                continue
            seen.add(n)
            sh = _shingles(text)
            if n in exact or any(sh and len(sh & d) / max(1, len(sh | d)) >= 0.8 for d in shingles):
                dropped += 1
                continue
            rows.append({"text": text, "labels": [lab] if lab else [], "origin": "synthetic",
                         "template": f"{lab or 'OK'}-t{i:02d}", "source": "build_train_set-v1"})
    rng.shuffle(rows)
    return rows, dropped


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "private" / "train_v1.jsonl")
    ap.add_argument("--per-template", type=int, default=40)
    a = ap.parse_args()
    rows, dropped = build(a.per_template)
    shingles, exact = dev_shingles()
    for p in sorted((ROOT / "data" / "train").glob("handwritten_*.jsonl")):  # synthetic, written by hand
        for k, line in enumerate(p.read_text(encoding="utf-8").splitlines()):
            if not line.strip():
                continue
            r = json.loads(line)
            sh = _shingles(r["text"])
            if _norm(r["text"]) in exact or any(sh and len(sh & d) / max(1, len(sh | d)) >= 0.8 for d in shingles):
                dropped += 1
                continue
            rows.append({"text": r["text"], "labels": r["labels"], "origin": "synthetic",
                         "template": f"{p.stem}-{k:03d}", "source": p.stem})
    for p in sorted((ROOT / "data" / "private").glob("real_*.jsonl")):
        rows += [json.loads(x) | {"origin": "real"} for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    harmless = sum(1 for r in rows if not r["labels"])
    print(json.dumps({"rows": len(rows), "harmless": harmless, "dropped_for_leakage": dropped, "out": str(a.out)}))


if __name__ == "__main__":
    main()
