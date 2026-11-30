# Run: python test_parser.py
from kparser import parse
I = [('ഉള്ളി', 'വലിയ ഉള്ളി,onion', 'g', None), ('ചെറിയ ഉള്ളി', 'shallot', 'g', None), ('തക്കാളി', 'tomato', 'g', None), ('മുറുക്ക്', 'murukku', 'pkt', 30.0)]
C = ['രാഹുൽ', 'സുരേഷ്']
L = lambda item, q, u, a: {'item': item, 'qty': q, 'unit': u, 'amount': a}
p = parse('രാഹുൽ 200 ഉള്ളി 40', I, C)
assert p['customer'] == 'രാഹുൽ' and p['lines'] == [L('ഉള്ളി', 200, 'g', 40)], p
assert parse('രാഹുലിന് 200 വലിയ ഉള്ളി 40', I, C)['lines'] == [L('ഉള്ളി', 200, 'g', 40)]      # same item, different words
assert parse('രാഹുൽ 200 ചെറിയ ഉള്ളി 60', I, C)['lines'] == [L('ചെറിയ ഉള്ളി', 200, 'g', 60)]  # different item
p = parse('രാഹുലിന് 200 വലിയ ഉള്ളി 40 2 കിലോ തക്കാളി 80 ഒരു മുറുക്ക്', I, C)
assert p['lines'] == [L('ഉള്ളി', 200, 'g', 40), L('തക്കാളി', 2000, 'g', 80), L('മുറുക്ക്', 1, 'pkt', 30)], p
assert parse('രാഹുൽ 500 രൂപ തന്നു', I, C)['intent'] == 'payment'
assert parse('രാഹുലിന് എത്ര ബാക്കി', I, C)['intent'] == 'balance'
assert parse('ബാക്കിയുള്ളവരുടെ ലിസ്റ്റ് പറ', I, C)['intent'] == 'owed'
assert parse('രാഹുൽ ഇരുന്നൂറ് ഉള്ളി നാല്പത്', I, C)['lines'] == [L('ഉള്ളി', 200, 'g', 40)]   # number words
print('all parser tests passed')

# ---- live bill: 5 items, 20 items, voice corrections ----
import os; import tempfile; os.environ['KP_DATA'] = tempfile.mkdtemp()
from store import SEED
from kparser import apply, missing
row = lambda l: (l['item'], l['qty'], l['unit'], l['amount'])
five = 'അർജുൻ ഒരു കിലോ ആപ്പിൾ 40 രണ്ട് കിലോ സവാള 60 അഞ്ഞൂറ് ഗ്രാം തക്കാളി 25 ഒരു ലിറ്റർ പാൽ 54 രണ്ട് പാക്കറ്റ് മുറുക്ക്'
p = parse(five, SEED, C)
assert [row(l) for l in p['lines']] == [('ആപ്പിൾ', 1000, 'g', 40), ('ഉള്ളി', 2000, 'g', 60), ('തക്കാളി', 500, 'g', 25), ('പാൽ', 1, 'l', 54), ('മുറുക്ക്', 2, 'pkt', 60)], p['lines']
assert p['heard'] == 'അർജുൻ'
batches = ['ഒരു കിലോ ആപ്പിൾ 40 ഒരു കിലോ ഓറഞ്ച് 30 ഒരു കിലോ വാഴപ്പഴം 60 രണ്ട് കിലോ അരി 110 ഒരു കിലോ പഞ്ചസാര 45',
           'രണ്ട് കിലോ സവാള 60 അഞ്ഞൂറ് ഗ്രാം ചെറിയ ഉള്ളി 70 ഒരു കിലോ തക്കാളി 40 ഒരു കിലോ ഉരുളക്കിഴങ്ങ് 35 ഒരു കിലോ കാരറ്റ് 50',
           'ഒരു ലിറ്റർ പാൽ 54 ഒരു ലിറ്റർ വെളിച്ചെണ്ണ 220 ഒരു കിലോ പരിപ്പ് 120 ഒരു കിലോ ഗോതമ്പ് 55 ഇരുന്നൂറ് ഗ്രാം മുളക് 40',
           'ഒരു കിലോ ചേന 60 ഇരുന്നൂറ് ഗ്രാം ചായപ്പൊടി 90 ആറ് മുട്ട 42 രണ്ട് പാക്കറ്റ് മുറുക്ക് രണ്ട് ബിസ്കറ്റ്']
L = []
for b in batches: L, _, c = apply(L, b, SEED, C); assert c == 'add'
assert len(L) == 20 and not any(missing(l['amount']) for l in L), [row(l) for l in L]
L, _, c = apply([], 'അർജുൻ ഒരു കിലോ ആപ്പിൾ വാങ്ങി', SEED, C)
assert c == 'add' and L[0]['qty'] == 1000 and L[0]['amount'] is None
L, _, c = apply(L, '40 രൂപ', SEED, C); assert c == 'edit' and L[0]['amount'] == 40
L, _, c = apply(L, 'രണ്ട് കിലോ സവാള 60', SEED, C); assert len(L) == 2
L, m, c = apply(L, 'ആപ്പിൾ ഒന്നല്ല രണ്ടാണ്', SEED, C); assert (L[0]['qty'], L[0]['amount']) == (2000, 80), L; print(m)
L, _, c = apply(L, 'ആപ്പിൾ വേണ്ട', SEED, C); assert [l['item'] for l in L] == ['ഉള്ളി']
assert apply(L, 'ശരി', SEED, C)[2] == 'finish'
print('live-bill tests passed')

