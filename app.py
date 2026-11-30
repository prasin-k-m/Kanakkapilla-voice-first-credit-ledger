import io, re, base64, hashlib, datetime as dt, os
import pandas as pd, streamlit as st
import store, kparser as kp
import ask

st.set_page_config(page_title='കണക്കപ്പിള്ള', page_icon='📒', initial_sidebar_state='collapsed')
store.init()
st.markdown("""<style>
:root{--g:#1B5E20;--y:#F9A825}
.block-container{padding-top:5rem;padding-bottom:7rem;max-width:760px}
.hero{background:linear-gradient(135deg,#1B5E20 0%,#2E7D32 62%,#F9A825 190%);color:#fff;border-radius:22px;padding:20px 24px;margin:0 0 14px;box-shadow:0 8px 24px rgba(27,94,32,.28)}
.hero .t{font-size:2.5rem;font-weight:800;line-height:1.15}
.hero .s{font-size:1.1rem;opacity:.95;margin:4px 0 12px}
.hero .chips span{display:inline-block;background:rgba(255,255,255,.18);border:1px solid rgba(255,255,255,.35);border-radius:999px;padding:4px 12px;margin:0 6px 6px 0;font-size:.95rem}
div[role=radiogroup]{gap:.4rem}
div[role=radiogroup] label{background:#fff;border:2px solid var(--g);border-radius:999px;padding:.25rem .9rem;font-weight:700}
div[role=radiogroup] label:has(input:checked){background:var(--g)}
div[role=radiogroup] label:has(input:checked) *{color:#fff}
div[role=radiogroup] label>div:first-child{display:none}
[data-testid=stMetric]{background:#fff;border-radius:16px;padding:12px 14px;border-left:6px solid var(--y);box-shadow:0 2px 10px rgba(27,94,32,.14)}
[data-testid=stForm]{background:#fff;border:2px solid var(--g);border-radius:18px;box-shadow:0 4px 14px rgba(27,94,32,.12)}
[data-testid=stDataFrame]{border-radius:14px;overflow:hidden;box-shadow:0 2px 10px rgba(0,0,0,.08)}
[data-testid=stExpander]{background:#fff;border-radius:14px;border:1px solid #d9d2b6}
.stButton>button,.stFormSubmitButton>button{border-radius:14px;font-weight:700;border:2px solid var(--g);color:var(--g)}
.stButton>button:hover,.stFormSubmitButton>button:hover{background:var(--y);border-color:var(--y);color:#212121}
.stButton>button[kind=primary]{background:var(--g);color:#fff}
.st-key-chattop button{background:var(--y);border-color:var(--y);color:#212121;min-height:3rem;font-size:1.05rem}
.st-key-chatfab{position:fixed;bottom:1.2rem;right:1.2rem;z-index:1000;width:auto}
.st-key-chatfab button{width:64px;height:64px;border-radius:50%;font-size:1.8rem;background:var(--g);color:#fff;border:0;box-shadow:0 4px 14px rgba(0,0,0,.35)}
.st-key-chatfab button:hover{background:var(--y);color:#212121}
h2,h3{color:var(--g)}
@media (max-width:640px){.hero .t{font-size:1.9rem}h1{font-size:2rem!important}.stButton button,.stFormSubmitButton button{min-height:3rem}[data-testid=stMetricValue]{font-size:1.5rem}}
</style>
<div class="hero"><div class="t">കണക്കപ്പിള്ള</div><div class="s">പറഞ്ഞാൽ മതി, കണക്ക് റെഡി</div>
<div class="chips"><span>🎤 പറയൂ</span><span>🧾 ബിൽ</span><span>📒 കണക്ക്</span><span>💬 ചോദിക്കൂ</span><span>📊 Excel</span></div></div>""", unsafe_allow_html=True)
page = st.radio('മെനു', ['🎤 എൻട്രി', '📒 കണക്ക്', '📊 Dashboard', '🧺 സാധനങ്ങൾ'], horizontal=True, label_visibility='collapsed')

