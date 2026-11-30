"""Kanakkapilla parser: a Malayalam/Manglish sentence -> customer + item lines. Pure Python, no API key."""
import re, os, unicodedata, difflib

CH = str.maketrans({'ൻ': 'ന്', 'ൽ': 'ല്', 'ൾ': 'ള്', 'ർ': 'ര്', 'ൺ': 'ണ്'})
MD = str.maketrans('൦൧൨൩൪൫൬൭൮൯', '0123456789')

def norm(t):
    """Make spelling variants comparable: remove joiners, chillu letters -> base, Malayalam digits -> 0-9."""
    t = unicodedata.normalize('NFC', t or '').replace('\u200c', '').replace('\u200d', '')
    t = t.translate(CH).translate(MD).lower()
    return re.sub(r'\s+', ' ', re.sub(r'[,.?!।]', ' ', t)).strip()

BASE = {'ഒരു': 1, 'ഒന്ന്': 1, 'രണ്ട്': 2, 'മൂന്ന്': 3, 'നാല്': 4, 'അഞ്ച്': 5, 'ആറ്': 6, 'ഏഴ്': 7, 'എട്ട്': 8, 'ഒമ്പത്': 9,
        'പത്ത്': 10, 'ഇരുപത്': 20, 'മുപ്പത്': 30, 'നാല്പത്': 40, 'അമ്പത്': 50, 'അറുപത്': 60, 'എഴുപത്': 70, 'എണ്പത്': 80,
        'തൊണ്ണൂറ്': 90, 'നൂറ്': 100, 'ഇരുനൂറ്': 200, 'ഇരുന്നൂറ്': 200, 'മുന്നൂറ്': 300, 'നാനൂറ്': 400, 'അഞ്ഞൂറ്': 500,
        'അറുനൂറ്': 600, 'എഴുനൂറ്': 700, 'എണ്ണൂറ്': 800, 'തൊള്ളായിരം': 900, 'ആയിരം': 1000, 'hundred': 100, 'thousand': 1000}
NUM = dict(BASE)
for h in ['നൂറ്', 'ഇരുനൂറ്', 'ഇരുന്നൂറ്', 'മുന്നൂറ്', 'നാനൂറ്', 'അഞ്ഞൂറ്', 'അറുനൂറ്', 'എഴുനൂറ്', 'എണ്ണൂറ്']:
    for suf, v in [('റമ്പത്', 50), ('റിരുപത്', 20), ('റെഴുപത്', 70), ('റെണ്പത്', 80)]:
        NUM[h + suf] = BASE[h] + v          # e.g. നൂറ്റമ്പത് = 150

NUM.update({'അര': .5, 'ഒന്നര': 1.5, 'രണ്ടര': 2.5, 'മൂന്നര': 3.5, 'കാല്': .25, 'മുക്കാല്': .75,       # half, one and a half, quarter...
            'ara': .5, 'onnara': 1.5, 'randara': 2.5, 'kaal': .25, 'mukkaal': .75,                              # same words in English letters
            'oru': 1, 'onnu': 1, 'randu': 2, 'moonnu': 3, 'moonu': 3, 'naalu': 4, 'anchu': 5, 'aaru': 6,
            'ezhu': 7, 'ettu': 8, 'ombathu': 9, 'pathu': 10, 'irupathu': 20, 'nooru': 100})
FUSED = re.compile(r'^(അര|ഒന്നര|രണ്ടര|മൂന്നര|കാല്|മുക്കാല്|ara|onnara|randara|kaal|mukkaal)(?:ക്?കിലോ|k?kilo)')   # അരക്കിലോ = half kilo
STEMS = {k.rstrip('്'): v for k, v in BASE.items() if v <= 10 and k.endswith('്')}   # ഒന്ന് -> ഒന്ന
SUFFIXED = re.compile('^(' + '|'.join(map(re.escape, STEMS)) + ')(ാണ്|ല്ല|ാക്കൂ|ാക്കണം|ായി)$')  # ഒന്നല്ല, രണ്ടാണ്
def numword(t):
    """(value, suffixed) if t is a number word, else None. 'ഒന്നല്ല' = 'not one', 'രണ്ടാണ്' = 'it is two'."""
    if t in NUM: return NUM[t], False
    m = SUFFIXED.match(t)
    return (STEMS[m.group(1)], True) if m else None

