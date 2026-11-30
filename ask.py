"""Questions about the shop's own data ("ഇന്ന് ആരൊക്കെ വന്നു?"). Rule-based: question -> fixed, safe query -> exact answer.
No API key, no guessing. An LLM could later only CHOOSE one of these queries; it would never write numbers."""
import datetime as dt
import store, kparser as kp

n_ = kp.norm
QMARK = ['എത്ര', 'ആരൊക്കെ', 'ആരെല്ലാം', 'ഏത്', 'ഏറ്റവും', 'ആര്', 'ആരാണ്', 'ഏതാണ്', 'ഏതൊക്കെ', 'who', 'which', 'what', 'how much', 'how many', 'top', 'best', 'most']
WHO = ['ആരൊക്കെ', 'ആരെല്ലാം', 'who']
TOP = ['ഏറ്റവും കൂടുതൽ', 'കൂടുതൽ വിൽക്ക', 'കൂടുതൽ വിറ്റ', 'best sell', 'top item', 'top product', 'top selling', 'most sold', 'selling most', 'sells most', 'best item', 'best product']
TOPC = ['top customer', 'best customer', 'top performer', 'top buyer', 'who buys', 'biggest customer', 'ടോപ്പ് കസ്റ്റമർ', 'ടോപ് കസ്റ്റമർ', 'ബെസ്റ്റ് കസ്റ്റമർ', 'മികച്ച കസ്റ്റമർ', 'ടോപ്പ് പെർഫോമർ', 'ടോപ് പെർഫോമർ', 'ടോപ്പ് ബയർ', 'കൂടുതൽ വാങ്ങ', 'കൂടുതൽ സാധനം വാങ്ങ']
OWES = ['ബാക്കി', 'തരാനുണ്ട്', 'baaki']
SALES = ['വിൽപ്പന', 'വിറ്റ', 'sales']
BUY = ['വാങ്ങ', 'വന്ന', 'എത്ര', 'bought']

def has(n, keys): return any(n_(k) in n for k in keys)
def _day(t=None): d = t or dt.date.today(); return d, d, 'ഇന്ന്'
def _month(t=None): d = t or dt.date.today(); return d.replace(day=1), d, 'ഈ മാസം'

def period(n, today=None):
    """(start, end, label) for ഇന്ന് / ഇന്നലെ / ഈ ആഴ്ച / ഈ മാസം / കഴിഞ്ഞ മാസം, or None."""
    d = today or dt.date.today(); first = d.replace(day=1)
    if has(n, ['ഇന്നലെ', 'innale', 'yesterday']): y = d - dt.timedelta(days=1); return y, y, 'ഇന്നലെ'
    if has(n, ['കഴിഞ്ഞ മാസം', 'last month']): e = first - dt.timedelta(days=1); return e.replace(day=1), e, 'കഴിഞ്ഞ മാസം'
    if has(n, ['ഈ ആഴ്ച', 'this week']): return d - dt.timedelta(days=d.weekday()), d, 'ഈ ആഴ്ച'
    if has(n, ['ഈ മാസം', 'this month']): return first, d, 'ഈ മാസം'
    if has(n, ['ഇന്ന്', 'innu', 'today']): return d, d, 'ഇന്ന്'
    return None

def _sales(per, cust=None):
    d = store.statement(cust, per[0], per[1])
    return d[d.kind == 'sale']

def _who(per, item=None):
    g = _sales(per)
    if item: g = g[g.item == item]
    lab = per[2] + (f' {item}' if item else '')
    if g.empty: return {'text': f'{lab}: ആരും വാങ്ങിയിട്ടില്ല.', 'table': None}
    t = g.groupby('customer').agg(amount=('amount', 'sum'), items=('item', lambda s: ', '.join(dict.fromkeys(s)))) \
         .sort_values('amount', ascending=False).reset_index()
    names = ', '.join(t['customer'])
    t.columns = ['ആൾ', 'തുക', 'സാധനങ്ങൾ']
    return {'text': f'{lab}: {len(t)} പേർ വാങ്ങി, ആകെ ₹{g.amount.sum():g}. {names}', 'table': t}

def _top(per):
    g = _sales(per)
    if g.empty: return {'text': f'{per[2]}: വിൽപ്പന ഇല്ല.', 'table': None}
    t = g.groupby('item').agg(amount=('amount', 'sum'), times=('eid', 'nunique')).sort_values('amount', ascending=False).head(5).reset_index()
    best = ', '.join(f'{r.item} (₹{r.amount:g})' for r in t.head(3).itertuples())
    t.columns = ['സാധനം', 'തുക', 'എത്ര തവണ']
    return {'text': f'{per[2]} ഏറ്റവും കൂടുതൽ വിറ്റത്: {best}', 'table': t}

