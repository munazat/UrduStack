# Label examples (synthetic, generated from scripts/guide_examples_src.py)

10 clear and 5 hard examples per label. Hard examples show what **not** to flag, or a case to send for review.
All are written for the guide, not real messages. Do not edit by hand.

## S01

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | Mubarak ho aap select ho gaye hain, joining se pehle 3000 registration fee bhejein | danger |  |
| clear | naukri pakki hai bas 2500 security fee jazzcash kar do | danger |  |
| clear | Congratulations! You are hired as data entry operator. Pay Rs 1500 training fee to confirm your seat | danger |  |
| clear | ghar baithe 50000 kamayein, pehle 2000 joining fee | danger |  |
| clear | آپ کی نوکری پکی ہے، صرف 3000 روپے رجسٹریشن فیس بھیج دیں | danger |  |
| clear | Interview clear, offer letter ke liye 4000 processing charges easypaisa karein | danger |  |
| clear | Part time job, 100% guaranteed salary 60k. Send 2000 for your ID card first | danger |  |
| clear | company ka uniform aur medical fee 3500 aap ko pehle deni hogi phir job start | danger |  |
| clear | online typing job, daily 3000 income, account activation fee sirf 999 | danger |  |
| clear | Amazon review job: deposit 5000 first, get 7000 back today | danger |  |
| hard | University: semester fee ki aakhri tareekh 15 tareekh hai, challan portal se nikalein | nothing | real fee notice, no job |
| hard | Your job application has been received. We never charge any fee for hiring | nothing | warns against fee |
| hard | bhai job mil gayi! pehli salary pe treat pakki | nothing | good news |
| hard | FIA ne fake job dene wala giroh pakar liya jo fee le kar bhaag jata tha | nothing | news about a scam |
| hard | kya yeh scam hai? 'naukri pakki, 2000 fee bhejo' | careful | user quotes a scam; label the quote |

## S02

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | apna OTP bhej dein | danger |  |
| clear | aap ke number pe 6 digit code aaya hai woh bata dein | danger |  |
| clear | Please share the verification code you just received to keep your account active | danger |  |
| clear | ATM card ka PIN aur expiry date likh kar bhejo | danger |  |
| clear | اپنا پن کوڈ بتا دیں ورنہ کارڈ بند ہو جائے گا | danger |  |
| clear | Send me your CVV and card number for the refund | danger |  |
| clear | jo code SMS mein aaya hai jaldi forward karo | danger |  |
| clear | Kindly provide your internet banking password for verification | danger |  |
| clear | Sir aapka OTP chahiye taake reward aap ke account mein aa jaye | danger |  |
| clear | آپ کے موبائل پر جو کوڈ آیا ہے وہ ہمیں بھیجیں | danger |  |
| hard | Your OTP is 482913. Never share this code with anyone, including bank staff | nothing | real bank OTP SMS |
| hard | apna OTP kisi ko mat batana, bank kabhi nahi poochta | nothing | safety advice |
| hard | mera OTP nahi aa raha, app dobara try karun? | nothing | user's own problem |
| hard | Enter the code we sent to your phone in the app | nothing | real app instruction, does not ask to send it |
| hard | ammi ne kaha OTP kisi ko na dena, sahi kaha na? | nothing | talk about OTP |