def excel_bytes():
    b, full = io.BytesIO(), store.statement().drop(columns=['eid', 'audio_path'])
    with pd.ExcelWriter(b, engine='openpyxl') as w:
        store.summary().to_excel(w, sheet_name='Summary', index=False)
        full.to_excel(w, sheet_name='All entries', index=False)
        for n in store.names():
            full[full.customer == n].drop(columns=['customer']).to_excel(w, sheet_name=re.sub(r'[\[\]:*?/\\]', '', n)[:31], index=False)
    return b.getvalue()

S = st.session_state
S.setdefault('n', 0)

def clean(df):
    nn = lambda v: None if pd.isna(v) else float(v)
    return [dict(item=r.item, qty=nn(r.qty), unit=r.unit if isinstance(r.unit, str) else '', amount=nn(r.amount))
            for r in df.itertuples() if isinstance(r.item, str) and r.item.strip()]

def feed(text, path, sha):
    """One spoken phrase: starts a bill, adds items, or edits the bill on screen."""
    S.pop('answer', None); S.heard = text
    d, items, names = S.get('draft'), store.items(), store.names()
    a = ask.answer(text, items, names)
    if a is not None: S.answer = a; return       # a question about the shop's data
    p = kp.parse(text, items, names)
    if d is None and p['intent'] == 'sale':
        S.draft = d = dict(lines=[], log=[], said=[], audio=[], sha=[], v=0, hint=None if p['customer'] else p['suggest'])
        S.cust_name = p['customer'] or p['suggest'] or p['heard']
    if d is None:
        S.once = dict(p, path=path, sha=sha); return
    d['lines'], msg, cmd = kp.apply(d['lines'], text, items, names)
    if cmd == 'paid':
        d['paid'] = kp.parse_edit(text, items, d['lines'])['value']
        tot = sum(l['amount'] for l in d['lines'] if not kp.missing(l['amount']))
        msg = f"💵 ₹{d['paid']:g} കിട്ടി · " + (f"തിരികെ കൊടുക്കേണ്ടത് ₹{d['paid'] - tot:g}" if d['paid'] >= tot else f"ബാക്കി (പറ്റ്) ₹{tot - d['paid']:g}")
    if cmd == 'add' and p.get('paid'): d['paid'] = p['paid']
    d['said'].append(f"{dt.datetime.now():%H:%M:%S} {text}")
    if path: d['audio'].append(path); d['sha'].append(sha)
    d['log'] += [f'🗣 {text}', msg]; d['v'] += 1
    if cmd == 'finish': S.save_now = True

def do_save(name, d, total):
    paid = float(d.get('paid') or 0)
    store.add_entry(name, 'sale', d['lines'], total, '\n'.join(d['said']), ';'.join(d['audio']), ';'.join(d['sha']),
                    received=paid or None, change=(paid - total) if paid > total else None)
    if paid > 0: store.add_entry(name, 'payment', [], min(paid, total), 'കൗണ്ടറിൽ പണം കിട്ടി · cash at billing')
    S.done = f"{name}: ₹{total:g} സേവ് ചെയ്തു ✓" + (f" · തിരികെ കൊടുക്കേണ്ടത് ₹{paid - total:g}" if paid > total else (f" · ബാക്കി (പറ്റ്) ₹{total - paid:g}" if paid else ''))
    for k in ('draft', 'cust_name'): S.pop(k, None)
    S.n += 1; st.rerun()


