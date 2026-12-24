// Check page. User text is only ever set with textContent (never innerHTML).
"use strict";
const UI = {
  en: {heading:"Check a message before you reply", placeholder:"Paste the message here", paste:"Paste", check:"Check",
       privacy:"We do not save your message.", todo:"What to do now", why:"Why", paid:"I already paid or shared a code",
       wrong:"This looks wrong", consent:"Also save my message for 90 days so people can improve the checker.", send:"Send",
       details:"Details", report:"Cybercrime help: NCCIA 1799. In danger now: 15.", wait:"Checking…", slow:"Still checking. Reading the message for danger signs…",
       thanks:"Thank you. We will look at it.", fail:"We could not check this. Please try again. This is not a result."},
  roman: {heading:"Jawab dene se pehle message check karein", placeholder:"Message yahan paste karein", paste:"Paste", check:"Check karein",
       privacy:"Hum aap ka message save nahi karte.", todo:"Ab kya karein", why:"Kyun", paid:"Main paise de chuka/chuki ya code bata diya",
       wrong:"Yeh ghalat lag raha hai", consent:"Mera message 90 din ke liye save karein taake checker behtar ho.", send:"Bhejein",
       details:"Tafseel", report:"Cybercrime madad: NCCIA 1799. Abhi khatra: 15.", wait:"Check ho raha hai…", slow:"Abhi check ho raha hai…",
       thanks:"Shukriya. Hum dekhein ge.", fail:"Hum isay check nahi kar sakay. Dobara koshish karein. Yeh koi natija nahi."},
  ur: {heading:"جواب دینے سے پہلے پیغام جانچیں", placeholder:"پیغام یہاں لگائیں", paste:"پیسٹ", check:"جانچیں",
       privacy:"ہم آپ کا پیغام محفوظ نہیں کرتے۔", todo:"اب کیا کریں", why:"کیوں", paid:"میں پیسے دے چکا/چکی یا کوڈ بتا دیا",
       wrong:"یہ غلط لگ رہا ہے", consent:"میرا پیغام 90 دن کے لیے محفوظ کریں تاکہ جانچ بہتر ہو۔", send:"بھیجیں",
       details:"تفصیل", report:"سائبر کرائم مدد: این سی سی آئی اے 1799۔ ابھی خطرہ: 15۔", wait:"جانچ ہو رہی ہے…", slow:"ابھی جانچ ہو رہی ہے…",
       thanks:"شکریہ۔ ہم دیکھیں گے۔", fail:"ہم اسے جانچ نہیں سکے۔ دوبارہ کوشش کریں۔ یہ کوئی نتیجہ نہیں۔"}
};
let lang = "en", last = null, lastText = "";
const $ = (id) => document.getElementById(id);

function setLang(l) {
  lang = l;
  document.documentElement.lang = l === "ur" ? "ur" : "en";
  document.documentElement.dir = l === "ur" ? "rtl" : "ltr";
  document.querySelectorAll("[data-lang]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.lang === l)));
  document.querySelectorAll("[data-t]").forEach(el => { el.textContent = UI[l][el.dataset.t]; });
  $("text").placeholder = UI[l].placeholder;
  if (last) render(last);
}

function list(el, items) {
  el.replaceChildren(...items.map(t => { const li = document.createElement("li"); li.textContent = t; return li; }));
}

function marked(text, spans) {
  // spans are Unicode code point offsets; Array.from splits by code point.
  const cps = Array.from(text), out = [];
  const sorted = spans.slice().sort((a, b) => a[0] - b[0]);
  let pos = 0;
  for (const [s, e] of sorted) {
    if (s < pos) continue;
    out.push(document.createTextNode(cps.slice(pos, s).join("")));
    const m = document.createElement("mark"); m.textContent = cps.slice(s, e).join(""); out.push(m);
    pos = e;
  }
  out.push(document.createTextNode(cps.slice(pos).join("")));
  return out;
}

function render(d) {
  $("result").hidden = false;
  $("card").className = "card " + d.result;
  $("title").textContent = d.title;
  $("note").textContent = d.note || "";
  list($("todo"), d.what_to_do || []);
  const why = d.why || [];
  $("whybox").hidden = why.length === 0;
  list($("why"), why.map(w => w.text));
  $("marked").replaceChildren(...marked(lastText, why.flatMap(w => w.spans)));
  list($("selfchecks"), d.self_checks || []);
  $("paid").hidden = !d.already_paid;
  list($("paidsteps"), d.already_paid || []);
  $("details").textContent = (d.labels || []).map(l => l.code).join(", ") + " · " + Object.values(d.versions || {}).join(" · ");
}

async function check(ev) {
  ev.preventDefault();
  lastText = $("text").value;
  $("status").textContent = "";
  const t1 = setTimeout(() => { $("status").textContent = UI[lang].wait; }, 300);
  const t2 = setTimeout(() => { $("status").textContent = UI[lang].slow; }, 3000);
  try {
    const r = await fetch("/v1/check", {method: "POST", headers: {"Content-Type": "application/json"},
                                         body: JSON.stringify({text: lastText, lang})});
    const d = await r.json();
    if (!r.ok) throw new Error(d.message || "error");
    last = d; render(d);
  } catch (e) {
    last = null;
    render({result: "cannot", title: UI[lang].fail, what_to_do: [], why: []});
  } finally { clearTimeout(t1); clearTimeout(t2); $("status").textContent = ""; }
}

async function sendWrong() {
  if (!last) return;
  const consent = $("consent").checked;
  await fetch("/v1/feedback", {method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({check_id: last.check_id, shown_result: last.result, verdict: "looks_wrong",
                          consent_to_store_text: consent, text: consent ? lastText : null})}).catch(() => {});
  $("wrongbox").hidden = true; $("thanks").textContent = UI[lang].thanks;
}

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-lang]").forEach(b => b.addEventListener("click", () => setLang(b.dataset.lang)));
  $("form").addEventListener("submit", check);
  $("paste").addEventListener("click", async () => { try { $("text").value = await navigator.clipboard.readText(); } catch (e) { $("text").focus(); } });
  $("paid").addEventListener("click", () => { $("paidsteps").hidden = !$("paidsteps").hidden; });
  $("wrong").addEventListener("click", () => { $("wrongbox").hidden = false; });
  $("sendwrong").addEventListener("click", sendWrong);
});