UNIT = {'കിലോ': 'kg', 'kg': 'kg', 'kilo': 'kg', 'gm': 'g', 'gms': 'g', 'ഗ്രാം': 'g', 'gram': 'g', 'ലിറ്റര്': 'l', 'പാക്കറ്റ്': 'pkt', 'പായ്ക്കറ്റ്': 'pkt',
        'packet': 'pkt', 'എണ്ണം': 'pc', 'പീസ്': 'pc'}
KW = re.compile(r'^(രൂപ|റുപ|പറ്റ്|കടം|സാധന|വാങ്ങ|കൊടുത്ത|തന്ന|ബാക്കി|എത്ര|ലിസ്റ്|ബാലന്സ്|പറ|rs|rupee|pattu|kadam|koduthu|thannu|baaki|balance|list|credit|paid)')
ENDINGS = re.compile(r'(ിനോട്|നോട്|ന്റെ|ിന്|ക്ക്|ന്|ോട്)$')   # Malayalam case endings on names

def key(w):
    return ENDINGS.sub('', norm(w)).replace('്', '')

def tokenize(text, items):
    n = norm(text)
    # 1) Item aliases (longest first, so 'വലിയ ഉള്ളി' and 'ഉള്ളി' both map to the same item) -> placeholder §index
    aliases = sorted(((norm(a), i) for i, it in enumerate(items) for a in [it[0]] + it[1].split(',') if norm(a)), key=lambda x: -len(x[0]))
    for a, i in aliases:
        n = re.sub(r'(?<!\S)' + re.escape(a) + r'\S*', f' §{i} ', n)
    # 2) Tokens: numbers (digits or Malayalam words), units, items, other words
    toks, prev_word = [], False
    for t in n.split():
        fz = FUSED.match(t)
        if fz: toks += [['num', float(NUM[fz.group(1)])], ['unit', 'kg']]; prev_word = False; continue
        m = re.match(r'\d+(\.\d+)?', t)
        if t.startswith('§'): toks.append(['item', int(t[1:])]); prev_word = False
        elif m: toks.append(['num', float(m.group())]); prev_word = False
        elif numword(t) is not None:
            v, suf = numword(t)
            if prev_word and not suf: toks[-1][1] += v
            else: toks.append(['num', float(v)])
            prev_word = not suf
        else:
            u = next((c for k, c in UNIT.items() if t.startswith(k)), None)
            toks.append(['unit', u] if u else ['word', t]); prev_word = False
    return n, toks