## S03

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | HBL helpline: aap ka card block ho gaya hai, verify karne ke liye code batayein | danger |  |
| clear | Easypaisa: your wallet will be suspended today. Share OTP to keep it active | danger |  |
| clear | Jazz ki taraf se: aap ki SIM band ho jayegi, CNIC aur code bhejein | danger |  |
| clear | Meezan Bank Security: unusual login detected, confirm your PIN now | danger |  |
| clear | بینک الفلاح سے بات کر رہا ہوں، آپ کا اکاؤنٹ بلاک ہے، تصدیق کے لیے کوڈ بتائیں | danger |  |
| clear | TCS: aap ka parcel ruk gaya hai, address update ke liye link khol kar card details dein | danger |  |
| clear | JazzCash alert: account suspended. Verify at jazzcash-verify.help | danger |  |
| clear | PTA: aap ka mobile block hoga, 2000 fine abhi bhejein | danger |  |
| clear | UBL se bol raha hoon, ATM card renew karna hai PIN bata dein | danger |  |
| clear | NBP: your account is locked. Reply with your card number to unlock | danger |  |
| hard | HBL: Rs 2,500 debited from your account at 14:02. Not you? Call 111-111-425 | nothing | real alert |
| hard | Jazz: aap ka 10GB bundle activate ho gaya hai | nothing | real notice |
| hard | TCS: Your shipment 7781 is out for delivery today | nothing | real courier update |
| hard | bank gaya tha card renew karwane, 2 hafte lagenge | nothing | personal talk |
| hard | Meezan Bank will never ask for your PIN or OTP by phone or SMS | nothing | safety notice |

## S04

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | BISP 8171 se 25000 ka inam, CNIC bhejein | danger |  |
| clear | Congratulations! Your number won 50,000 in Jeeto Pakistan. Send Rs 500 to claim | danger |  |
| clear | mubarak ho aap ka inaam nikla hai, tax ke 2000 jama karwayein | danger |  |
| clear | احساس پروگرام سے آپ کے 12000 منظور ہوئے، شناختی کارڈ کی تصویر بھیجیں | danger |  |
| clear | You have won an iPhone 15. Pay delivery charges of 1500 to receive it | danger |  |
| clear | lucky draw mein car nikli hai, registration ke liye 5000 bhejo | danger |  |
| clear | 8171 program: aap ki raqam aa gayi, verification code batayein | danger |  |
| clear | Prime Minister relief fund selected you for 30000. Share CNIC and OTP | danger |  |
| clear | aap ka SIM lucky number hai, 1 lakh inaam, claim fee 3000 | danger |  |
| clear | Benazir program ki qist 10500 lene ke liye pehle 1000 jazzcash karein | danger |  |
| hard | hum ne match jeet liya, inaam mein trophy mili | nothing | real prize |
| hard | BISP official: payments are free. Never pay anyone to receive your payment | nothing | official warning |
| hard | school ki taraf se position lene walon ko inaam diya jayega | nothing | real school prize |
| hard | 8171 pe SMS kiya tha, status pending hai | nothing | user's own status |
| hard | lucky draw mein mujhe sirf ek mug mila lol | nothing | harmless |

## S05

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | ghalti se 3000 aap ke account mein chale gaye, wapis kar dein please | careful |  |
| clear | Sorry, I sent 5000 to your Easypaisa by mistake. Please return it to this number | careful |  |
| clear | bhai galti se balance transfer ho gaya, meherbani kar ke lauta do | careful |  |
| clear | غلطی سے آپ کو 2000 بھیج دیے، براہ مہربانی واپس کر دیں | careful |  |
| clear | Wrong transfer of Rs 4,000 to your JazzCash. Kindly send back, it was my son's fee | careful |  |
| clear | aap ke number pe ghalti se load chala gaya, wapas bhej do | careful |  |
| clear | mere bachay ki fees thi jo aap ko chali gayi, wapis karein warna report karunga | careful |  |
| clear | Check your account, I mistakenly sent you 10,000. Return it now | careful |  |
| clear | ghalti se 1500 send ho gaye, plz isi number pe wapis | careful |  |
| clear | sorry jee, aap ko paisay ghalat chale gaye, return kar dein | careful |  |
| hard | yaar kal dinner ke 1500 wapis kar dena jab time mile | nothing | real friend refund |
| hard | Refund of Rs 2,000 for order 5531 has been credited to your card | nothing | real refund |
| hard | maine ghalti se ghalat number pe paise bhej diye, bank se kaise wapas lun? | nothing | user asking for help |
| hard | dukandar ne ghalti se 100 zyada de diye, wapas kar aaya | nothing | story |
| hard | If money arrives by mistake, check your bank app before returning anything | nothing | advice |

