"""Verify the edition's literal decryption, word ledger, and marked reading."""
import csv, json, re, unicodedata
from collections import Counter
from pathlib import Path

root=Path(__file__).resolve().parents[1]
key={s['code']:s['value'] for s in json.loads((root/'key.json').read_text())['signs']}
lines=[l for l in (root/'transcription.txt').read_text().splitlines() if l and not l.startswith('#')]
expected=[l for l in (root/'decryption.txt').read_text().splitlines() if l and not l.startswith('#')]
def normal(s):
    s=unicodedata.normalize('NFD',s.casefold())
    return ''.join(c for c in s if c.isascii() and c.isalnum()).replace('v','u')
decode=[]; stream=[]
for line in lines:
    lid,rest=line.split(' ',1); vals=[]
    for token in re.findall(r'\{[^}]*\}|\S+',rest):
        if token.startswith('{'):
            vals.append(token)
            continue
        val=key.get(token,'['+token+']')
        vals.append(val if val else '<null:'+token+'>')
        stream.append(normal(val))
    decode.append(lid+'\t'+' '.join(vals))
assert decode == expected, 'line-by-line decryption mismatch'
with (root/'words.tsv').open() as f:
    rows=list(csv.DictReader(f,delimiter='\t'))
assert ''.join(stream)==''.join(normal(r['lookup_or_literal']) for r in rows), 'word division does not consume entire cipher stream'
reading=next(root.glob('reading_*.md')).read_text().split('\n\n',2)[2]
words=' '.join(re.findall(r'\*\*(.*?)\*\*',reading)).split()
assert [normal(w) for w in words]==[normal(r['reading']) for r in rows], 'edited cipher words differ from ledger'
count=Counter(r['status'] for r in rows)
v=json.loads((root/'count.json').read_text())
assert (len(rows),count['sure'],count['conjectural'],count['unread'])==(v['cipher_words'],v['sure'],v['conjectural'],v['unread'])
assert f"{100*count['sure']/len(rows):.1f}"==v['percentage']
assert ('read' if 100*count['sure']>=95*len(rows) else 'read in part')==v['status']
print(f"{v['status'].upper()}: {count['sure']}/{len(rows)} ({v['percentage']}%); {count['conjectural']} conjectural, {count['unread']} unread. {len(lines)} parallel rows verified.")