def _customer(cust, per):
    g = _sales(per, cust)
    if g.empty: return {'text': f'{cust} {per[2]} ഒന്നും വാങ്ങിയിട്ടില്ല.', 'table': None}
    t = g.assign(q=[kp.fmt_qty(q, u) for q, u in zip(g.qty, g.unit)])[['date', 'item', 'q', 'amount']]
    t.columns = ['തീയതി', 'സാധനം', 'അളവ്', 'തുക']
    return {'text': f'{cust} {per[2]} {g.eid.nunique()} തവണ, ആകെ ₹{g.amount.sum():g} ന് വാങ്ങി.', 'table': t}

def _total(per):
    g = _sales(per)
    return {'text': f'{per[2]} ആകെ വിൽപ്പന ₹{g.amount.sum():g}, {g.customer.nunique()} പേർ.', 'table': None}

def _owes():
    t = store.dues()
    if t.empty: return {'text': 'ആർക്കും ബാക്കിയില്ല.', 'table': None}
    text = 'ബാക്കിയുള്ളവർ: ' + ', '.join(f'{r.customer} ₹{r.due:g}' for r in t.itertuples())
    t.columns = ['ആൾ', 'ബാക്കി', 'അവസാനം വാങ്ങിയത്']
    return {'text': text, 'table': t}

def _top_customers(per):
    g = _sales(per)
    if g.empty: return {'text': f'{per[2]}: വിൽപ്പന ഇല്ല.', 'table': None}
    t = g.groupby('customer').agg(amount=('amount', 'sum'), times=('eid', 'nunique')).sort_values('amount', ascending=False).head(5).reset_index()
    best = ', '.join(f'{r.customer} (₹{r.amount:g})' for r in t.head(3).itertuples())
    t.columns = ['ആൾ', 'തുക', 'എത്ര തവണ']
    return {'text': f'{per[2]} ടോപ് കസ്റ്റമർ: {best}', 'table': t}

def answer(text, items, customers, today=None):
    """None if this is not a question about the data, else {'text': ..., 'table': DataFrame or None}."""
    n = n_(text); toks = kp.tokenize(text, items)[1]
    best = has(n, ['top', 'best', 'ടോപ്പ്', 'ടോപ്', 'ബെസ്റ്റ്'])
    top_c = has(n, TOPC) or (best and has(n, ['customer', 'buyer', 'performer', 'കസ്റ്റമർ', 'ബയർ', 'പെർഫോമർ']))
    top_i = has(n, TOP) or (best and has(n, ['item', 'product', 'സാധനം', 'ഐറ്റം']))
    if any(t[0] == 'num' for t in toks) and not (top_c or top_i or has(n, WHO)): return None   # numbers and no question words: a bill phrase
    if not (has(n, QMARK) or '?' in text or top_c or top_i): return None
    item = next((items[t[1]][0] for t in toks if t[0] == 'item'), None)
    per = period(n, today)
    if top_c: return _top_customers(per or _month(today))
    if top_i: return _top(per or _month(today))
    if has(n, WHO) and has(n, OWES): return _owes()
    if has(n, WHO): return _who(per or (_month(today) if item else _day(today)), item)
    if has(n, OWES + ['balance', 'ലിസ്റ്റ്', 'list']): return None    # balance / owed commands handle these
    cust = kp.parse(text, items, customers)['customer']
    if cust and has(n, BUY): return _customer(cust, per or _month(today))
    if has(n, SALES): return _total(per or _month(today))
    return None


def answer_any(text, items, customers, today=None):
    """Chat window: data questions, plus balance / owed-list, plus a polite fallback. Always returns an answer."""
    a = answer(text, items, customers, today)
    if a: return a
    p = kp.parse(text, items, customers)
    if p['intent'] == 'owed': return _owes()
    if p['intent'] == 'balance' and p['customer']:
        return {'text': f"{p['customer']} · ബാക്കി ₹{store.balance(p['customer']):g}", 'table': None}
    return {'text': 'മനസ്സിലായില്ല. ഇങ്ങനെ ചോദിക്കൂ: "ഇന്ന് ആരൊക്കെ വന്നു?" · "ടോപ് കസ്റ്റമർ ആരാണ്?" · "ഈ മാസം ഏറ്റവും കൂടുതൽ വിൽക്കുന്ന സാധനം ഏതാണ്?" · "ആരൊക്കെ ബാക്കി തരാനുണ്ട്?"', 'table': None}