@st.dialog('💬 ചോദിക്കൂ · Ask your shop')
def chat():
    S.setdefault('chat', [])
    st.caption('ഉദാ: ഇന്ന് ആരൊക്കെ വന്നു? · ടോപ് കസ്റ്റമർ ആരാണ്? · ഈ മാസം ഏറ്റവും കൂടുതൽ വിൽക്കുന്ന സാധനം ഏതാണ്? · കഴിഞ്ഞ മാസം ആരൊക്കെ വന്നു? · ആരൊക്കെ ഉള്ളി വാങ്ങി? · ആരൊക്കെ ബാക്കി തരാനുണ്ട്?')
    box = st.container(height=320)
    with st.form('chatform', clear_on_submit=True):
        q = st.text_input('ചോദ്യം · Type, or speak with Wispr Flow, then press Enter', placeholder='ഇന്ന് ആരൊക്കെ വന്നു?')
        sent = st.form_submit_button('അയക്കൂ')
    if sent and q.strip():
        S.chat += [dict(role='user', text=q.strip()), dict(role='assistant', **ask.answer_any(q.strip(), store.items(), store.names()))]
    with box:
        for m in S.chat:
            with st.chat_message(m['role']):
                st.write(m['text'])
                if m.get('table') is not None: st.dataframe(m['table'], hide_index=True, use_container_width=True)

if st.button('💬 ചോദിക്കൂ · Ask your shop', key='chattop', use_container_width=True): chat()   # always visible, under the menu
if st.button('💬', key='chatfab', help='ചോദിക്കൂ · Ask'): chat()                             # floating round button (bottom-right)

