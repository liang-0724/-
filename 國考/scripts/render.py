"""Render 詳解 PDFs. usage: python3 -I render.py <workdir> <outdir>
Builds per-exam (試題 + 詳解) files and one merged 詳解版 book per subject for every exam that has explanations."""
import sys, os, json, glob, re, html, io
from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Link
from pypdf.generic import Fit
import subprocess
JS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "html2pdf.js")
def node_render(jobs):
    jf = f"{work}/html/jobs.json"; json.dump(jobs, open(jf, "w"))
    subprocess.run(["node", JS, jf], check=True)
work, outdir = sys.argv[1], sys.argv[2]
SESSION = {'105020': (105, 1), '105100': (105, 2), '106020': (106, 1), '106100': (106, 2), '107020': (107, 1), '107100': (107, 2),
           '108030': (108, 1), '108100': (108, 2), '109020': (109, 1), '109100': (109, 2), '110020': (110, 1), '110101': (110, 2),
           '111020': (111, 1), '111100': (111, 2), '112020': (112, 1), '112100': (112, 2), '113020': (113, 1), '113090': (113, 2),
           '114020': (114, 1), '114090': (114, 2), '115020': (115, 1), '115090': (115, 2)}
FULL = {'4_神經疾病物理治療學': '神經疾病物理治療學', '5_骨科疾病物理治療學': '骨科疾病物理治療學', '6_心肺與小兒疾病物理治療學': '心肺疾病與小兒疾病物理治療學'}
CSS = """
@page { size: A4; margin: 16mm 15mm 16mm 15mm; }
body { font-family: 'Noto Sans CJK TC', 'Noto Sans CJK HK', 'WenQuanYi Zen Hei', sans-serif; font-size: 10.5pt; line-height: 1.6; color: #1d1d1f; }
h1 { font-size: 16pt; margin: 0 0 2px; } .sub { color: #666; font-size: 9pt; margin-bottom: 10px; }
.note { background: #fff6e0; border-left: 4px solid #e0a100; padding: 6px 10px; margin: 8px 0 12px; font-size: 9.5pt; }
.q { break-inside: avoid; border-bottom: 1px solid #e5e5e5; padding: 7px 0 8px; }
.head { display: flex; gap: 8px; align-items: baseline; }
.no { font-weight: 700; min-width: 2.2em; }
.stem { color: #555; font-size: 9.5pt; flex: 1; }
.ans { font-weight: 700; color: #fff; background: #2a62c9; border-radius: 4px; padding: 0 7px; font-size: 9.5pt; white-space: nowrap; }
.ans.multi { background: #c27a00; }
.ex { margin: 3px 0 0 2.9em; }
.disclaimer { color: #888; font-size: 8.5pt; margin-top: 14px; }
"""
def stem_of(t):
    m = re.search(r'\sA[\.．]', t)
    s = t[:m.start()] if m else t
    return s if len(s) <= 90 else s[:88] + '…'
def accepted(note, n):
    for part in re.split(r'[，,。；;]', note):
        m = re.match(r'第(\d+)題(.*)', part)
        if m and int(m.group(1)) == n:
            return m.group(2).strip()
    return None
def html_for(qa, expl):
    y, n = SESSION[qa['code']]
    subj = FULL[qa['key']]
    out = [f'<html><head><meta charset="utf-8"><style>{CSS}</style></head><body>',
           f'<h1>{y} 年第{"一二"[n-1]}次｜{subj}｜詳解</h1>',
           '<div class="sub">答案依考選部公告標準答案（有更正者採更正答案）；詳解為輔助複習用，如與教科書或最新指引有出入，請以其為準。</div>']
    if qa['note']:
        out.append(f'<div class="note">考選部更正備註：{html.escape(qa["note"])}</div>')
    for q in qa['questions']:
        acc = accepted(qa['note'], q['n'])
        ans = q['ans'] if q['ans'] != '#' else '見備註'
        badge = f'<span class="ans multi">{html.escape(acc)}</span>' if acc else f'<span class="ans">答案 {ans}</span>'
        out.append(f'<div class="q"><div class="head"><span class="no">{q["n"]}.</span><span class="stem">{html.escape(stem_of(q["text"]))}</span>{badge}</div>'
                   f'<div class="ex">{html.escape(expl.get(q["n"], "（詳解待補）"))}</div></div>')
    out.append('</body></html>')
    return '\n'.join(out)
ents = {}
for mf in glob.glob(f'{work}/manifest_*.json'):
    for e in json.load(open(mf)): ents[(e['code'], e['key'])] = e