def parse(text, items, customers):
    """items = [(name, 'alias1,alias2', default_unit, packaged_price_or_None)]. Returns a dict."""
    n, toks = tokenize(text, items)
    # 3) Item lines. A number BEFORE the item is its quantity ("200 ഉള്ളി", "2 കിലോ ഉള്ളി"); a number AFTER it is the
    #    line total ("ഉള്ളി 40"). A bare quantity uses the item's default unit (onion = grams).
    used, lines = set(), []
    free = lambda j: 0 <= j < len(toks) and toks[j][0] == 'num' and j not in used
    is_unit = lambda j: 0 <= j < len(toks) and toks[j][0] == 'unit'
    money_after = lambda j: j + 1 < len(toks) and toks[j + 1][0] == 'word' and toks[j + 1][1].startswith(('രൂപ', 'rs', 'rupee'))
    def next_is_item(j):          # an item follows (after optional units): this number is THAT item's quantity
        m = j + 1
        while is_unit(m): m += 1
        return m < len(toks) and toks[m][0] == 'item'
    for j, t in enumerate(toks):
        if t[0] != 'item': continue
        name, _, dunit, dprice = items[t[1]]
        unit, qty, amt, p = None, None, None, j - 1
        while is_unit(p): unit = toks[p][1]; p -= 1
        qi = p if free(p) and not money_after(p) else None
        k = j + 1
        if qi is None and free(k) and not next_is_item(k) and (is_unit(k + 1) or (free(k + 1) and not money_after(k))): qi = k
        if qi is not None:
            used.add(qi); qty = toks[qi][1]
            if unit is None and is_unit(qi + 1): unit = toks[qi + 1][1]
        k = max(j, qi if qi is not None else j) + 1
        while is_unit(k): k += 1
        if free(k) and not next_is_item(k): amt = toks[k][1]; used.add(k)
        if qty is None and dunit != 'g': qty = 1.0
        unit = unit or dunit
        if qty is not None and unit == 'kg' and dunit == 'g': qty, unit = qty * 1000, 'g'
        if amt is None and dprice and qty: amt = qty * dprice        # packaged goods with a fixed price
        lines.append({'item': name, 'qty': qty, 'unit': unit, 'amount': amt})
    # 4) Customer: fuzzy match the remaining words against saved customers
    nums = [t[1] for t in toks if t[0] == 'num']
    words = [t[1] for t in toks if t[0] == 'word' and not KW.match(t[1])]
    best = (0, None)
    for w in words:
        for c in customers:
            r = difflib.SequenceMatcher(None, key(w), key(c)).ratio()
            if r > best[0]: best = (r, c)
    orig = {norm(w): w.strip(',.?!।') for w in text.split()}     # keep the spoken spelling of a new name
    res = {'text': text, 'intent': 'unknown', 'lines': lines, 'amount': 0, 'heard': orig.get(words[0], words[0]) if words else '',
           'customer': best[1] if best[0] >= .85 else None, 'suggest': best[1] if .6 <= best[0] < .85 else None}
    if re.search(r'ലിസ്റ്|\blist\b|ബാക്കിയുള്ളവ', n): res['intent'] = 'owed'
    elif lines: res['intent'] = 'sale'
    elif not nums and re.search(r'ബാക്കി|ബാലന്സ്|balance|baaki|എത്ര', n): res['intent'] = 'balance'
    elif nums and re.search(r'തന്ന|കൊടുത്ത|thannu|koduthu|paid', n) and not re.search(r'പറ്റ്|കടം|pattu|kadam', n): res.update(intent='payment', amount=nums[0])
    elif nums and re.search(r'പറ്റ്|കടം|pattu|kadam', n):
        res.update(intent='sale', lines=[{'item': 'സാധനം', 'qty': 1.0, 'unit': '', 'amount': nums[0]}])
    if res['intent'] == 'sale' and re.search(r'തന്ന|കൊടുത്ത|thannu|koduthu|paid|കിട്ടി', n):     # cash handed over for this bill
        left = [t[1] for j, t in enumerate(toks) if t[0] == 'num' and j not in used]
        if res['lines'] and res['lines'][0]['item'] == 'സാധനം' and len(nums) > 1: left = nums[1:]
        if left: res['paid'] = left[-1]
    return res

_model = None
def transcribe(path, hints=()):
    """Whisper (local, free). Returns (text, error). Names/items are passed as a prompt to bias spelling."""
    global _model
    try:
        from faster_whisper import WhisperModel
        if _model is None:
            _model = WhisperModel(os.environ.get('WHISPER_MODEL', 'small'), device='cpu', compute_type='int8')
        segs, _ = _model.transcribe(path, language='ml', beam_size=5, initial_prompt=' '.join(hints)[:200])
        return ' '.join(s.text for s in segs).strip(), None
    except Exception as e:
        return '', f'Speech model not available ({type(e).__name__}). Type the sentence instead.'