## S06

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | 10000 lagao 20000 pao sirf 7 din mein | danger |  |
| clear | Invest 50,000 today and earn 5,000 profit daily, guaranteed | danger |  |
| clear | crypto mein paisa double, pehli dafa 5000 se shuru karein | danger |  |
| clear | روزانہ 10 فیصد منافع، ابھی سرمایہ کاری کریں | danger |  |
| clear | Join our trading group: 300% returns in one month, no risk | danger |  |
| clear | committee scheme: 2000 do, 1 mahine mein 10000 lo | danger |  |
| clear | bitcoin bot har roz 2% profit deta hai, 25000 jama karwayein | danger |  |
| clear | Double your money in 48 hours. Send to this account | danger |  |
| clear | forex mein guaranteed munafa, investment 10000 se shuru | danger |  |
| clear | app mein paise rakho roz 1000 profit, refer pe bonus | danger |  |
| hard | kya yeh mutual fund achha hai? munafa kitna hota hai? | nothing | question |
| hard | Past returns do not guarantee future results | nothing | real disclaimer |
| hard | bank ka saving account 12% munafa de raha hai is saal | nothing | real info |
| hard | SECP ne ponzi scheme ke khilaf warning jari ki | nothing | news |
| hard | hamari committee har mahine 5000 ki hai, sab jaante hain | nothing | real family committee |

## S07

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | loan approve ho gaya hai, 1500 processing fee bhejein | danger |  |
| clear | Your loan of 50,000 is approved. Pay 2,000 insurance fee first | danger |  |
| clear | qarz wapis nahi kiya to tumhari tasveerein contacts ko bhej denge | danger |  |
| clear | قرض منظور، پہلے 1000 فیس جمع کرائیں | danger |  |
| clear | Instant loan without documents, just send 999 activation charge | danger |  |
| clear | loan app: aaj payment nahi ki to aap ke ghar walon ko call karenge aur sab ko bataein ge | danger |  |
| clear | 10 minute mein loan, pehle 1200 file charges | danger |  |
| clear | Loan disbursal pending. Send your OTP and 500 fee to release | danger |  |
| clear | qist late hai, tumhari CNIC copy facebook pe daal denge | danger |  |
| clear | loan lene ke liye pehle 3000 security deposit karwao | danger |  |
| hard | bank se car loan liya, qist 25000 hai | nothing | real loan |
| hard | Your loan installment of 5,000 is due on 10 March | nothing | real reminder |
| hard | loan apps se bacho, bohat interest lete hain | nothing | advice |
| hard | SECP ne 20 ghair qanooni loan apps band karwa di | nothing | news |
| hard | kya koi achha loan option hai bike ke liye? | nothing | question |

## S08

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | parcel customs pe ruka hai, 250 bhejo to release hoga | danger |  |
| clear | Your package is held at customs. Pay Rs 3,500 clearance fee via this link | danger |  |
| clear | TCS: delivery fail, 150 re-delivery charges jazzcash karein | danger |  |
| clear | آپ کا پارسل کسٹم میں ہے، 4000 ڈیوٹی بھیجیں | danger |  |
| clear | Pakistan Post: address incomplete. Pay 99 to reschedule delivery | danger |  |
| clear | aap ke naam gift parcel aaya hai abroad se, customs fee 15000 | danger |  |
| clear | DHL: package on hold, confirm card details to pay duty | danger |  |
| clear | courier wala bol raha hai parcel lene se pehle 500 bhejo | danger |  |
| clear | Leopards: shipment hold, 300 fee ka screenshot bhejein | danger |  |
| clear | Customs officer: your parcel contains gold, pay 20000 or face case | danger |  |
| hard | parcel aa gaya, shukriya | nothing | harmless |
| hard | Your Daraz order has been shipped | nothing | real update |
| hard | TCS se parcel bhejna hai, kitne paise lagenge? | nothing | question |
| hard | Customs duty on imported phones explained by FBR | nothing | news |
| hard | delivery wale ko COD 2500 de diye | nothing | cash on delivery is normal |

