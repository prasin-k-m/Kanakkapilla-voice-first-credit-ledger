# Kanakkapilla (കണക്കപ്പിള്ള)

**A voice-first credit ledger ("pattu") for small Kerala shops.** Speak in Malayalam mixed with English, and the bill builds itself.

Built for the Scaler x Wispr hackathon, *Build voice-first tools for India*.

- Demo video (3 min): https://youtu.be/zkfZCgh18CY
- Pitch deck (PDF): https://github.com/prasin-k-m/Kanakkapilla-voice-first-credit-ledger/blob/main/docs/Kanakkapilla_Pitch_Deck.pdf

## The problem

Small vegetable, grocery and tea shops in Kerala sell on credit and write it in a notebook (the *pattu*). Writing while serving customers is slow. Month-end arguments about "what was bought, and when" are painful, and the notebook is not proof.

## What it does

- **Speak a bill:** "അർജുൻ ഒരു കിലോ ആപ്പിൾ 40 രണ്ട് കിലോ സവാള 60" becomes customer + item lines + total.
- **Fix it by voice:** "ആപ്പിൾ ഒന്നല്ല രണ്ടാണ്" (apple is two, not one), "ആപ്പിൾ വേണ്ട" (remove apple), "500 രൂപ തന്നു" (customer paid 500, shows change to return), "ശരി" (save).
- **Proof for disputes:** every bill keeps the exact words spoken and the time. If a recording was made, its SHA-256 fingerprint is stored. Entries are append-only (never edited or deleted).
- **Customer history by date**, with month-end payments.
- **Ask your shop:** "ഇന്ന് ആരൊക്കെ വന്നു?", "ടോപ് കസ്റ്റമർ ആരാണ്?", "ആരൊക്കെ ബാക്കി തരാനുണ്ട്?" Answers come from fixed database queries, so there is no AI guessing and no made-up numbers.
- **Dashboard and Excel export** for the accountant.

## Run it (one command, no API keys)

Needs Docker Desktop.

```
docker compose up --build
```

Then open http://localhost:8501. The first build takes a few minutes. Demo data (Rahul, Suresh) is loaded automatically.

Without Docker: `pip install -r requirements.txt` then `streamlit run app.py`.

## Voice input

- **Wispr Flow (main path):** click the text box, hold the Wispr Flow key, speak Malayalam, press Enter. Wispr Flow is a separate dictation app and needs internet.
- **Typing works the same.** Anyone can try the app without Wispr Flow.
- **Optional recorder:** "Record instead" uses local Whisper (faster-whisper). It is free and needs no key. The model downloads the first time it is used. If it is unavailable, the app shows a message and you can type instead.

## Try it in 2 minutes

1. Say or type: `അർജുൻ ഒരു കിലോ ആപ്പിൾ 40 രണ്ട് കിലോ സവാള 60 അഞ്ഞൂറ് ഗ്രാം തക്കാളി 25`
2. Then: `ആപ്പിൾ ഒന്നല്ല രണ്ടാണ്` (apple becomes 2 kg, ₹80)
3. Then: `500 രൂപ തന്നു` (shows the change to give back), then `ശരി` (saves)
4. Open **📒 കണക്ക്** to see the bill, transcript and time. Open **📊 Dashboard** to download Excel.
5. Ask: `ഇന്ന് ആരൊക്കെ വന്നു?`

More scenarios are in [TEST_SCENARIOS.md](TEST_SCENARIOS.md).

## How it works

| File | Job |
|---|---|
| `app.py` | Streamlit screens: live bill, ledger, dashboard, item list |
| `kparser.py` | Turns a sentence into customer + items; handles voice corrections; runs Whisper |
| `ask.py` | Rule-based answers about the shop's data |
| `store.py` | SQLite storage (customers, items, entries, lines) |
| `test_parser.py` | Tests for the parser, the live bill, questions and cash handling |

Parser rules:
- A number **before** an item is its quantity. A number **after** it is the line total.
- A bare quantity uses the item's default unit (onion is in grams, so "200 ഉള്ളി 40" means 200 g for ₹40). "കിലോ" converts to grams.
- Item aliases (വലിയ ഉള്ളി, സവാള, onion) map to one item. ചെറിയ ഉള്ളി (shallots) is separate.
- Packaged goods can have a fixed price. Vegetables never do.
- Malayalam number words (ഇരുന്നൂറ്, അര, ഒന്നര) and Malayalam digits are understood.

## Tests

```
python test_parser.py
```

## Honest limits

- Speech accuracy depends on Wispr Flow or Whisper, and Malayalam names can be misheard. The app shows the heard text and lets you correct it by voice or by hand.
- The parser is rule-based. It covers the patterns above and will say "മനസ്സിലായില്ല" (not understood) for others.
- Single shop, single device, no login. Data is a local SQLite file in `data/`.

## Tech

Python 3.11, Streamlit, SQLite, pandas, openpyxl, faster-whisper. No paid services, no API keys.
