"""SQLite storage. One file (data/kanakkapilla.db) + recordings in data/audio/. Excel is an export, not the database."""
import os, sqlite3, datetime as dt
import pandas as pd

DIR = os.environ.get('KP_DATA', 'data')
os.makedirs(f'{DIR}/audio', exist_ok=True)
SCHEMA = '''CREATE TABLE IF NOT EXISTS customers(id INTEGER PRIMARY KEY, name TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS items(name TEXT PRIMARY KEY, aliases TEXT, unit TEXT, price REAL);
CREATE TABLE IF NOT EXISTS entries(id INTEGER PRIMARY KEY, customer_id INT, ts TEXT, kind TEXT, total REAL,
  transcript TEXT, audio_path TEXT, sha256 TEXT);
CREATE TABLE IF NOT EXISTS lines(id INTEGER PRIMARY KEY, entry_id INT, item TEXT, qty REAL, unit TEXT, amount REAL);'''
# name, aliases (spoken variants), default unit for a bare number, fixed price for packaged goods (blank for vegetables)
SEED = [('ഉള്ളി', 'വലിയ ഉള്ളി,സവാള,onion,ulli,savala', 'g', None), ('ചെറിയ ഉള്ളി', 'ചുവന്നുള്ളി,shallot,cheriya ulli', 'g', None),
        ('തക്കാളി', 'tomato,thakkali', 'g', None), ('ഉരുളക്കിഴങ്ങ്', 'കിഴങ്ങ്,potato,urulakizhangu', 'g', None),
        ('പഞ്ചസാര', 'പഞ്ചാര,sugar,panchasara', 'g', None), ('അരി', 'rice,ari', 'g', None), ('ആപ്പിൾ', 'apple', 'g', None),
        ('ഓറഞ്ച്', 'orange', 'g', None), ('വാഴപ്പഴം', 'പഴം,banana,pazham', 'g', None), ('കാരറ്റ്', 'carrot', 'g', None),
        ('ചേന', 'yam,chena', 'g', None), ('പരിപ്പ്', 'dal,parippu', 'g', None), ('ഗോതമ്പ്', 'wheat,gothambu', 'g', None),
        ('മുളക്', 'മുളകുപൊടി,chilli,mulaku', 'g', None), ('ചായപ്പൊടി', 'തേയില,tea powder,chaya podi', 'g', None),
        ('പാൽ', 'milk,paal', 'l', None), ('വെളിച്ചെണ്ണ', 'coconut oil,velichenna', 'l', None), ('മുട്ട', 'egg,eggs,mutta', 'pc', None),
        ('മുറുക്ക്', 'murukku', 'pkt', 30.0), ('ബിസ്കറ്റ്', 'biscuit', 'pkt', 10.0)]

def _c():
    c = sqlite3.connect(f'{DIR}/kanakkapilla.db'); c.row_factory = sqlite3.Row; return c

def df(sql, p=()):
    return pd.read_sql_query(sql, _c(), params=p)

def init():
    with _c() as c:
        c.executescript(SCHEMA)
        cols = [r[1] for r in c.execute('PRAGMA table_info(entries)')]
        for col in ('received', 'change_given'):          # cash handed over and change returned on a bill
            if col not in cols: c.execute(f'ALTER TABLE entries ADD COLUMN {col} REAL')
        c.executemany('INSERT OR IGNORE INTO items VALUES(?,?,?,?)', SEED)
        for name, al, *_ in SEED:           # add any new spoken names to items that already exist
            row = c.execute('SELECT aliases FROM items WHERE name=?', (name,)).fetchone()
            have = [x for x in (row[0] or '').split(',') if x] if row else []
            add = [x for x in al.split(',') if x and x not in have]
            if row and add: c.execute('UPDATE items SET aliases=? WHERE name=?', (','.join(have + add), name))
    if not names():   # demo data: Rahul on two different days
        add_entry('രാഹുൽ', 'sale', [dict(item='ഉള്ളി', qty=200, unit='g', amount=40), dict(item='മുറുക്ക്', qty=1, unit='pkt', amount=30)], 70,
                  'രാഹുൽ 200 ഉള്ളി 40, ഒരു മുറുക്ക്', ts='2026-11-13 10:15:00')
        add_entry('രാഹുൽ', 'sale', [dict(item='തക്കാളി', qty=500, unit='g', amount=25)], 25, 'രാഹുൽ 500 തക്കാളി 25', ts='2026-11-29 09:40:00')
        add_entry('സുരേഷ്', 'sale', [dict(item='അരി', qty=2000, unit='g', amount=110)], 110, 'സുരേഷ് 2 കിലോ അരി 110', ts='2026-11-20 18:05:00')