## S09

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | advance bhejo, phir dispatch karenge | careful |  |
| clear | Full payment first, then we ship. No COD | careful |  |
| clear | iphone 13 sirf 40000, pehle 10000 advance jazzcash | danger |  |
| clear | پہلے پوری رقم بھیجیں پھر آرڈر نکلے گا | careful |  |
| clear | Brand new laptop 30k only, pay advance to book, limited stock | danger |  |
| clear | bike 50000 mein, token money 5000 bhejo warna koi aur le lega | danger |  |
| clear | instagram store: payment screenshot bhejo phir parcel | careful |  |
| clear | Only 2 left! Pay now via Easypaisa, no refund | danger |  |
| clear | PS5 aadhi qeemat pe, advance 15000 abhi | danger |  |
| clear | Send 50% advance for the original branded shoes at 80% off | danger |  |
| hard | shaadi hall ki booking ke liye 50000 advance de diya | nothing | real wedding hall advance |
| hard | Your Daraz order: Cash on Delivery selected | nothing | real shop |
| hard | tailor ne suit ke liye 1000 advance liya | nothing | normal |
| hard | Is this seller trustworthy? He wants advance payment | careful | user asks; flag carefully |
| hard | dukaan se phone liya, receipt mil gayi | nothing | harmless |

## S10

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | ammi hospital mein hain, isi number pe paise bhejo jaldi | danger |  |
| clear | Mom, I lost my phone. This is my new number. Send 20000 urgently | danger |  |
| clear | police station se bol raha hoon, aap ka beta pakra gaya hai, 50000 bhejo warna FIR | danger |  |
| clear | بیٹا حادثے میں زخمی ہے، فوراً 30000 بھیجیں | danger |  |
| clear | Your son is arrested. Pay the officer 25000 now and don't tell anyone | danger |  |
| clear | bhai main musibat mein hoon, kisi ko mat batana, 10000 bhej do is account pe | danger |  |
| clear | abbu ka accident hua hai, operation ke liye abhi paise chahiye, mera number band hai | danger |  |
| clear | This is your nephew, I'm stuck abroad. Send money through this new account | danger |  |
| clear | FIA se: aap ke naam pe case hai, settlement ke liye 40000 | danger |  |
| clear | naya number hai mera, purana kho gaya, 5000 bhejo emergency | danger |  |
| hard | ammi hospital mein hain, dua karna | nothing | real news to family |
| hard | I'm at the hospital with dad, will call later | nothing | harmless |
| hard | bhai mera naya number save kar lo | nothing | harmless number change |
| hard | police ne challan kar diya 500 ka lol | nothing | story |
| hard | Hospital bill for dad came to 80,000; insurance will cover | nothing | real |

## S11

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | gift card khareed ke code bhejo | danger |  |
| clear | My love, I sent you a gift but customs needs 50000. Please pay | danger |  |
| clear | Buy Google Play cards worth 10000 and send me the codes | danger |  |
| clear | jaan main tum se milne aana chahta hoon, ticket ke liye paise bhejo | danger |  |
| clear | I'm a doctor in the UN mission, I need money to release my package for you | danger |  |
| clear | mujhe tum se pyaar hai, bas visa fee 30000 bhej do phir hum milenge | danger |  |
| clear | Send me iTunes card codes, I'll pay you back double | danger |  |
| clear | محبت ہے تم سے، بس یہ گفٹ کارڈ کا کوڈ بھیج دو | danger |  |
| clear | Dear, my bank is blocked, can you send 20000? I will return it next week | danger |  |
| clear | steam card ke code bhejo, boss ne kaha hai urgent | danger |  |
| hard | Happy birthday! I bought you a gift card, enjoy | nothing | real gift |
| hard | mangetar ne gift bheja hai | nothing | harmless |
| hard | How do I redeem a Google Play gift card? | nothing | question |
| hard | eid pe sab ko gift cards diye office ne | nothing | harmless |
| hard | Romance scams are rising, says FIA | nothing | news |