done = sorted(glob.glob(f'{work}/expl/*.txt'))
os.makedirs(f'{work}/expl_pdf', exist_ok=True); os.makedirs(f'{work}/html', exist_ok=True)
jobs = []
for f in done:
    base = os.path.basename(f)[:-4]
    qa = json.load(open(f'{work}/qa/{base}.json'))
    expl = {}
    for line in open(f, encoding='utf-8'):
        if '|' in line:
            k, v = line.rstrip('\n').split('|', 1)
            if k.strip().isdigit(): expl[int(k)] = v.strip()
    missing = [q['n'] for q in qa['questions'] if q['n'] not in expl]
    if missing: print('WARN', base, 'missing', missing, flush=True)
    target = f'{work}/expl_pdf/{base}.pdf'
    if not os.path.exists(target) or os.path.getmtime(target) < os.path.getmtime(f):
        h = f'{work}/html/{base}.html'; open(h, 'w', encoding='utf-8').write(html_for(qa, expl))
        jobs.append(dict(html=h, pdf=target, footer=True))
if jobs: node_render(jobs)
by_subj = {}
for f in done:
    base = os.path.basename(f)[:-4]; code, key = base.split('_', 1)
    by_subj.setdefault(key, []).append(code)
for key, codes in by_subj.items():
    short = key.split('_', 1)[1]
    codes.sort(key=lambda c: SESSION[c], reverse=True)
    sd = f'{outdir}/詳解版/單份/{key}'; os.makedirs(sd, exist_ok=True)
    rows, page = [], 1
    for c in codes:
        e = ents[(c, key)]; y, n = SESSION[c]; xp_pdf = f'{work}/expl_pdf/{c}_{key}.pdf'
        w = PdfWriter(); w.append(e['q'], outline_item='試題'); w.append(xp_pdf, outline_item='詳解')
        w.add_metadata({'/Title': f'{y}年第{n}次 {short} 試題＋詳解'}); w.write(f'{sd}/{y}-{n}_{short}_詳解.pdf')
        qn = len(PdfReader(e['q']).pages); xn = len(PdfReader(xp_pdf).pages)
        rows.append((c, y, n, page, page + qn)); page += qn + xn
    lis = ''.join(f'<tr><td>{y} 年　第{"一二"[n-1]}次</td><td class="l">試題 p.{qp+1}</td><td class="l">詳解 p.{xp+1}</td></tr>' for c, y, n, qp, xp in rows)
    cover = (f'<html><head><meta charset="utf-8"><style>@page{{size:A4;margin:0}} body{{margin:0;padding:22mm 18mm;font-family:"Noto Sans CJK TC",sans-serif;color:#1d1d1f}}'
             f'h1{{font-size:20pt;margin:0}} h2{{font-size:14pt;font-weight:500;margin:4px 0 6px}} p{{color:#666;font-size:9pt;margin:2px 0}}'
             f'table{{width:100%;border-collapse:collapse;margin-top:14px;font-size:11pt}} td{{padding:0 8px;height:24px}} tr:nth-child(odd){{background:#f2f2f2}} .l{{color:#2a62c9}}</style></head><body>'
             f'<h1>物理治療師國考｜詳解版</h1><h2>{FULL[key]}</h2><p>共 {len(rows)} 次考試，新到舊排列；每次考試＝原始試題 → 逐題詳解（含公告答案）。點「試題／詳解」可直接跳頁。</p>'
             f'<p>答案依考選部公告（有更正採更正答案）；詳解為輔助複習用，如與教科書或最新臨床指引有出入，請以其為準。</p><table>{lis}</table></body></html>')
    ch = f'{work}/html/cover_{key}.html'; open(ch, 'w', encoding='utf-8').write(cover)
    cp, bj = f'{work}/html/cover_{key}.pdf', f'{work}/html/cover_{key}.json'
    node_render([dict(html=ch, pdf=cp, boxes=bj)])
    cr = PdfReader(cp); assert len(cr.pages) == 1, 'cover spilled'
    boxes = json.load(open(bj)); H = float(cr.pages[0].mediabox.height)
    W = PdfWriter(); W.append(cr, outline_item='目錄')
    for c, y, n, qp, xp in rows:
        e = ents[(c, key)]
        par = W.add_outline_item(f'{y}年第{n}次', qp)
        W.append(e['q']); W.add_outline_item('試題', qp, parent=par)
        W.append(f'{work}/expl_pdf/{c}_{key}.pdf'); W.add_outline_item('詳解', xp, parent=par)
    targets = [t for c, y, n, qp, xp in rows for t in (qp, xp)]
    for (l, t, r, b), tgt in zip(boxes, targets):
        W.add_annotation(page_number=0, annotation=Link(rect=(l * 0.75, H - b * 0.75, r * 0.75, H - t * 0.75), target_page_index=tgt, fit=Fit.fit()))
    W.add_metadata({'/Title': f'物理治療師國考 {short} 詳解版'})
    out = f'{outdir}/詳解版/{key}_詳解版.pdf'; W.write(out)
    print('BOOK', key, len(rows), 'exams', page, 'pages', os.path.getsize(out) // 1024, 'KB', flush=True)