def names():
    with _c() as c: return [r[0] for r in c.execute('SELECT name FROM customers ORDER BY name')]

def items():
    with _c() as c: return [tuple(r) for r in c.execute('SELECT name, aliases, unit, price FROM items')]

def save_items(table):
    with _c() as c:
        c.execute('DELETE FROM items')
        c.executemany('INSERT OR REPLACE INTO items VALUES(?,?,?,?)',
                      [(r.name, r.aliases or '', r.unit or 'g', None if pd.isna(r.price) else float(r.price))
                       for r in table.itertuples() if isinstance(r.name, str) and r.name.strip()])

def add_entry(cust, kind, lines, total, transcript='', audio='', sha='', ts=None, received=None, change=None):
    """Append-only: entries are never edited or deleted, so the original record stays for disputes."""
    ts = ts or dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with _c() as c:
        c.execute('INSERT OR IGNORE INTO customers(name) VALUES(?)', (cust,))
        cid = c.execute('SELECT id FROM customers WHERE name=?', (cust,)).fetchone()[0]
        eid = c.execute('INSERT INTO entries(customer_id,ts,kind,total,transcript,audio_path,sha256,received,change_given) VALUES(?,?,?,?,?,?,?,?,?)',
                        (cid, ts, kind, total, transcript, audio, sha, received, change)).lastrowid
        for l in lines:
            c.execute('INSERT INTO lines(entry_id,item,qty,unit,amount) VALUES(?,?,?,?,?)', (eid, l['item'], l['qty'], l['unit'], l['amount']))
    return eid

def balance(cust):
    with _c() as c:
        return c.execute('''SELECT COALESCE(SUM(CASE e.kind WHEN 'sale' THEN e.total ELSE -e.total END),0) FROM entries e
                            JOIN customers c ON c.id=e.customer_id WHERE c.name=?''', (cust,)).fetchone()[0]

def dues():
    return df('''SELECT c.name AS customer, SUM(CASE e.kind WHEN 'sale' THEN e.total ELSE -e.total END) AS due,
                 MAX(CASE e.kind WHEN 'sale' THEN substr(e.ts,1,10) END) AS last_purchase
                 FROM entries e JOIN customers c ON c.id=e.customer_id GROUP BY c.id HAVING due>0 ORDER BY due DESC''')

def statement(cust=None, start=None, end=None):
    q = '''SELECT e.id AS eid, substr(e.ts,1,10) AS date, substr(e.ts,12,5) AS time, c.name AS customer, e.kind,
           CASE WHEN e.kind='payment' THEN 'പണം കിട്ടി' ELSE l.item END AS item, l.qty, l.unit,
           CASE WHEN e.kind='payment' THEN e.total ELSE l.amount END AS amount, e.transcript, e.audio_path, e.sha256, e.received, e.change_given
           FROM entries e JOIN customers c ON c.id=e.customer_id LEFT JOIN lines l ON l.entry_id=e.id WHERE 1=1'''
    p = []
    if cust: q += ' AND c.name=?'; p.append(cust)
    if start: q += ' AND date(e.ts)>=?'; p.append(str(start))
    if end: q += ' AND date(e.ts)<=?'; p.append(str(end))
    return df(q + ' ORDER BY e.ts, e.id', p)


def summary():
    """One row per customer: bought, received (money given), still due, and the last dates."""
    return df("""SELECT c.name AS customer,
        COALESCE(SUM(CASE WHEN e.kind='sale' THEN e.total END),0) AS bought,
        COALESCE(SUM(CASE WHEN e.kind='payment' THEN e.total END),0) AS received,
        COALESCE(SUM(CASE WHEN e.kind='sale' THEN e.total ELSE -e.total END),0) AS due,
        MAX(CASE WHEN e.kind='sale' THEN substr(e.ts,1,10) END) AS last_purchase,
        MAX(CASE WHEN e.kind='payment' THEN substr(e.ts,1,10) END) AS last_payment
        FROM customers c LEFT JOIN entries e ON e.customer_id=c.id GROUP BY c.id ORDER BY due DESC""")