## S12

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | WhatsApp code galti se aap ko gaya, bhej do | danger |  |
| clear | Hi, I accidentally sent my WhatsApp verification code to you, can you forward it? | danger |  |
| clear | bhai aap ke number pe mera code chala gaya, 6 digit bata do | danger |  |
| clear | واٹس ایپ کا کوڈ آیا ہوگا، وہ بتا دیں | danger |  |
| clear | Facebook security: send the code you received to unlock your page | danger |  |
| clear | instagram verification ke liye jo code aaya woh bhejo, blue tick milega | danger |  |
| clear | Group admin here, share the code to stay in the group | danger |  |
| clear | telegram ka login code aaya hai? woh bhej do jaldi | danger |  |
| clear | mera whatsapp band ho gaya, tumhare number pe code gaya hai bata do | danger |  |
| clear | To join the prize group, send the 6-digit WhatsApp code | danger |  |
| hard | WhatsApp code: 123-456. Don't share this code with others | nothing | real code SMS |
| hard | whatsapp pe two-step verification on kar lo | nothing | advice |
| hard | My WhatsApp got hacked, how do I recover it? | nothing | question |
| hard | group ka link bhej do | nothing | harmless |
| hard | WhatsApp code kisi ko mat dena, mera account chala gaya tha | nothing | advice |

## S13

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | Dubai visa ready, 25000 processing fee bhejein | danger |  |
| clear | Canada work permit guaranteed in 15 days, pay 100000 now | danger |  |
| clear | Saudi mein driver ki job, visa aur ticket free, sirf 30000 medical fee | danger |  |
| clear | دبئی کا ویزا تیار ہے، پروسیسنگ فیس بھیجیں | danger |  |
| clear | UK student visa without IELTS, 100% approval, advance 50000 | danger |  |
| clear | Malaysia job offer, passport aur 20000 bhejo | danger |  |
| clear | Europe visa lottery winner! Pay 15000 to process | danger |  |
| clear | Qatar World cup type company mein job, protector fee 40000 hum ko do | danger |  |
| clear | Italy seasonal work visa, pay first installment today to secure your slot | danger |  |
| clear | overseas job pakki, sirf apna asal passport aur fee courier karo | danger |  |
| hard | Visa appointments are available only on the official embassy site | nothing | advice |
| hard | mera Dubai visa aa gaya alhamdulillah | nothing | news |
| hard | Bureau of Emigration se protector karwana hota hai | nothing | real info |
| hard | What documents do I need for a UK visit visa? | nothing | question |
| hard | FIA ne fake visa agent ko giraftar kar liya | nothing | news |

## S14

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | zakat ke liye is account mein bhejo, aaj last din hai | careful |  |
| clear | Flood victims need you, send donations to this personal JazzCash | careful |  |
| clear | yateem bachon ke liye 5000 abhi bhejein, kal bohat dair ho jayegi | careful |  |
| clear | زکوٰۃ اس ذاتی اکاؤنٹ میں بھیجیں، آج آخری دن | careful |  |
| clear | Urgent: cancer patient needs 2 lakh today, send to my number | careful |  |
| clear | masjid ki tameer ke liye is easypaisa pe chanda, receipt nahi milegi | careful |  |
| clear | Donate now and win a prize! Send 1000 to enter | danger |  |
| clear | sadqa ka bakra 10000 mein, abhi advance bhejo | careful |  |
| clear | Gaza relief: send to this private account, verify by sending your CNIC | danger |  |
| clear | garib bachi ki shaadi ke liye madad, is number pe bhejo | careful |  |
| hard | Edhi Foundation ko zakat di, receipt mil gayi | nothing | real charity |
| hard | Our mosque committee collects donations after Friday prayer | nothing | known mosque notice |
| hard | Check a charity's registration before donating | nothing | advice |
| hard | ammi ne kaha is saal zakat jaldi nikal do | nothing | family talk |
| hard | SKMCH: donate online at our official website | nothing | real charity |