# ---- questions about the shop's data (ask.py) ----
import ask, datetime as dt
import store; store.init()
I2 = store.items(); C3 = store.names()
d0 = dt.date(2026, 11, 29)
a = ask.answer('ഇന്ന് ആരൊക്കെ വന്ന് സാധനങ്ങൾ വാങ്ങി', I2, C3, today=d0)
assert list(a['table']['ആൾ']) == ['രാഹുൽ'], a
a = ask.answer('ഈ മാസം ഏറ്റവും കൂടുതൽ വിൽക്കുന്ന സാധനം ഏതാണ്', I2, C3, today=d0)
assert a['table'].iloc[0]['സാധനം'] == 'അരി', a
a = ask.answer('കഴിഞ്ഞ മാസം ആരൊക്കെ വന്നു', I2, C3, today=dt.date(2026, 12, 5))
assert len(a['table']) == 2, a
a = ask.answer('രാഹുൽ ഈ മാസം എത്ര രൂപയ്ക്ക് സാധനം വാങ്ങി', I2, C3, today=d0)
assert '95' in a['text'], a
a = ask.answer('ആരൊക്കെ ഉള്ളി വാങ്ങി', I2, C3, today=d0)
assert list(a['table']['ആൾ']) == ['രാഹുൽ'], a
assert ask.answer('രാഹുലിന് എത്ര ബാക്കി', I2, C3, today=d0) is None       # balance command handles it
assert ask.answer('രാഹുൽ 200 ഉള്ളി 40', I2, C3, today=d0) is None          # a bill phrase, not a question
print('question tests passed')

a = ask.answer_any('ആരൊക്കെ ബാക്കി തരാനുണ്ട്', I2, C3, today=d0); assert a['table'] is not None, a
a = ask.answer_any('രാഹുലിന് എത്ര ബാക്കി', I2, C3, today=d0); assert '95' in a['text'], a
a = ask.answer_any('hello', I2, C3, today=d0); assert 'മനസ്സിലായില്ല' in a['text']
print('chat answer tests passed')

# ---- half / quarter quantities, "kilo", top customer ----
from kparser import fmt_qty
row2 = lambda s: [(l['item'], l['qty'], l['unit'], l['amount']) for l in parse(s, SEED, C)['lines']]
for s_, want in [('ara kilo ari', 500), ('അര കിലോ അരി', 500), ('അരക്കിലോ അരി', 500), ('oru kilo ari 55', 1000), ('1 kilo ari 55', 1000),
                 ('ഒന്നര കിലോ സവാള 60', 1500), ('കാൽ കിലോ തക്കാളി 10', 250), ('കാൽക്കിലോ തക്കാളി 10', 250), ('രണ്ടര കിലോ അരി', 2500)]:
    r = row2(s_); assert len(r) == 1 and r[0][1] == want and r[0][2] == 'g', (s_, r)
assert fmt_qty(1000, 'g') == '1,000 ഗ്രാം (1 കിലോ)' and fmt_qty(500, 'g') == '500 ഗ്രാം'
for qq in ['who is the top performer', 'ടോപ് കസ്റ്റമർ ആരാണ്', 'ഏറ്റവും കൂടുതൽ വാങ്ങുന്നത് ആര്', 'top 3 customers', 'ടോപ്പ് പെർഫോമർ ആരാണ്']:
    a = ask.answer_any(qq, I2, C3, today=d0); assert 'സുരേഷ്' in a['text'] and a['table'] is not None, (qq, a)
a = ask.answer_any('which item sells most this month', I2, C3, today=d0); assert 'അരി' in a['text'], a
assert ask.answer('രാഹുൽ 200 ഉള്ളി 40', I2, C3, today=d0) is None
print('quantity and top-customer tests passed')

# ---- cash received, change, and received money per customer ----
from kparser import parse_edit
bill = [dict(item='അരി', qty=2000, unit='g', amount=110), dict(item='ഉള്ളി', qty=500, unit='g', amount=30)]
assert apply(bill, '500 രൂപ തന്നു', SEED, C)[2] == 'paid' and parse_edit('500 രൂപ തന്നു', SEED, bill)['value'] == 500
assert parse('അശ്വിൻ 2 കിലോ അരി 110 500 രൂപ തന്നു', SEED, C)['paid'] == 500
p = parse('അശ്വിൻ 250 പറ്റ്, 100 കൊടുത്തു', SEED, C); assert p['intent'] == 'sale' and p['paid'] == 100, p
assert 'paid' not in parse('ഒരു കിലോ ആപ്പിൾ 40 രൂപ', SEED, C)
assert parse('രാഹുൽ 500 രൂപ തന്നു', SEED, C)['intent'] == 'payment'
store.add_entry('അശ്വിൻ', 'sale', [dict(item='അരി', qty=2000, unit='g', amount=110)], 110, 't', received=500, change=390, ts='2026-10-01 10:00:00')
store.add_entry('അശ്വിൻ', 'payment', [], 110, 'cash', ts='2026-10-01 10:00:01')
sm = store.summary(); r = sm[sm.customer == 'അശ്വിൻ'].iloc[0]
assert (r.bought, r.received, r.due) == (110, 110, 0), r
assert 500 in list(store.statement('അശ്വിൻ')['received'].dropna())
print('cash and change tests passed')
