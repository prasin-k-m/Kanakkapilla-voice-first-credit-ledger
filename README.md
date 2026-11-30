# Kanakkapilla (കണക്കപ്പിള്ള)
Voice-first credit ledger for small shops in Kerala. Speak (Wispr Flow dictation into the text box), the app builds the bill, fixes it by voice, keeps the record for disputes, answers questions about the shop, and exports to Excel.

    docker compose up        # then open http://localhost:8501

No API keys needed. Tests: `python test_parser.py`. Voice input: Wispr Flow (needs internet); typing and an optional local Whisper recorder also work.