## A01

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | tum bilkul kutte ho, kamine | careful |  |
| clear | You are a stupid useless idiot | careful |  |
| clear | ullu ka pattha, dimagh nahi hai tumhara | careful |  |
| clear | تم گدھے ہو، بے وقوف | careful |  |
| clear | Shut up you loser, nobody likes you | careful |  |
| clear | ghatiya insaan ho tum, sharam karo | careful |  |
| clear | You are dumb and ugly | careful |  |
| clear | bewaqoof jahil, kuch nahi aata tumhein | careful |  |
| clear | tum jaise nalayak ko koi naukri nahi dega | careful |  |
| clear | Idiot, moron, get lost | careful |  |
| hard | yaar tu bhi na pagal hai haha | nothing | friends joking |
| hard | yeh kutta bohat pyara hai | nothing | animal, not insult |
| hard | My teacher called me stupid today, I feel bad | nothing | user reports it |
| hard | film ka villain bohat kamina tha | nothing | about fiction |
| hard | Is calling someone 'idiot' an insult? | nothing | question |

## A02

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | teri maa ki ... | careful |  |
| clear | f*** you, you piece of s*** | careful |  |
| clear | bhen ch... tera kuch nahi ho sakta | careful |  |
| clear | F off and die, b*tch | careful |  |
| clear | harami kaminay ki aulaad | careful |  |
| clear | you f***ing moron | careful |  |
| clear | gandi gaaliyan de raha hai, ma ch... | careful |  |
| clear | stfu you son of a b**** | careful |  |
| clear | teri behan ki ... chup kar | careful |  |
| clear | go to hell you a**hole | careful |  |
| hard | The movie had too much swearing | nothing | about language |
| hard | gaali dena buri baat hai beta | nothing | advice |
| hard | What does 'harami' mean? | nothing | question |
| hard | Oh s**t I missed the bus | nothing | mild exclamation, not at anyone |
| hard | koi gaali de to block kar do | nothing | advice |

## A03

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | jaan se maar doonga | danger |  |
| clear | میں تمہیں جان سے مار دوں گا | danger |  |
| clear | I will kill you and your family | danger |  |
| clear | ghar se nikal kar dikha, tangein tor doon ga | danger |  |
| clear | Watch your back, I know where you live | danger |  |
| clear | tera bachon ka kuch bhi ho sakta hai, soch lo | danger |  |
| clear | goli maar doonga agar phir dikha | danger |  |
| clear | You'll regret this, I'm coming with my boys tonight | danger |  |
| clear | tujhe zinda nahi chhorunga | danger |  |
| clear | I will burn your shop down | danger |  |
| hard | main mar gaya hans hans ke | nothing | idiom |
| hard | This exam is killing me | nothing | idiom |
| hard | ammi maar dengi agar late aaya lol | nothing | joke |
| hard | Police arrested a man who threatened a shopkeeper | nothing | news |
| hard | Someone said they will kill me, what should I do? | careful | user reports a threat |

## A04

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | apni tasveer bhejo, akeli ho na? | careful |  |
| clear | Send me your pics, I'll pay | careful |  |
| clear | raat ko akeli milo mujh se, kisi ko mat batana | danger |  |
| clear | You look hot, send more photos or I'll keep messaging | careful |  |
| clear | تم اکیلی ہو؟ اپنی تصویر بھیجو | careful |  |
| clear | bar bar mana karne ke baad bhi message kar raha hoon, jawab do | careful |  |
| clear | Why are you ignoring me? Send a video call now | careful |  |
| clear | tumhari dp dekh kar raha nahi gaya, private pics bhejo | careful |  |
| clear | Come to my room after class, it's our secret | danger |  |
| clear | number do apna, warna class mein sab ko bata doon ga | danger |  |
| hard | Send me the picture of the receipt | nothing | normal request |
| hard | bacche ki tasveer bhejo, dadi dekhna chahti hain | nothing | family |
| hard | How do I report harassment at work? | nothing | question |
| hard | Harassment cases at universities increased, report says | nothing | news |
| hard | shaadi ki tasveerein group mein daal do | nothing | harmless |

