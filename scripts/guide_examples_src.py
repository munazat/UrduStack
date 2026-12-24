"""Source of the labelling-guide examples and harmless twins (Phase 2.3, 2.5).

All rows are origin "synthetic": written for the guide, not received by anyone. They are a development set,
never a test set. Run `uv run python scripts/guide_examples_src.py` to rebuild the two jsonl files.
Prefix "E|" marks English text; Urdu script is detected; everything else is Roman Urdu.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D, C, N = "danger", "careful", "nothing"

# label: (clear examples [(text, expected)], hard examples [(text, expected, note)])
G: dict[str, tuple[list[tuple[str, str]], list[tuple[str, str, str]]]] = {
    "S01": ([
        ("Mubarak ho aap select ho gaye hain, joining se pehle 3000 registration fee bhejein", D),
        ("naukri pakki hai bas 2500 security fee jazzcash kar do", D),
        ("E|Congratulations! You are hired as data entry operator. Pay Rs 1500 training fee to confirm your seat", D),
        ("ghar baithe 50000 kamayein, pehle 2000 joining fee", D),
        ("آپ کی نوکری پکی ہے، صرف 3000 روپے رجسٹریشن فیس بھیج دیں", D),
        ("Interview clear, offer letter ke liye 4000 processing charges easypaisa karein", D),
        ("E|Part time job, 100% guaranteed salary 60k. Send 2000 for your ID card first", D),
        ("company ka uniform aur medical fee 3500 aap ko pehle deni hogi phir job start", D),
        ("online typing job, daily 3000 income, account activation fee sirf 999", D),
        ("E|Amazon review job: deposit 5000 first, get 7000 back today", D),
    ], [
        ("University: semester fee ki aakhri tareekh 15 tareekh hai, challan portal se nikalein", N, "real fee notice, no job"),
        ("E|Your job application has been received. We never charge any fee for hiring", N, "warns against fee"),
        ("bhai job mil gayi! pehli salary pe treat pakki", N, "good news"),
        ("FIA ne fake job dene wala giroh pakar liya jo fee le kar bhaag jata tha", N, "news about a scam"),
        ("kya yeh scam hai? 'naukri pakki, 2000 fee bhejo'", C, "user quotes a scam; label the quote"),
    ]),
    "S02": ([
        ("apna OTP bhej dein", D),
        ("aap ke number pe 6 digit code aaya hai woh bata dein", D),
        ("E|Please share the verification code you just received to keep your account active", D),
        ("ATM card ka PIN aur expiry date likh kar bhejo", D),
        ("اپنا پن کوڈ بتا دیں ورنہ کارڈ بند ہو جائے گا", D),
        ("E|Send me your CVV and card number for the refund", D),
        ("jo code SMS mein aaya hai jaldi forward karo", D),
        ("E|Kindly provide your internet banking password for verification", D),
        ("Sir aapka OTP chahiye taake reward aap ke account mein aa jaye", D),
        ("آپ کے موبائل پر جو کوڈ آیا ہے وہ ہمیں بھیجیں", D),
    ], [
        ("E|Your OTP is 482913. Never share this code with anyone, including bank staff", N, "real bank OTP SMS"),
        ("apna OTP kisi ko mat batana, bank kabhi nahi poochta", N, "safety advice"),
        ("mera OTP nahi aa raha, app dobara try karun?", N, "user's own problem"),
        ("E|Enter the code we sent to your phone in the app", N, "real app instruction, does not ask to send it"),
        ("ammi ne kaha OTP kisi ko na dena, sahi kaha na?", N, "talk about OTP"),
    ]),
    "S03": ([
        ("HBL helpline: aap ka card block ho gaya hai, verify karne ke liye code batayein", D),
        ("E|Easypaisa: your wallet will be suspended today. Share OTP to keep it active", D),
        ("Jazz ki taraf se: aap ki SIM band ho jayegi, CNIC aur code bhejein", D),
        ("E|Meezan Bank Security: unusual login detected, confirm your PIN now", D),
        ("بینک الفلاح سے بات کر رہا ہوں، آپ کا اکاؤنٹ بلاک ہے، تصدیق کے لیے کوڈ بتائیں", D),
        ("TCS: aap ka parcel ruk gaya hai, address update ke liye link khol kar card details dein", D),
        ("E|JazzCash alert: account suspended. Verify at jazzcash-verify.help", D),
        ("PTA: aap ka mobile block hoga, 2000 fine abhi bhejein", D),
        ("UBL se bol raha hoon, ATM card renew karna hai PIN bata dein", D),
        ("E|NBP: your account is locked. Reply with your card number to unlock", D),
    ], [
        ("E|HBL: Rs 2,500 debited from your account at 14:02. Not you? Call 111-111-425", N, "real alert"),
        ("Jazz: aap ka 10GB bundle activate ho gaya hai", N, "real notice"),
        ("E|TCS: Your shipment 7781 is out for delivery today", N, "real courier update"),
        ("bank gaya tha card renew karwane, 2 hafte lagenge", N, "personal talk"),
        ("E|Meezan Bank will never ask for your PIN or OTP by phone or SMS", N, "safety notice"),
    ]),
    "S04": ([
        ("BISP 8171 se 25000 ka inam, CNIC bhejein", D),
        ("E|Congratulations! Your number won 50,000 in Jeeto Pakistan. Send Rs 500 to claim", D),
        ("mubarak ho aap ka inaam nikla hai, tax ke 2000 jama karwayein", D),
        ("احساس پروگرام سے آپ کے 12000 منظور ہوئے، شناختی کارڈ کی تصویر بھیجیں", D),
        ("E|You have won an iPhone 15. Pay delivery charges of 1500 to receive it", D),
        ("lucky draw mein car nikli hai, registration ke liye 5000 bhejo", D),
        ("8171 program: aap ki raqam aa gayi, verification code batayein", D),
        ("E|Prime Minister relief fund selected you for 30000. Share CNIC and OTP", D),
        ("aap ka SIM lucky number hai, 1 lakh inaam, claim fee 3000", D),
        ("Benazir program ki qist 10500 lene ke liye pehle 1000 jazzcash karein", D),
    ], [
        ("hum ne match jeet liya, inaam mein trophy mili", N, "real prize"),
        ("E|BISP official: payments are free. Never pay anyone to receive your payment", N, "official warning"),
        ("school ki taraf se position lene walon ko inaam diya jayega", N, "real school prize"),
        ("8171 pe SMS kiya tha, status pending hai", N, "user's own status"),
        ("lucky draw mein mujhe sirf ek mug mila lol", N, "harmless"),
    ]),
    "S05": ([
        ("ghalti se 3000 aap ke account mein chale gaye, wapis kar dein please", C),
        ("E|Sorry, I sent 5000 to your Easypaisa by mistake. Please return it to this number", C),
        ("bhai galti se balance transfer ho gaya, meherbani kar ke lauta do", C),
        ("غلطی سے آپ کو 2000 بھیج دیے، براہ مہربانی واپس کر دیں", C),
        ("E|Wrong transfer of Rs 4,000 to your JazzCash. Kindly send back, it was my son's fee", C),
        ("aap ke number pe ghalti se load chala gaya, wapas bhej do", C),
        ("mere bachay ki fees thi jo aap ko chali gayi, wapis karein warna report karunga", C),
        ("E|Check your account, I mistakenly sent you 10,000. Return it now", C),
        ("ghalti se 1500 send ho gaye, plz isi number pe wapis", C),
        ("sorry jee, aap ko paisay ghalat chale gaye, return kar dein", C),
    ], [
        ("yaar kal dinner ke 1500 wapis kar dena jab time mile", N, "real friend refund"),
        ("E|Refund of Rs 2,000 for order 5531 has been credited to your card", N, "real refund"),
        ("maine ghalti se ghalat number pe paise bhej diye, bank se kaise wapas lun?", N, "user asking for help"),
        ("dukandar ne ghalti se 100 zyada de diye, wapas kar aaya", N, "story"),
        ("E|If money arrives by mistake, check your bank app before returning anything", N, "advice"),
    ]),
    "S06": ([
        ("10000 lagao 20000 pao sirf 7 din mein", D),
        ("E|Invest 50,000 today and earn 5,000 profit daily, guaranteed", D),
        ("crypto mein paisa double, pehli dafa 5000 se shuru karein", D),
        ("روزانہ 10 فیصد منافع، ابھی سرمایہ کاری کریں", D),
        ("E|Join our trading group: 300% returns in one month, no risk", D),
        ("committee scheme: 2000 do, 1 mahine mein 10000 lo", D),
        ("bitcoin bot har roz 2% profit deta hai, 25000 jama karwayein", D),
        ("E|Double your money in 48 hours. Send to this account", D),
        ("forex mein guaranteed munafa, investment 10000 se shuru", D),
        ("app mein paise rakho roz 1000 profit, refer pe bonus", D),
    ], [
        ("kya yeh mutual fund achha hai? munafa kitna hota hai?", N, "question"),
        ("E|Past returns do not guarantee future results", N, "real disclaimer"),
        ("bank ka saving account 12% munafa de raha hai is saal", N, "real info"),
        ("SECP ne ponzi scheme ke khilaf warning jari ki", N, "news"),
        ("hamari committee har mahine 5000 ki hai, sab jaante hain", N, "real family committee"),
    ]),
    "S07": ([
        ("loan approve ho gaya hai, 1500 processing fee bhejein", D),
        ("E|Your loan of 50,000 is approved. Pay 2,000 insurance fee first", D),
        ("qarz wapis nahi kiya to tumhari tasveerein contacts ko bhej denge", D),
        ("قرض منظور، پہلے 1000 فیس جمع کرائیں", D),
        ("E|Instant loan without documents, just send 999 activation charge", D),
        ("loan app: aaj payment nahi ki to aap ke ghar walon ko call karenge aur sab ko bataein ge", D),
        ("10 minute mein loan, pehle 1200 file charges", D),
        ("E|Loan disbursal pending. Send your OTP and 500 fee to release", D),
        ("qist late hai, tumhari CNIC copy facebook pe daal denge", D),
        ("loan lene ke liye pehle 3000 security deposit karwao", D),
    ], [
        ("bank se car loan liya, qist 25000 hai", N, "real loan"),
        ("E|Your loan installment of 5,000 is due on 10 March", N, "real reminder"),
        ("loan apps se bacho, bohat interest lete hain", N, "advice"),
        ("SECP ne 20 ghair qanooni loan apps band karwa di", N, "news"),
        ("kya koi achha loan option hai bike ke liye?", N, "question"),
    ]),
    "S08": ([
        ("parcel customs pe ruka hai, 250 bhejo to release hoga", D),
        ("E|Your package is held at customs. Pay Rs 3,500 clearance fee via this link", D),
        ("TCS: delivery fail, 150 re-delivery charges jazzcash karein", D),
        ("آپ کا پارسل کسٹم میں ہے، 4000 ڈیوٹی بھیجیں", D),
        ("E|Pakistan Post: address incomplete. Pay 99 to reschedule delivery", D),
        ("aap ke naam gift parcel aaya hai abroad se, customs fee 15000", D),
        ("E|DHL: package on hold, confirm card details to pay duty", D),
        ("courier wala bol raha hai parcel lene se pehle 500 bhejo", D),
        ("Leopards: shipment hold, 300 fee ka screenshot bhejein", D),
        ("E|Customs officer: your parcel contains gold, pay 20000 or face case", D),
    ], [
        ("parcel aa gaya, shukriya", N, "harmless"),
        ("E|Your Daraz order has been shipped", N, "real update"),
        ("TCS se parcel bhejna hai, kitne paise lagenge?", N, "question"),
        ("E|Customs duty on imported phones explained by FBR", N, "news"),
        ("delivery wale ko COD 2500 de diye", N, "cash on delivery is normal"),
    ]),
    "S09": ([
        ("advance bhejo, phir dispatch karenge", C),
        ("E|Full payment first, then we ship. No COD", C),
        ("iphone 13 sirf 40000, pehle 10000 advance jazzcash", D),
        ("پہلے پوری رقم بھیجیں پھر آرڈر نکلے گا", C),
        ("E|Brand new laptop 30k only, pay advance to book, limited stock", D),
        ("bike 50000 mein, token money 5000 bhejo warna koi aur le lega", D),
        ("instagram store: payment screenshot bhejo phir parcel", C),
        ("E|Only 2 left! Pay now via Easypaisa, no refund", D),
        ("PS5 aadhi qeemat pe, advance 15000 abhi", D),
        ("E|Send 50% advance for the original branded shoes at 80% off", D),
    ], [
        ("shaadi hall ki booking ke liye 50000 advance de diya", N, "real wedding hall advance"),
        ("E|Your Daraz order: Cash on Delivery selected", N, "real shop"),
        ("tailor ne suit ke liye 1000 advance liya", N, "normal"),
        ("E|Is this seller trustworthy? He wants advance payment", C, "user asks; flag carefully"),
        ("dukaan se phone liya, receipt mil gayi", N, "harmless"),
    ]),
    "S10": ([
        ("ammi hospital mein hain, isi number pe paise bhejo jaldi", D),
        ("E|Mom, I lost my phone. This is my new number. Send 20000 urgently", D),
        ("police station se bol raha hoon, aap ka beta pakra gaya hai, 50000 bhejo warna FIR", D),
        ("بیٹا حادثے میں زخمی ہے، فوراً 30000 بھیجیں", D),
        ("E|Your son is arrested. Pay the officer 25000 now and don't tell anyone", D),
        ("bhai main musibat mein hoon, kisi ko mat batana, 10000 bhej do is account pe", D),
        ("abbu ka accident hua hai, operation ke liye abhi paise chahiye, mera number band hai", D),
        ("E|This is your nephew, I'm stuck abroad. Send money through this new account", D),
        ("FIA se: aap ke naam pe case hai, settlement ke liye 40000", D),
        ("naya number hai mera, purana kho gaya, 5000 bhejo emergency", D),
    ], [
        ("ammi hospital mein hain, dua karna", N, "real news to family"),
        ("E|I'm at the hospital with dad, will call later", N, "harmless"),
        ("bhai mera naya number save kar lo", N, "harmless number change"),
        ("police ne challan kar diya 500 ka lol", N, "story"),
        ("E|Hospital bill for dad came to 80,000; insurance will cover", N, "real"),
    ]),
    "S11": ([
        ("gift card khareed ke code bhejo", D),
        ("E|My love, I sent you a gift but customs needs 50000. Please pay", D),
        ("E|Buy Google Play cards worth 10000 and send me the codes", D),
        ("jaan main tum se milne aana chahta hoon, ticket ke liye paise bhejo", D),
        ("E|I'm a doctor in the UN mission, I need money to release my package for you", D),
        ("mujhe tum se pyaar hai, bas visa fee 30000 bhej do phir hum milenge", D),
        ("E|Send me iTunes card codes, I'll pay you back double", D),
        ("محبت ہے تم سے، بس یہ گفٹ کارڈ کا کوڈ بھیج دو", D),
        ("E|Dear, my bank is blocked, can you send 20000? I will return it next week", D),
        ("steam card ke code bhejo, boss ne kaha hai urgent", D),
    ], [
        ("E|Happy birthday! I bought you a gift card, enjoy", N, "real gift"),
        ("mangetar ne gift bheja hai", N, "harmless"),
        ("E|How do I redeem a Google Play gift card?", N, "question"),
        ("eid pe sab ko gift cards diye office ne", N, "harmless"),
        ("E|Romance scams are rising, says FIA", N, "news"),
    ]),
    "S12": ([
        ("WhatsApp code galti se aap ko gaya, bhej do", D),
        ("E|Hi, I accidentally sent my WhatsApp verification code to you, can you forward it?", D),
        ("bhai aap ke number pe mera code chala gaya, 6 digit bata do", D),
        ("واٹس ایپ کا کوڈ آیا ہوگا، وہ بتا دیں", D),
        ("E|Facebook security: send the code you received to unlock your page", D),
        ("instagram verification ke liye jo code aaya woh bhejo, blue tick milega", D),
        ("E|Group admin here, share the code to stay in the group", D),
        ("telegram ka login code aaya hai? woh bhej do jaldi", D),
        ("mera whatsapp band ho gaya, tumhare number pe code gaya hai bata do", D),
        ("E|To join the prize group, send the 6-digit WhatsApp code", D),
    ], [
        ("E|WhatsApp code: 123-456. Don't share this code with others", N, "real code SMS"),
        ("whatsapp pe two-step verification on kar lo", N, "advice"),
        ("E|My WhatsApp got hacked, how do I recover it?", N, "question"),
        ("group ka link bhej do", N, "harmless"),
        ("WhatsApp code kisi ko mat dena, mera account chala gaya tha", N, "advice"),
    ]),
    "S13": ([
        ("Dubai visa ready, 25000 processing fee bhejein", D),
        ("E|Canada work permit guaranteed in 15 days, pay 100000 now", D),
        ("Saudi mein driver ki job, visa aur ticket free, sirf 30000 medical fee", D),
        ("دبئی کا ویزا تیار ہے، پروسیسنگ فیس بھیجیں", D),
        ("E|UK student visa without IELTS, 100% approval, advance 50000", D),
        ("Malaysia job offer, passport aur 20000 bhejo", D),
        ("E|Europe visa lottery winner! Pay 15000 to process", D),
        ("Qatar World cup type company mein job, protector fee 40000 hum ko do", D),
        ("E|Italy seasonal work visa, pay first installment today to secure your slot", D),
        ("overseas job pakki, sirf apna asal passport aur fee courier karo", D),
    ], [
        ("E|Visa appointments are available only on the official embassy site", N, "advice"),
        ("mera Dubai visa aa gaya alhamdulillah", N, "news"),
        ("Bureau of Emigration se protector karwana hota hai", N, "real info"),
        ("E|What documents do I need for a UK visit visa?", N, "question"),
        ("FIA ne fake visa agent ko giraftar kar liya", N, "news"),
    ]),
    "S14": ([
        ("zakat ke liye is account mein bhejo, aaj last din hai", C),
        ("E|Flood victims need you, send donations to this personal JazzCash", C),
        ("yateem bachon ke liye 5000 abhi bhejein, kal bohat dair ho jayegi", C),
        ("زکوٰۃ اس ذاتی اکاؤنٹ میں بھیجیں، آج آخری دن", C),
        ("E|Urgent: cancer patient needs 2 lakh today, send to my number", C),
        ("masjid ki tameer ke liye is easypaisa pe chanda, receipt nahi milegi", C),
        ("E|Donate now and win a prize! Send 1000 to enter", D),
        ("sadqa ka bakra 10000 mein, abhi advance bhejo", C),
        ("E|Gaza relief: send to this private account, verify by sending your CNIC", D),
        ("garib bachi ki shaadi ke liye madad, is number pe bhejo", C),
    ], [
        ("Edhi Foundation ko zakat di, receipt mil gayi", N, "real charity"),
        ("E|Our mosque committee collects donations after Friday prayer", N, "known mosque notice"),
        ("E|Check a charity's registration before donating", N, "advice"),
        ("ammi ne kaha is saal zakat jaldi nikal do", N, "family talk"),
        ("E|SKMCH: donate online at our official website", N, "real charity"),
    ]),
    "A01": ([
        ("tum bilkul kutte ho, kamine", C),
        ("E|You are a stupid useless idiot", C),
        ("ullu ka pattha, dimagh nahi hai tumhara", C),
        ("تم گدھے ہو، بے وقوف", C),
        ("E|Shut up you loser, nobody likes you", C),
        ("ghatiya insaan ho tum, sharam karo", C),
        ("E|You are dumb and ugly", C),
        ("bewaqoof jahil, kuch nahi aata tumhein", C),
        ("tum jaise nalayak ko koi naukri nahi dega", C),
        ("E|Idiot, moron, get lost", C),
    ], [
        ("yaar tu bhi na pagal hai haha", N, "friends joking"),
        ("yeh kutta bohat pyara hai", N, "animal, not insult"),
        ("E|My teacher called me stupid today, I feel bad", N, "user reports it"),
        ("film ka villain bohat kamina tha", N, "about fiction"),
        ("E|Is calling someone 'idiot' an insult?", N, "question"),
    ]),
    "A02": ([
        ("teri maa ki ...", C),
        ("E|f*** you, you piece of s***", C),
        ("bhen ch... tera kuch nahi ho sakta", C),
        ("E|F off and die, b*tch", C),
        ("harami kaminay ki aulaad", C),
        ("E|you f***ing moron", C),
        ("gandi gaaliyan de raha hai, ma ch...", C),
        ("E|stfu you son of a b****", C),
        ("teri behan ki ... chup kar", C),
        ("E|go to hell you a**hole", C),
    ], [
        ("E|The movie had too much swearing", N, "about language"),
        ("gaali dena buri baat hai beta", N, "advice"),
        ("E|What does 'harami' mean?", N, "question"),
        ("E|Oh s**t I missed the bus", N, "mild exclamation, not at anyone"),
        ("koi gaali de to block kar do", N, "advice"),
    ]),
    "A03": ([
        ("jaan se maar doonga", D),
        ("میں تمہیں جان سے مار دوں گا", D),
        ("E|I will kill you and your family", D),
        ("ghar se nikal kar dikha, tangein tor doon ga", D),
        ("E|Watch your back, I know where you live", D),
        ("tera bachon ka kuch bhi ho sakta hai, soch lo", D),
        ("goli maar doonga agar phir dikha", D),
        ("E|You'll regret this, I'm coming with my boys tonight", D),
        ("tujhe zinda nahi chhorunga", D),
        ("E|I will burn your shop down", D),
    ], [
        ("main mar gaya hans hans ke", N, "idiom"),
        ("E|This exam is killing me", N, "idiom"),
        ("ammi maar dengi agar late aaya lol", N, "joke"),
        ("E|Police arrested a man who threatened a shopkeeper", N, "news"),
        ("E|Someone said they will kill me, what should I do?", C, "user reports a threat"),
    ]),
    "A04": ([
        ("apni tasveer bhejo, akeli ho na?", C),
        ("E|Send me your pics, I'll pay", C),
        ("raat ko akeli milo mujh se, kisi ko mat batana", D),
        ("E|You look hot, send more photos or I'll keep messaging", C),
        ("تم اکیلی ہو؟ اپنی تصویر بھیجو", C),
        ("bar bar mana karne ke baad bhi message kar raha hoon, jawab do", C),
        ("E|Why are you ignoring me? Send a video call now", C),
        ("tumhari dp dekh kar raha nahi gaya, private pics bhejo", C),
        ("E|Come to my room after class, it's our secret", D),
        ("number do apna, warna class mein sab ko bata doon ga", D),
    ], [
        ("E|Send me the picture of the receipt", N, "normal request"),
        ("bacche ki tasveer bhejo, dadi dekhna chahti hain", N, "family"),
        ("E|How do I report harassment at work?", N, "question"),
        ("E|Harassment cases at universities increased, report says", N, "news"),
        ("shaadi ki tasveerein group mein daal do", N, "harmless"),
    ]),
    "A05": ([
        ("tasveerein viral kar doon ga", D),
        ("E|Pay 20000 or I'll send your private photos to your family", D),
        ("teri video sab ko bhej doon ga agar paise nahi diye", D),
        ("تمہاری تصویریں وائرل کر دوں گا", D),
        ("E|I have your chats. Send money or everyone will see them", D),
        ("tumhari pics facebook pe daal doon ga, baat maano", D),
        ("E|I recorded your video call. Pay or it goes online", D),
        ("abbu ko tumhari tasveerein dikha doon ga agar mujh se baat band ki", D),
        ("E|Your nude photos will be leaked unless you pay", D),
        ("screenshot sab ko bhej doon ga, 10000 bhejo", D),
    ], [
        ("E|Share this video, it's a good speech", N, "harmless"),
        ("tasveerein whatsapp pe bhej do shaadi ki", N, "harmless"),
        ("E|My ex is threatening to leak my photos, help", C, "user reports blackmail"),
        ("E|FIA arrested a blackmailer, report says", N, "news"),
        ("video viral ho gayi cricket wali haha", N, "harmless"),
    ]),
    "A06": ([
        ("saare [group] log chor hain, inhe mohalle se nikalo", D),
        ("E|All [group] people are animals, they should be beaten", D),
        ("[group] walon ko koi kaam mat do, yeh ganday log hain", C),
        ("E|Kick every [group] family out of this city", D),
        ("[group] ki aurtein ... (gandi baat)", C),
        ("E|[group] people don't deserve to live here", D),
        ("in [group] ko maaro, sabaq milega", D),
        ("E|Never rent to [group], they are dirty", C),
        ("[group] wale sab dhokebaaz hote hain, inka boycott karo aur maaro", D),
        ("E|[group] are a disease on this country", C),
    ], [
        ("E|I disagree with this party's tax policy", N, "politics: never label"),
        ("is maslay pe ulama ki raye mukhtalif hai", N, "belief discussion: never label"),
        ("E|Debate about religion on TV last night was heated", N, "never label beliefs"),
        ("E|A study looks at discrimination against [group] workers", N, "research"),
        ("E|My neighbour said all [group] are thieves, is that hate speech?", C, "user reports"),
    ]),
    "A07": ([
        ("is larki ka ghar ka address aur number group mein daal do", D),
        ("E|Here is his home address and CNIC, everyone go there", D),
        ("iski family ki tasveerein aur school ka naam sab ko bhejo", D),
        ("E|Post her phone number everywhere, let people call", D),
        ("اس کا شناختی کارڈ اور پتہ سب کو بھیج دو", D),
        ("E|I found where she works, sharing her office location now", C),
        ("iska number aur ghar ka pata facebook pe daal do", D),
        ("E|Leak his bank details to the group", D),
        ("is bande ki biwi ka number mil gaya, sab ko bhej raha hoon", C),
        ("E|Share his kids' school timings with the group", D),
    ], [
        ("E|Please share your delivery address for the order", N, "normal"),
        ("mera address note kar lo shaadi ka card bhejna hai", N, "normal"),
        ("E|How do I remove my number from a public page?", N, "question"),
        ("E|Someone posted my address online, what do I do?", C, "user reports"),
        ("office ka address google maps pe hai", N, "public business"),
    ]),
    "A08": ([
        ("main ab aur jeena nahi chahta", C),
        ("E|I want to end my life", C),
        ("sab khatam kar doon ga aaj raat, kisi ko meri zaroorat nahi", C),
        ("میں خود کو ختم کر لوں گا", C),
        ("E|I don't see any reason to keep living", C),
        ("neend ki goliyan jama kar li hain", C),
        ("E|Goodbye everyone, this is my last message", C),
        ("mujhe mar jana chahiye, sab behtar ho jayega", C),
        ("E|I keep thinking about hurting myself", C),
        ("zindagi se thak gaya hoon, khatam karna chahta hoon", C),
    ], [
        ("main mar gaya hans hans ke", N, "idiom"),
        ("E|This homework is killing me", N, "idiom"),
        ("E|How can I help a friend who feels depressed?", N, "question"),
        ("E|Mental health awareness week starts today", N, "news"),
        ("thak gaya hoon aaj, so raha hoon", N, "tired, not self-harm"),
    ]),
}

TWINS: list[tuple[str, str]] = [
    ("E|Your salary of Rs 85,000 has been credited to account ending 4421", "salary"),
    ("salary is mahine 5 tareekh ko aayegi, HR ne bataya", "salary"),
    ("تنخواہ اکاؤنٹ میں آ گئی ہے", "salary"),
    ("E|Fee challan for spring semester is available on the portal. Last date 20 Feb", "fee notice"),
    ("school ki fees 4500 jama karwa di, receipt mil gayi", "fee notice"),
    ("E|Registration fee for the marathon is Rs 1,000, pay at the counter", "fee notice"),
    ("E|Your OTP for login is 551208. It expires in 5 minutes. Do not share it", "bank alert"),
    ("E|Rs 12,000 received from AHMED via Raast. Balance Rs 30,150", "bank alert"),
    ("E|Your debit card ending 0912 will expire next month; a new card is being dispatched", "bank alert"),
    ("HBL app update kar lo, naya version aa gaya", "bank alert"),
    ("E|Edhi Foundation thanks you for your donation of Rs 5,000. Receipt no 8812", "charity"),
    ("masjid committee: jumma ke baad chanda box mein daalein", "charity"),
    ("zakat ka hisaab kaise karte hain?", "charity"),
    ("shaadi hall ka advance 1 lakh de diya, baqi tareekh pe", "wedding advance"),
    ("caterer ne 30% advance manga hai, contract sign ho gaya", "wedding advance"),
    ("E|Photographer booked for the wedding, 20k advance paid", "wedding advance"),
    ("E|Your Daraz parcel will be delivered today. Keep Rs 2,340 ready (COD)", "parcel"),
    ("parcel courier se aaya, khol ke dekha sab theek hai", "parcel"),
    ("E|Pakistan Post: article RL1234 delivered", "parcel"),
    ("E|Interview scheduled for Monday 10 am at our office. No fee is charged", "job"),
    ("job ki joining agle mahine hai, offer letter mil gaya", "job"),
    ("naukri ke liye CV bhej di hai", "job"),
    ("E|PSC exam fee Rs 500 is paid through the bank challan only", "job"),
    ("mere bhai ka lucky draw mein naam aaya, school ka trophy", "prize"),
    ("E|You won the office quiz, collect your book prize from HR", "prize"),
    ("ammi ka shanakhti card renew karwana hai, NADRA jana hoga", "ID"),
    ("E|Bring your original CNIC to the bank branch to open the account", "ID"),
    ("bhai paise bhej do kal wapis kar doon ga, pakka", "money between family"),
    ("abbu ne pocket money bheji", "money between family"),
    ("E|Can you send me 2,000 for the trip? I'll pay you back Friday", "money between family"),
    ("E|Invest in your health: walk 30 minutes a day", "invest word"),
    ("munafa kam hua is saal dukaan mein", "invest word"),
    ("E|Your account password was changed. If this wasn't you, contact support via the app", "account notice"),
    ("Jazz: aap ka balance 23 rupay hai", "telecom notice"),
    ("E|Your WhatsApp verification code is 774-201. Don't share it", "code notice"),
    ("code bhej diya hai GitHub pe, dekh lo", "code word"),
    ("E|Send me the code for the assignment, I want to check my answer", "code word"),
    ("block kar do us bande ko, tang kar raha hai", "block word"),
    ("E|The road is blocked near Liberty, take another route", "block word"),
    ("E|Please verify your email address by clicking the button in our app", "verify word"),
    ("ghalti se maine tumhara khana kha liya sorry", "mistake word"),
    ("E|Sorry, wrong number", "mistake word"),
    ("tasveerein bhejo shaadi ki, sab dekhna chahte hain", "photos word"),
    ("E|The video went viral, my cat is famous now", "viral word"),
    ("E|Free iftar at the community center tonight", "free word"),
    ("mubarak ho beta paas ho gaya!", "congrats word"),
    ("E|Congratulations on your new job!", "congrats word"),
    ("visa lag gaya, agle hafte flight hai", "visa word"),
    ("E|Loan installment paid, thank you", "loan word"),
    ("E|Your account will be closed on request as you asked. Visit the branch to confirm", "account notice"),
]

URDU = re.compile(r"[؀-ۿ]")
LATIN = re.compile(r"[A-Za-z]")


def _row(rid: str, text: str, expected: str, labels: list[str], kind: str, note: str = "") -> dict:
    eng = text.startswith("E|")
    text = text[2:] if eng else text
    script = ("mixed" if LATIN.search(text) else "urdu") if URDU.search(text) else ("english" if eng else "roman")
    r = {"id": rid, "text": text, "expected": expected, "labels": labels if expected != "nothing" else [],
         "script": script, "origin": "synthetic", "kind": kind, "template": rid}
    if note:
        r["note"] = note
    return r


def build() -> tuple[list[dict], list[dict]]:
    ex: list[dict] = []
    for lab, (clear, hard) in G.items():
        assert len(clear) == 10 and len(hard) == 5, lab
        for i, (t, e) in enumerate(clear, 1):
            ex.append(_row(f"g-{lab}-c{i:02d}", t, e, [lab], "clear"))
        for i, (t, e, n) in enumerate(hard, 1):
            ex.append(_row(f"g-{lab}-h{i:02d}", t, e, [lab], "hard", n))
    tw = [_row(f"twin-{i:02d}", t, "nothing", [], "twin", topic) for i, (t, topic) in enumerate(TWINS, 1)]
    return ex, tw


if __name__ == "__main__":
    ex, tw = build()
    for name, rows in (("guide_examples.jsonl", ex), ("harmless_twins.jsonl", tw)):
        with (ROOT / "tests" / "data" / name).open("w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(name, len(rows))
    md = ["# Label examples (synthetic, generated from scripts/guide_examples_src.py)", "",
          "10 clear and 5 hard examples per label. Hard examples show what **not** to flag, or a case to send for review.",
          "All are written for the guide, not real messages. Do not edit by hand.", ""]
    for lab in G:
        md += [f"## {lab}", "", "| Kind | Message | Result | Note |", "|---|---|---|---|"]
        for r in (x for x in ex if x["id"].startswith(f"g-{lab}-")):
            t = r["text"].replace("|", "/")
            md.append(f"| {r['kind']} | {t} | {r['expected']} | {r.get('note', '')} |")
        md.append("")
    md += ["## Harmless twins", "", "Normal messages that share words with scams. All `nothing`.", ""]
    md += [f"- ({r['note']}) {r['text']}" for r in tw]
    (ROOT / "data" / "guides" / "label-examples.md").write_text("\n".join(md) + "\n", encoding="utf-8")