if page.startswith('🎤'):
    _d = dt.date.today(); _t = store.statement(None, _d, _d); _t = _t[_t.kind == 'sale']
    c1, c2, c3 = st.columns(3)
    c1.metric('ഇന്നത്തെ വിൽപ്പന', f"₹{_t.amount.sum():g}"); c2.metric('ഇന്ന് വന്നവർ', int(_t.customer.nunique()))
    c3.metric('ആകെ ബാക്കി', f"₹{store.dues()['due'].sum():g}")
    if S.get('flash'): st.error(S.pop('flash'))
    if S.get('done'): st.success(S.pop('done'))
    with st.form('say', clear_on_submit=True):
        typed = st.text_input('🎤 ഇവിടെ ക്ലിക്ക് ചെയ്ത് Wispr Flow കീ പിടിച്ച് പറയൂ, എന്നിട്ട് Enter · Click here, hold the Wispr Flow key, speak, press Enter',
                              placeholder='അർജുൻ ഒരു കിലോ ആപ്പിൾ 40  ·  ഇന്ന് ആരൊക്കെ വന്നു?')
        sent = st.form_submit_button('അയക്കൂ')
    with st.expander('🎙 റെക്കോർഡ് ചെയ്യാം (Whisper, ഓപ്ഷണൽ) · Record instead'):
        audio = st.audio_input('മൈക്ക് അമർത്തി പറയൂ', key=f'mic{S.n}')
    if audio is not None:
        data = audio.getvalue(); path = f'{store.DIR}/audio/{dt.datetime.now():%Y%m%d_%H%M%S}.wav'
        open(path, 'wb').write(data)                    # every recording is kept for disputes
        with st.spinner('കേൾക്കുന്നു…'):
            text, err = kp.transcribe(path, store.names() + [i[0] for i in store.items()])
        if err: S.flash = err
        else: feed(text, path, hashlib.sha256(data).hexdigest())
        S.n += 1; st.rerun()
    if sent and typed.strip(): feed(typed.strip(), '', ''); st.rerun()
    if S.get('heard'): st.caption(f"🗣 കേട്ടത്: {S.heard}")
    if S.get('answer'):
        st.success(S.answer['text'])
        if S.answer['table'] is not None: st.dataframe(S.answer['table'], hide_index=True, use_container_width=True)
    d = S.get('draft')
    if d:
        st.subheader('🧾 ബിൽ')
        for line in d['log'][-6:]: st.caption(line)
        name = st.text_input('ആൾ · Customer', key='cust_name')
        st.caption('നിലവിലുള്ള ആൾ ✓' if name in store.names() else 'പുതിയ ആൾ' + (f" · {d['hint']} എന്നാണോ?" if d['hint'] else ''))
        if d['lines']:
            st.dataframe(pd.DataFrame([{'സാധനം': l['item'], 'അളവ്': kp.fmt_qty(l['qty'], l['unit']), 'തുക': kp.fmt_money(l['amount'])}
                                       for l in d['lines']]), hide_index=True, use_container_width=True)
            with st.expander('✏️ കൈകൊണ്ട് തിരുത്താൻ · Edit by hand'):
                ed = st.data_editor(pd.DataFrame(d['lines']), num_rows='dynamic', use_container_width=True, key=f"ed{d['v']}")
            d['lines'] = clean(ed)
        total = sum(l['amount'] for l in d['lines'] if not kp.missing(l['amount']))
        st.metric('ആകെ · Total', f'₹{total:g}')
        d['paid'] = st.number_input('💵 കിട്ടിയ തുക ₹ · Cash received (ഉദാ: 500)', min_value=0.0, step=10.0, value=float(d.get('paid') or 0), key=f"paid{d['v']}")
        if d['paid'] > 0:
            if any(kp.missing(l['amount']) for l in d['lines']): st.info('എല്ലാ സാധനത്തിനും തുക ചേർത്താൽ തിരികെ കൊടുക്കേണ്ട തുക കാണിക്കാം.')
            elif d['paid'] >= total: st.success(f"### 🔁 തിരികെ കൊടുക്കേണ്ടത്: ₹{d['paid'] - total:g}\nകിട്ടിയത് ₹{d['paid']:g} − ബിൽ ₹{total:g}")
            else: st.warning(f"### 📝 ബാക്കി (പറ്റ്): ₹{total - d['paid']:g}\nകിട്ടിയത് ₹{d['paid']:g}, ബിൽ ₹{total:g}")
        ok = bool(name.strip() and d['lines'] and not any(kp.missing(l['amount']) for l in d['lines']))
        if d['lines'] and not ok: st.warning('തുക ഇല്ലാത്ത സാധനം ഉണ്ട്: "40 രൂപ" എന്ന് പറയൂ, അല്ലെങ്കിൽ ടേബിളിൽ ചേർക്കൂ.')
        if S.pop('save_now', False) and ok: do_save(name.strip(), d, total)
        a, b = st.columns(2)
        if a.button('✅ സേവ് ചെയ്യൂ', disabled=not ok, type='primary'): do_save(name.strip(), d, total)
        if b.button('🗑 ഉപേക്ഷിക്കൂ'):
            S.pop('draft'); S.pop('cust_name', None); S.n += 1; st.rerun()
    elif S.get('once'):
        p = S.once; names = store.names(); who = p['customer'] or p['suggest'] or p['heard'] or ''
        if p['intent'] == 'owed': st.dataframe(store.dues(), hide_index=True, use_container_width=True)
        elif p['intent'] == 'balance': st.metric(f'{who} · ബാക്കി', f'₹{store.balance(who):.0f}' if who in names else '₹0')
        elif p['intent'] == 'payment':
            who = st.text_input('ആൾ', value=who); amt = st.number_input('കിട്ടിയ തുക ₹', value=float(p['amount']), step=10.0)
            if st.button('✅ പണം സേവ് ചെയ്യൂ', disabled=not who):
                store.add_entry(who, 'payment', [], amt, p['text'], p['path'], p['sha']); S.pop('once'); st.toast('സേവ് ചെയ്തു ✓'); st.rerun()
        else: st.error('മനസ്സിലായില്ല, ഒന്നുകൂടി പറയൂ. ഉദാഹരണം: "അർജുൻ ഒരു കിലോ ആപ്പിൾ 40"')