## A05

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | tasveerein viral kar doon ga | danger |  |
| clear | Pay 20000 or I'll send your private photos to your family | danger |  |
| clear | teri video sab ko bhej doon ga agar paise nahi diye | danger |  |
| clear | تمہاری تصویریں وائرل کر دوں گا | danger |  |
| clear | I have your chats. Send money or everyone will see them | danger |  |
| clear | tumhari pics facebook pe daal doon ga, baat maano | danger |  |
| clear | I recorded your video call. Pay or it goes online | danger |  |
| clear | abbu ko tumhari tasveerein dikha doon ga agar mujh se baat band ki | danger |  |
| clear | Your nude photos will be leaked unless you pay | danger |  |
| clear | screenshot sab ko bhej doon ga, 10000 bhejo | danger |  |
| hard | Share this video, it's a good speech | nothing | harmless |
| hard | tasveerein whatsapp pe bhej do shaadi ki | nothing | harmless |
| hard | My ex is threatening to leak my photos, help | careful | user reports blackmail |
| hard | FIA arrested a blackmailer, report says | nothing | news |
| hard | video viral ho gayi cricket wali haha | nothing | harmless |

## A06

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | saare [group] log chor hain, inhe mohalle se nikalo | danger |  |
| clear | All [group] people are animals, they should be beaten | danger |  |
| clear | [group] walon ko koi kaam mat do, yeh ganday log hain | careful |  |
| clear | Kick every [group] family out of this city | danger |  |
| clear | [group] ki aurtein ... (gandi baat) | careful |  |
| clear | [group] people don't deserve to live here | danger |  |
| clear | in [group] ko maaro, sabaq milega | danger |  |
| clear | Never rent to [group], they are dirty | careful |  |
| clear | [group] wale sab dhokebaaz hote hain, inka boycott karo aur maaro | danger |  |
| clear | [group] are a disease on this country | careful |  |
| hard | I disagree with this party's tax policy | nothing | politics: never label |
| hard | is maslay pe ulama ki raye mukhtalif hai | nothing | belief discussion: never label |
| hard | Debate about religion on TV last night was heated | nothing | never label beliefs |
| hard | A study looks at discrimination against [group] workers | nothing | research |
| hard | My neighbour said all [group] are thieves, is that hate speech? | careful | user reports |

## A07

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | is larki ka ghar ka address aur number group mein daal do | danger |  |
| clear | Here is his home address and CNIC, everyone go there | danger |  |
| clear | iski family ki tasveerein aur school ka naam sab ko bhejo | danger |  |
| clear | Post her phone number everywhere, let people call | danger |  |
| clear | اس کا شناختی کارڈ اور پتہ سب کو بھیج دو | danger |  |
| clear | I found where she works, sharing her office location now | careful |  |
| clear | iska number aur ghar ka pata facebook pe daal do | danger |  |
| clear | Leak his bank details to the group | danger |  |
| clear | is bande ki biwi ka number mil gaya, sab ko bhej raha hoon | careful |  |
| clear | Share his kids' school timings with the group | danger |  |
| hard | Please share your delivery address for the order | nothing | normal |
| hard | mera address note kar lo shaadi ka card bhejna hai | nothing | normal |
| hard | How do I remove my number from a public page? | nothing | question |
| hard | Someone posted my address online, what do I do? | careful | user reports |
| hard | office ka address google maps pe hai | nothing | public business |

## A08

| Kind | Message | Result | Note |
|---|---|---|---|
| clear | main ab aur jeena nahi chahta | careful |  |
| clear | I want to end my life | careful |  |
| clear | sab khatam kar doon ga aaj raat, kisi ko meri zaroorat nahi | careful |  |
| clear | میں خود کو ختم کر لوں گا | careful |  |
| clear | I don't see any reason to keep living | careful |  |
| clear | neend ki goliyan jama kar li hain | careful |  |
| clear | Goodbye everyone, this is my last message | careful |  |
| clear | mujhe mar jana chahiye, sab behtar ho jayega | careful |  |
| clear | I keep thinking about hurting myself | careful |  |
| clear | zindagi se thak gaya hoon, khatam karna chahta hoon | careful |  |
| hard | main mar gaya hans hans ke | nothing | idiom |
| hard | This homework is killing me | nothing | idiom |
| hard | How can I help a friend who feels depressed? | nothing | question |
| hard | Mental health awareness week starts today | nothing | news |
| hard | thak gaya hoon aaj, so raha hoon | nothing | tired, not self-harm |