# ---------- the bill being built: corrections by voice ----------
FINISH = re.compile(r'^(ശരി|ഓക്കെ|ok|okay|മതി|സേവ്|save|അത്ര)')
UNIT_ML = {'l': 'ലിറ്റർ', 'pkt': 'പാക്കറ്റ്', 'pc': 'എണ്ണം'}
def missing(a): return a is None or a != a
def fmt_qty(q, u):
    if missing(q): return '—'
    if u == 'g': return f'{q:,.0f} ഗ്രാം' + (f' ({q / 1000:g} കിലോ)' if q >= 1000 else '')
    return f'{q:g} {UNIT_ML.get(u, u or "")}'.strip()
def fmt_money(a): return '₹—' if missing(a) else f'₹{a:g}'
def fmt(l): return f"{l['item']} · {fmt_qty(l['qty'], l['unit'])} · {fmt_money(l['amount'])}"

def new_qty(line, value, unit=None):
    """'ആപ്പിൾ ഒന്നല്ല രണ്ടാണ്' on a 1 kg line means 2 kg, not 2 grams."""
    if line['unit'] == 'g' and (unit == 'kg' or (unit is None and (line['qty'] or 0) >= 1000 and value <= 50)): return value * 1000
    return value

def parse_edit(text, items, draft):
    """Commands that change the bill: remove an item, correct quantity/amount, give the price of the last item, finish."""
    n, toks = tokenize(text, items)
    nums = [t[1] for t in toks if t[0] == 'num']
    names = [items[t[1]][0] for t in toks if t[0] == 'item']
    item = next((x for x in names if x in [l['item'] for l in draft]), None)
    unit = next((t[1] for t in toks if t[0] == 'unit'), None)
    if item and re.search(r'വേണ്ട|ഒഴിവാക്ക|കളയ|remove', n): return {'cmd': 'remove', 'item': item}
    if item and nums and 'വാങ്ങ' not in n and re.search(r'ല്ല|ആക്ക|മാറ്റ|ാണ്|ആണ്', n):
        return {'cmd': 'amount' if re.search(r'രൂപ|rs|rupee', n) else 'qty', 'item': item, 'value': nums[-1], 'unit': unit}
    if not names and len(nums) == 1 and re.search(r'തന്ന|കൊടുത്ത|thannu|koduthu|paid|gave|കിട്ടി', n): return {'cmd': 'paid', 'value': nums[0]}   # cash received for the bill
    if not names and len(nums) == 1 and any(missing(l['amount']) for l in draft) and not re.search(r'തന്ന|കൊടുത്ത|paid', n):
        return {'cmd': 'price', 'value': nums[0]}
    if not names and not nums and FINISH.match(n): return {'cmd': 'finish'}
    return {'cmd': None}

def apply(lines, text, items, customers):
    """Update the bill with one spoken phrase. Returns (new_lines, message_for_screen, cmd)."""
    e = parse_edit(text, items, lines); L = [dict(l) for l in lines]; c = e['cmd']
    if c == 'finish': return L, '✅ ശരി, സേവ് ചെയ്യുന്നു', 'finish'
    if c == 'remove': return [l for l in L if l['item'] != e['item']], f"🗑 {e['item']} ഒഴിവാക്കി", 'edit'
    if c in ('qty', 'amount'):
        l = [x for x in L if x['item'] == e['item']][-1]
        if c == 'qty':
            q = new_qty(l, e['value'], e['unit'])
            if not missing(l['amount']) and l['qty']: l['amount'] = round(l['amount'] * q / l['qty'], 2)   # same rate as before
            l['qty'] = q
        else: l['amount'] = e['value']
        return L, '✏️ ' + fmt(l), 'edit'
    if c == 'paid': return L, '💵 പണം കിട്ടി', 'paid'
    if c == 'price':
        l = [x for x in L if missing(x['amount'])][-1]; l['amount'] = e['value']
        return L, '💰 ' + fmt(l), 'edit'
    p = parse(text, items, customers)
    if p['intent'] == 'sale': return L + p['lines'], '➕ ' + ' | '.join(fmt(x) for x in p['lines']), 'add'
    return L, '❓ മനസ്സിലായില്ല, ഒന്നുകൂടി പറയൂ', 'unknown'