elif page.startswith('📒'):
    st.title('കണക്ക് · ആൾ തിരിച്ച്')
    cust = st.selectbox('ആൾ', store.names())
    a, b = st.columns(2)
    start = a.date_input('മുതൽ', dt.date.today().replace(day=1)); end = b.date_input('വരെ', dt.date.today())
    st.metric('ഇതുവരെയുള്ള ആകെ ബാക്കി', f'₹{store.balance(cust):.0f}')
    with st.form('pay', clear_on_submit=True):
        amt = st.number_input('മാസാവസാനം പണം കിട്ടി ₹', min_value=0.0, step=50.0)
        if st.form_submit_button('പണം സേവ് ചെയ്യൂ') and amt > 0:
            store.add_entry(cust, 'payment', [], amt, 'manual entry'); st.rerun()
    d = store.statement(cust, start, end)
    if d.empty: st.info('ഈ കാലയളവിൽ എൻട്രി ഇല്ല.')
    for day, g in d.groupby('date'):
        with st.expander(f"{day} · വാങ്ങിയത് ₹{g[g.kind == 'sale']['amount'].sum():.0f} · കിട്ടിയത് ₹{g[g.kind == 'payment']['amount'].sum():.0f}"):
            st.dataframe(g[['time', 'item', 'qty', 'unit', 'amount']], hide_index=True, use_container_width=True)
            for _, e in g.drop_duplicates('eid').iterrows():      # proof for disputes: what was said, when
                st.caption(f"🕒 {e['time']} · \"{e['transcript']}\" · {e['sha256'][:12] or 'no audio'}")
                if pd.notna(e['received']) and e['received']: st.caption(f"💵 കിട്ടിയത് ₹{e['received']:g}" + (f" · തിരികെ കൊടുത്തത് ₹{e['change_given']:g}" if pd.notna(e['change_given']) and e['change_given'] else ''))
                for ap in (e['audio_path'] or '').split(';'):
                    if ap and os.path.exists(ap): st.audio(ap)

elif page.startswith('📊'):
    st.title('Dashboard')
    sm = store.summary()
    m1, m2, m3 = st.columns(3)
    m1.metric('ആകെ വിറ്റത്', f"₹{sm['bought'].sum():g}"); m2.metric('ആകെ കിട്ടിയത്', f"₹{sm['received'].sum():g}"); m3.metric('ആകെ ബാക്കി', f"₹{sm['due'].sum():g}")

    st.dataframe(sm.rename(columns={'customer': 'ആൾ', 'bought': 'വാങ്ങിയത്', 'received': 'കിട്ടിയത്', 'due': 'ബാക്കി', 'last_purchase': 'അവസാനം വാങ്ങിയത്', 'last_payment': 'അവസാനം പണം തന്നത്'}), hide_index=True, use_container_width=True)
    top = store.df("SELECT l.item, SUM(l.amount) AS amount FROM lines l GROUP BY l.item ORDER BY amount DESC LIMIT 8")
    if not top.empty: st.write('കൂടുതൽ വിൽക്കുന്നവ'); st.bar_chart(top, x='item', y='amount')
    mon = store.df("SELECT substr(ts,1,7) AS month, SUM(total) AS credit_given FROM entries WHERE kind='sale' GROUP BY 1")
    if not mon.empty: st.write('മാസം തിരിച്ച് പറ്റ്'); st.bar_chart(mon, x='month', y='credit_given')
    st.download_button('⬇ Excel ഡൗൺലോഡ്', excel_bytes(), 'kanakkapilla.xlsx',
                       'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

else:
    st.title('സാധനങ്ങൾ · Item list')
    st.caption('ഒരേ സാധനത്തിന്റെ പല പേരുകൾ "aliases" ൽ കോമ ഇട്ട് ചേർക്കൂ. പച്ചക്കറിക്ക് വില ഇടേണ്ട, പാക്കറ്റ് സാധനങ്ങൾക്ക് മാത്രം.')
    t = st.data_editor(pd.DataFrame(store.items(), columns=['name', 'aliases', 'unit', 'price']), num_rows='dynamic', use_container_width=True)
    if st.button('സേവ് ചെയ്യൂ'): store.save_items(t); st.success('സേവ് ചെയ്തു')