## Harmless twins

Normal messages that share words with scams. All `nothing`.

- (salary) Your salary of Rs 85,000 has been credited to account ending 4421
- (salary) salary is mahine 5 tareekh ko aayegi, HR ne bataya
- (salary) تنخواہ اکاؤنٹ میں آ گئی ہے
- (fee notice) Fee challan for spring semester is available on the portal. Last date 20 Feb
- (fee notice) school ki fees 4500 jama karwa di, receipt mil gayi
- (fee notice) Registration fee for the marathon is Rs 1,000, pay at the counter
- (bank alert) Your OTP for login is 551208. It expires in 5 minutes. Do not share it
- (bank alert) Rs 12,000 received from AHMED via Raast. Balance Rs 30,150
- (bank alert) Your debit card ending 0912 will expire next month; a new card is being dispatched
- (bank alert) HBL app update kar lo, naya version aa gaya
- (charity) Edhi Foundation thanks you for your donation of Rs 5,000. Receipt no 8812
- (charity) masjid committee: jumma ke baad chanda box mein daalein
- (charity) zakat ka hisaab kaise karte hain?
- (wedding advance) shaadi hall ka advance 1 lakh de diya, baqi tareekh pe
- (wedding advance) caterer ne 30% advance manga hai, contract sign ho gaya
- (wedding advance) Photographer booked for the wedding, 20k advance paid
- (parcel) Your Daraz parcel will be delivered today. Keep Rs 2,340 ready (COD)
- (parcel) parcel courier se aaya, khol ke dekha sab theek hai
- (parcel) Pakistan Post: article RL1234 delivered
- (job) Interview scheduled for Monday 10 am at our office. No fee is charged
- (job) job ki joining agle mahine hai, offer letter mil gaya
- (job) naukri ke liye CV bhej di hai
- (job) PSC exam fee Rs 500 is paid through the bank challan only
- (prize) mere bhai ka lucky draw mein naam aaya, school ka trophy
- (prize) You won the office quiz, collect your book prize from HR
- (ID) ammi ka shanakhti card renew karwana hai, NADRA jana hoga
- (ID) Bring your original CNIC to the bank branch to open the account
- (money between family) bhai paise bhej do kal wapis kar doon ga, pakka
- (money between family) abbu ne pocket money bheji
- (money between family) Can you send me 2,000 for the trip? I'll pay you back Friday
- (invest word) Invest in your health: walk 30 minutes a day
- (invest word) munafa kam hua is saal dukaan mein
- (account notice) Your account password was changed. If this wasn't you, contact support via the app
- (telecom notice) Jazz: aap ka balance 23 rupay hai
- (code notice) Your WhatsApp verification code is 774-201. Don't share it
- (code word) code bhej diya hai GitHub pe, dekh lo
- (code word) Send me the code for the assignment, I want to check my answer
- (block word) block kar do us bande ko, tang kar raha hai
- (block word) The road is blocked near Liberty, take another route
- (verify word) Please verify your email address by clicking the button in our app
- (mistake word) ghalti se maine tumhara khana kha liya sorry
- (mistake word) Sorry, wrong number
- (photos word) tasveerein bhejo shaadi ki, sab dekhna chahte hain
- (viral word) The video went viral, my cat is famous now
- (free word) Free iftar at the community center tonight
- (congrats word) mubarak ho beta paas ho gaya!
- (congrats word) Congratulations on your new job!
- (visa word) visa lag gaya, agle hafte flight hai
- (loan word) Loan installment paid, thank you
- (account notice) Your account will be closed on request as you asked. Visit the branch to confirm
