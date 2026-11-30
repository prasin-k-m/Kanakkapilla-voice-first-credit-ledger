# Test scenarios (type them in the text box first, then say them)
Reset old demo data first: stop the app, delete `data/kanakkapilla.db`, start again (loads the new item list).

## 1. Five items, one sentence
അർജുൻ ഒരു കിലോ ആപ്പിൾ 40 രണ്ട് കിലോ സവാള 60 അഞ്ഞൂറ് ഗ്രാം തക്കാളി 25 ഒരു ലിറ്റർ പാൽ 54 രണ്ട് പാക്കറ്റ് മുറുക്ക്
Expect: 5 lines, total ₹239 (മുറുക്ക് ₹60 comes from the price list).

## 2. Twenty items, four phrases (say about 5 items at a time; long sentences hurt accuracy)
1. ഒരു കിലോ ആപ്പിൾ 40 ഒരു കിലോ ഓറഞ്ച് 30 ഒരു കിലോ വാഴപ്പഴം 60 രണ്ട് കിലോ അരി 110 ഒരു കിലോ പഞ്ചസാര 45
2. രണ്ട് കിലോ സവാള 60 അഞ്ഞൂറ് ഗ്രാം ചെറിയ ഉള്ളി 70 ഒരു കിലോ തക്കാളി 40 ഒരു കിലോ ഉരുളക്കിഴങ്ങ് 35 ഒരു കിലോ കാരറ്റ് 50
3. ഒരു ലിറ്റർ പാൽ 54 ഒരു ലിറ്റർ വെളിച്ചെണ്ണ 220 ഒരു കിലോ പരിപ്പ് 120 ഒരു കിലോ ഗോതമ്പ് 55 ഇരുന്നൂറ് ഗ്രാം മുളക് 40
4. ഒരു കിലോ ചേന 60 ഇരുന്നൂറ് ഗ്രാം ചായപ്പൊടി 90 ആറ് മുട്ട 42 രണ്ട് പാക്കറ്റ് മുറുക്ക് രണ്ട് ബിസ്കറ്റ്
Start phrase 1 with a customer name. Expect: 20 lines, no missing amounts.

## 3. Build up and correct (the Arjun example), one phrase at a time
1. അർജുൻ ഒരു കിലോ ആപ്പിൾ വാങ്ങി   -> apple 1 kg, amount missing (warning)
2. 40 രൂപ                          -> apple ₹40
3. രണ്ട് കിലോ സവാള 60              -> second line
4. ആപ്പിൾ ഒന്നല്ല രണ്ടാണ്            -> apple 2 kg, ₹80 (same rate)
5. ആപ്പിൾ 90 രൂപ ആക്കൂ              -> apple ₹90
6. ആപ്പിൾ വേണ്ട                     -> apple removed
7. ശരി                              -> bill saved

## 4. Month end
Rahul (demo data) has entries on 13 Nov and 29 Nov. Open the Ledger, pick the month, record a payment, then Dashboard -> Excel.

## 5. Things that should fail politely
A misspelt name (രാഹുലെ) -> "did you mean"; a sentence with no item or number -> "മനസ്സിലായില്ല"; an item with no price -> the warning, Save stays disabled.

## 6. Ask questions (💬 round button, bottom-right; the main box also answers them)
Demo data has Rahul on 13 Nov and 29 Nov, Suresh on 20 Nov. Try:
ഇന്ന് ആരൊക്കെ വന്നു സാധനം വാങ്ങി? · ഈ മാസം ഏറ്റവും കൂടുതൽ വിൽക്കുന്ന സാധനം ഏതാണ്? · കഴിഞ്ഞ മാസം ആരൊക്കെ വന്നു? · ആരൊക്കെ ഉള്ളി വാങ്ങി? · രാഹുൽ ഈ മാസം എത്ര രൂപയ്ക്ക് വാങ്ങി? · ആരൊക്കെ ബാക്കി തരാനുണ്ട്?
(The demo "today" answer only shows Rahul if your computer date is 29 Nov. On other days, add a bill first, then ask.)
