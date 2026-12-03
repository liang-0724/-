"""Extract questions + official answers to JSON. usage: python3 -I extract.py <workdir>"""
import sys, os, json, glob, re, subprocess
work = sys.argv[1]; os.makedirs(f'{work}/qa', exist_ok=True)
FW = {'Ａ': 'A', 'Ｂ': 'B', 'Ｃ': 'C', 'Ｄ': 'D', '＃': '#', 'Ｅ': 'E'}
def txt(path, layout=False):
    return subprocess.run(['pdftotext'] + (['-layout'] if layout else []) + [path, '-'], capture_output=True, text=True).stdout
def page_texts(path):
    return txt(path).split('\f')
ents = {}
for mf in glob.glob(f'{work}/manifest_*.json'):
    for e in json.load(open(mf)): ents[(e['code'], e['key'])] = e
report = []
for (code, key), e in sorted(ents.items()):
    if not key.startswith(('4_', '5_', '6_')): continue
    pages = page_texts(e['q'])
    full = ''; starts = []  # (offset, page)
    for pi, p in enumerate(pages):
        starts.append((len(full), pi + 1)); full += p + '\n'
    # sequential question split
    pos = []; cur = 0
    for n in range(1, 101):
        m = re.compile(r'(?:^|\n)\s*%d\s*[\.．、]' % n).search(full, cur)
        if not m: break
        pos.append((n, m.start())); cur = m.end()
    qs = []
    for i, (n, st) in enumerate(pos):
        en = pos[i + 1][1] if i + 1 < len(pos) else len(full)
        chunk = full[st:en]
        page = max(pg for off, pg in starts if off <= st + 1)
        chunk = re.sub(r'\n\s*代\s*號：\d+.*', '', chunk, flags=re.S) if i + 1 == len(pos) else chunk
        t = re.sub(r'\s*\n\s*', ' ', chunk).strip()
        t = re.sub(r'^\d+\s*[\.．、]\s*', '', t)
        qs.append(dict(n=n, page=page, text=t, fig=('圖' in t)))
    # answers
    at = txt(e.get('m') or e['s'], layout=True)
    ans = []
    for line in at.splitlines():
        s = line.strip()
        if s.startswith('答案'):
            ans += [FW[c] for c in s if c in FW]
    note = ''
    m = re.search(r'備\s*註\s*[:：](.*)', at, re.S)
    if m: note = re.sub(r'\s+', '', m.group(1))
    for q in qs:
        q['ans'] = ans[q['n'] - 1] if q['n'] - 1 < len(ans) else '?'
    out = dict(code=code, key=key, n_q=len(qs), n_ans=len(ans), note=note, questions=qs)
    json.dump(out, open(f'{work}/qa/{code}_{key}.json', 'w'), ensure_ascii=False, indent=0)
    report.append(f'{code} {key} q={len(qs)} a={len(ans)} fig={sum(q["fig"] for q in qs)} note={note[:60]}')
print('\n'.join(report))
