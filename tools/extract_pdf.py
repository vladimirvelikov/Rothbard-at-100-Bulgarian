#!/usr/bin/env python3
"""Extract *Rothbard at 100* (PDF) into chapter-by-chapter English Markdown.

Usage: python3 tools/extract_pdf.py [source/rothbard-100-2026-12-02.pdf]
Writes en/*.md and en/images/*.png. Standard library + PyMuPDF.
"""
import os, re, sys, json, collections
import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'source', 'rothbard-100-2026-12-02.pdf')
EN = os.path.join(ROOT, 'en')
IMG = os.path.join(EN, 'images')

# (filename, kind, first pdf page, last pdf page)
SECTIONS = [
    ('00-frontmatter.md', 'front', 1, 8),
    ('01-preface.md', 'chapter', 9, 12),
    ('02-introduction.md', 'chapter', 13, 26),
    ('03-part-one.md', 'part', 27, 28),
    ('04-ch01-hoppe-coming-of-age-with-murray.md', 'chapter', 29, 46),
    ('05-ch02-barr-the-last-lecture.md', 'chapter', 47, 50),
    ('06-ch03-dilorenzo-inspiring-courageous-intellect.md', 'chapter', 51, 56),
    ('07-ch04-french-remembering-rothbard.md', 'chapter', 57, 64),
    ('08-ch05-hulsmann-three-channels-of-asset-inflation.md', 'chapter', 65, 98),
    ('09-ch06-iglody-man-across-the-hall.md', 'chapter', 99, 108),
    ('10-ch07-jacob-mises-university-1990.md', 'chapter', 109, 116),
    ('11-ch08-kinsella-mises-rothbard-hoppe-framework.md', 'chapter', 117, 138),
    ('12-ch09-tucker-murray-rothbard-i-knew.md', 'chapter', 139, 150),
    ('13-part-two.md', 'part', 151, 152),
    ('14-ch10-ammous-ode-to-an-intellectual-hero.md', 'chapter', 153, 164),
    ('15-ch11-carpio-statelessness-and-kritarchy.md', 'chapter', 165, 176),
    ('16-ch12-chiocca-first-knight-of-libertarianism.md', 'chapter', 177, 182),
    ('17-ch13-deist-rothbards-political-genius.md', 'chapter', 183, 192),
    ('18-ch14-durr-property-rights-key-to-anarchy.md', 'chapter', 193, 200),
    ('19-ch15-fusillo-rothbard-philosopher-of-law.md', 'chapter', 201, 214),
    ('20-ch16-gabb-appreciation-from-england.md', 'chapter', 215, 228),
    ('21-ch17-howden-privatizing-entry-dissolving-borders.md', 'chapter', 229, 240),
    ('22-ch18-polleit-defense-of-extreme-apriorism.md', 'chapter', 241, 256),
    ('23-ch19-sima-one-big-liberty-master-button.md', 'chapter', 257, 264),
    ('24-ch20-taghizadegan-demystification-of-economics.md', 'chapter', 265, 274),
    ('25-appendix-rothbards-unlv-evaluation-and-syllabus.md', 'chapter', 275, 290),
    ('26-bibliography.md', 'bib', 291, 314),
    ('27-editors-and-contributors.md', 'back', 327, 332),
    ('28-about-the-property-and-freedom-society.md', 'back', 333, 335),
]

LOG = collections.defaultdict(list)


def r1(x):
    return round(x, 1)


def page_lines(page, pno):
    """Return visual lines (merged fragments on the same baseline), sorted by y."""
    frags = []
    d = page.get_text('dict')
    for b in d['blocks']:
        if b['type'] == 1:
            frags.append({'img': True, 'bbox': b['bbox'], 'y': b['bbox'][1], 'x0': b['bbox'][0]})
            continue
        for l in b['lines']:
            spans = []
            for s in l['spans']:
                t = s['text'].replace('\n', '').replace('\x07', '').replace('\t', ' ')
                if t == '':
                    continue
                spans.append({'t': t, 'font': s['font'], 'size': s['size'], 'flags': s['flags'],
                              'sup': bool(s['flags'] & 1), 'bbox': s['bbox'], 'origin': s['origin']})
            if not spans:
                continue
            frags.append({'img': False, 'bbox': l['bbox'], 'y': l['bbox'][1], 'x0': l['bbox'][0],
                          'base': spans[0]['origin'][1], 'spans': spans})
    # merge fragments sharing a baseline
    lines = []
    for f in sorted(frags, key=lambda f: (f.get('base', f['y']), f['x0'])):
        if f['img']:
            lines.append(f)
            continue
        placed = False
        for L in lines:
            if L['img']:
                continue
            big_f = max(s['size'] for s in f['spans']) >= 30
            big_L = max(s['size'] for s in L['spans']) >= 30
            if abs(L['base'] - f['base']) < 2.0 and big_f == big_L:
                L['spans'].extend(f['spans'])
                L['bbox'] = (min(L['bbox'][0], f['bbox'][0]), min(L['bbox'][1], f['bbox'][1]),
                             max(L['bbox'][2], f['bbox'][2]), max(L['bbox'][3], f['bbox'][3]))
                placed = True
                break
        if not placed:
            lines.append(f)
    for L in lines:
        if not L['img']:
            L['spans'].sort(key=lambda s: s['bbox'][0])
            L['x0'] = L['bbox'][0]
            L['x1'] = L['bbox'][2]
    lines.sort(key=lambda L: (L['bbox'][1], L['x0']))
    out = []
    for L in lines:
        L['page'] = pno
        if L['img']:
            L['kind'] = 'image'
            out.append(L)
            continue
        txt = ''.join(s['t'] for s in L['spans']).strip()
        if not txt:
            continue
        y = L['bbox'][1]
        fonts = set(s['font'] for s in L['spans'])
        if y < 55 and all(f.startswith('TrumpGothicPro-Medium') for f in fonts):
            continue  # running header
        if y > 595 and all(f.startswith('TrumpGothicPro-Medium') for f in fonts):
            continue  # bottom page number on opening pages
        nonsup = [s for s in L['spans'] if not s['sup']]
        L['size'] = r1(max((s['size'] for s in nonsup), default=L['spans'][0]['size']))
        L['text'] = txt
        L['kind'] = 'line'
        out.append(L)
    return out


def seps_of(page):
    res = []
    for dr in page.get_drawings():
        r = dr['rect']
        if r.height < 1 and 60 < r.width < 230:
            res.append((r.y0, r.width))
    return sorted(res)


def style_of(s):
    f = s['font']
    it = 'Italic' in f
    bd = 'Bold' in f
    return it, bd


def render_spans(spans, ctx):
    """Turn spans into Markdown inline text. ctx: dict for footnote label prefix."""
    # build tokens (text, italic, bold, sup, size, x0, x1)
    toks = []
    for s in spans:
        t = s['t'].replace('\u00a0', ' ').replace('\u202f', ' ').replace('\u2002', ' ')
        t = t.replace('*', '\\*')  # a literal asterisk printed in the source text
        it, bd = style_of(s)
        toks.append([t, it, bd, s['sup'], s['size'], s['bbox'][0], s['bbox'][2]])
    # merge adjacent tokens with same style
    merged = []
    for tk in toks:
        if merged and merged[-1][1:4] == tk[1:4]:
            merged[-1][0] += tk[0]
            merged[-1][6] = tk[6]
        else:
            merged.append(list(tk))
    out = ''
    for idx, (t, it, bd, sup, size, x0, x1) in enumerate(merged):
        if sup and size < 6.5 and re.fullmatch(r'\s*\d+\s*', t):
            n = t.strip()
            lab = ctx.get('fnprefix', '') + n
            ctx.setdefault('refs', []).append(lab)
            out = out.rstrip(' ') + f'[^{lab}]'
            continue
        if sup:
            # ordinal suffix like 20th, 2nd
            out += t.strip()
            if idx + 1 < len(merged) and merged[idx + 1][0][:1].isalnum() and not t.endswith(' '):
                out += ' '  # space lost after a superscript ordinal (e.g. '21st century')
            continue
        lead = t[:len(t) - len(t.lstrip())]
        trail = t[len(t.rstrip()):]
        core = t.strip()
        if not core:
            out += t
            continue
        # move punctuation that is inside emphasis out? keep as is
        if bd and it:
            core = f'***{core}***'
        elif bd:
            core = f'**{core}**'
        elif it:
            core = f'*{core}*'
        out += lead + core + trail
    return out


def _url_break(res, p):
    """True if res ends inside a URL that continues on the next line."""
    m = None
    for mm in re.finditer(r'https?://\S*', res):
        m = mm
    if res.endswith('www.'):
        return True
    if m is None or m.end() != len(res):
        return False
    url = m.group(0).rstrip('*')
    if url.endswith(('-', '/', '_', '=', '&', '?')):
        return True
    # break after a dot inside the host or path, e.g. 'https://mises.' + 'org/...'
    if url.endswith('.') and re.match(r'[a-z0-9]', p) and not p.startswith('——'):
        return True
    # break in the middle of a URL token, e.g. '...The%20' + 'Constitution%20of%20Liberty.pdf'
    first = p.split(' ')[0] if p else ''
    if first and ('%' in url[-12:] or '%' in first or first[0].isdigit()) and \
            re.fullmatch(r'[A-Za-z0-9%_\-./=&?#+~;:]*', first) and ('/' in url or '%' in url):
        return True
    return False


def join_lines(parts):
    """Join rendered lines of one paragraph, fixing line-break hyphenation."""
    res = ''
    for p in parts:
        p = p.strip()
        if not res:
            res = p
            continue
        if res.startswith('> ') and p.startswith('> '):
            p = p[2:]
        m = re.search('\u00ad(\\**)$', res)
        if m:
            # soft hyphen = line-break hyphenation: drop it and join without space
            k = m.group(1)
            if k and p.startswith(k) and not p.startswith(k + '*') if len(k) == 1 else (k and p.startswith(k)):
                p = p[len(k):]
                res = res[:m.start()] + p
            else:
                res = res[:m.start()] + k + p
        elif _url_break(res, p):
            res += p  # URL broken across lines
        else:
            res += ' ' + p
    res = res.replace('\u00ad', '')
    if res.startswith('> '):
        res = '> ' + res[2:].replace(' > ', ' ')
    return res


def tidy(s):
    s = re.sub(r'[ \t]+', ' ', s)
    # merge emphasis split across style-run boundaries: "*a* *b*" -> "*a b*"
    prev = None
    while prev != s:
        prev = s
        s = re.sub(r'(?<!\*)\*([^*]+)\* \*([^*]+)\*(?!\*)', r'*\1 \2*', s)
        s = re.sub(r'(?<!\*)\*\*([^*]+)\*\* \*\*([^*]+)\*\*(?!\*)', r'**\1 \2**', s)
    s = s.replace('****', '')
    # emphasis broken by a line-break hyphenation: "*Untersu*chungen zur Grundlegung*"
    prev = None
    while prev != s:
        prev = s
        s = re.sub(r'(?<=[^\W\d_])\*(?!\*)(?=[^\W\d_])', '', s)
    return s.strip()


def is_allcaps(t):
    letters = [c for c in t if c.isalpha()]
    return len(letters) >= 3 and all(c.isupper() for c in letters)


def classify_chapter(doc, first, last, name):
    """Return list of elements: dicts with kind, lines, page."""
    body = []      # body-area lines in reading order, tagged
    notes = []     # footnote-area lines in reading order, tagged
    odd = first % 2 == 1
    for pno in range(first, last + 1):
        page = doc[pno - 1]
        lines = page_lines(page, pno)
        seps = seps_of(page)
        # footnote separators are 72 pt (normal) or 216 pt (continuation) wide;
        # table rules and chart gridlines have other widths
        seps = [(y, w) for y, w in seps if abs(w - 72) < 3 or abs(w - 216) < 3]
        ml = 63 if pno % 2 == 1 else 45
        # footnote area starts at first separator; if none, at first 9pt line below body
        fn_top = None
        if seps:
            fn_top = seps[0][0]
        else:
            nine = [L for L in lines if L['kind'] == 'line' and 8.5 <= L['size'] <= 9.2 and L['bbox'][1] > 60]
            if pno in (75, 92):
                nine = []  # table pages: 9 pt text is table content, no footnotes
            if nine:
                fn_top = nine[0]['bbox'][1] - 3
        sep_long = [y for y, w in seps if w > 150]
        short = [y for y, w in seps if abs(w - 72) < 3]
        bio_top = short[1] if len(short) >= 2 else None
        bio_pages_next = False
        for L in lines:
            L['ml'] = ml
            y = L['bbox'][1]
            if L['kind'] == 'image':
                w = L['bbox'][2] - L['bbox'][0]
                h = L['bbox'][3] - L['bbox'][1]
                if w < 60 and h < 30:
                    L['zone'] = 'body'
                    L['role'] = 'ornament'
                    body.append(L)
                else:
                    L['zone'] = 'body'
                    L['role'] = 'figure'
                    body.append(L)
                continue
            yc = (L['bbox'][1] + L['bbox'][3]) / 2
            if fn_top is not None and yc > fn_top:
                L['bio'] = bio_top is not None and yc > bio_top
                L['after_gap'] = False
                notes.append(L)
            else:
                body.append(L)
        # mark continuation separators? not needed
    return body, notes


TABLE_PAGES = {75, 92}
TABLES = {
    75: [
        ['', 'I', 'II', 'III', 'IV'],
        ['Gross revenue', '110M€', '110M€', '110M€', '110M€'],
        ['Business spending', '100M€', '100M€', '100M€', '100M€'],
        ['Operational net revenue', '10M€', '10M€', '10M€', '10M€'],
        ['Operational ROI', '10%', '10%', '10%', '10%'],
        ['Equity capital', '100M€', '40M€', '10M€', '1M€'],
        ['Debt', '0', '60M€', '90M€', '99M€'],
        ['Debt costs', '5%', '5%', '5%', '5%'],
        ['Debt service', '0', '3M€', '4,5M€', '5M€'],
        ['Net revenue after debt service', '10M€', '7M€', '5,5M€', '5M€'],
        ['ROE', '10%', '17,5%', '55%', '500%'],
    ],
    92: [
        ['', 'USA (II/2024)', '', 'UK (2021)', '', 'Eurozone (2024)', '', 'Japan (2022)', ''],
        ['', 'Bn$', '%', 'Bn£', '%', 'B€', '%', 'Tr¥', '%'],
        ['GDP', '29.017', '100', '2.285', '100', '14.970', '100', '552', '100'],
        ['All assets', '184.526', '636', '13.759', '602', '72.831', '487', '3.236', '586'],
        ['Non-financial assets', '61.288', '211', '7.088', '310', '42.353', '283', '1.205', '218'],
        ['Financial assets', '123.238', '425', '6.671', '292', '30.478', '204', '2.030', '368'],
        ['Financial obligations', '20.729', '71', '2.139', '94', '8.875', '59', '381', '69'],
    ],
}


def md_table(rows):
    out = ['| ' + ' | '.join(rows[0]) + ' |', '|' + '---|' * len(rows[0])]
    for r in rows[1:]:
        out.append('| ' + ' | '.join(r) + ' |')
    return '\n'.join(out)


def render_line(L, ctx):
    return render_spans(L['spans'], ctx)


def fn_label_start(L):
    """If line starts a footnote definition, return its number."""
    sp = L['spans']
    if sp and r1(sp[0]['size']) in (6.0,) and re.fullmatch(r'\d+', sp[0]['t'].strip()):
        return sp[0]['t'].strip()
    if sp and re.match(r'^\d+\u2002', sp[0]['t']):
        return re.match(r'^(\d+)\u2002', sp[0]['t']).group(1)
    return None


def build_body(doc, body, ctx, images_done):
    elems = []  # (type, text)
    para = None  # dict: type, lines, ...
    pending_dropcap = ''
    drop_bottom = -1
    drop_page = -1
    title_lines = []
    state = {'title_done': False, 'author_done': False, 'started': False}

    def flush():
        nonlocal para
        if para is None:
            return
        text = tidy(join_lines(para['lines']))
        if text:
            elems.append((para['type'], text))
        para = None

    prev = None
    i = 0
    n = len(body)
    while i < n:
        L = body[i]
        if L['kind'] == 'image':
            flush()
            if L['role'] == 'ornament':
                elems.append(('break', '* * *'))
            else:
                pno = L['page']
                fn = f'images/p{pno}-figure.png'
                pix = doc[pno - 1].get_pixmap(dpi=200, clip=pymupdf.Rect(L['bbox']))
                pix.save(os.path.join(EN, fn))
                # collect caption lines (8 pt) that follow
                caps = []
                j = i + 1
                while j < n and body[j]['kind'] == 'line' and body[j]['page'] == pno and body[j]['size'] == 8.0:
                    caps.append(render_line(body[j], ctx))
                    j += 1
                cap = ' — '.join(tidy(c) for c in caps)
                elems.append(('figure', f'![{cap.replace(chr(42), "")}]({fn})' + (f'\n\n*{cap}*' if cap else '')))
                i = j - 1
            prev = L
            i += 1
            continue
        size = L['size']
        txt = L['text']
        ml = L['ml']
        if L['page'] in TABLE_PAGES and (size in (9.0,) or (size == 10.0) or (size == 8.0)):
            flush()
            if L['page'] not in images_done:
                images_done.add(L['page'])
                elems.append(('table', md_table(TABLES[L['page']])))
            elif size == 8.0:
                caps = [txt]
                j = i + 1
                while j < n and body[j]['kind'] == 'line' and body[j]['page'] == L['page'] and body[j]['size'] == 8.0:
                    caps.append(body[j]['text'])
                    j += 1
                elems.append(('caption', '*' + ' — '.join(caps) + '*'))
                i = j - 1
            prev = L
            i += 1
            continue
        if size == 8.0 and L['page'] == 66 and txt.startswith('Figure 1'):
            flush()
            fn = 'images/p66-figure.png'
            pix = doc[65].get_pixmap(dpi=200, clip=pymupdf.Rect(45, 408, 380, 580))
            pix.save(os.path.join(EN, fn))
            caps = [render_line(L, ctx)]
            j = i + 1
            while j < n and body[j]['kind'] == 'line' and body[j]['page'] == 66 and body[j]['size'] == 8.0:
                caps.append(render_line(body[j], ctx))
                j += 1
            cap = ' — '.join(tidy(c) for c in caps)
            elems.append(('figure', f'![{cap.replace(chr(42), "")}]({fn})' + '\n\n*' + cap + '*'))
            i = j - 1
            prev = L
            i += 1
            continue
        if size == 8.0:
            # caption of a figure that is not an image (shouldn't happen) 
            flush()
            elems.append(('caption', '*' + txt + '*'))
            prev = L
            i += 1
            continue
        if size in (6.8, 7.4):
            prev = L
            i += 1
            continue  # chart axis labels (kept inside the figure image)
        if size == 17.0:
            flush()
            prev = L
            i += 1
            continue  # chapter number ornament "— 1 —"
        if size == 20.0:
            title_lines.append(txt)
            prev = L
            i += 1
            continue
        if size == 12.0 and not state['author_done']:
            flush()
            t = ' '.join(title_lines).replace('\u00ad', '')
            t = re.sub(r'\s+', ' ', t).strip()
            elems.append(('title', t))
            elems.append(('author', txt.strip()))
            state['author_done'] = True
            prev = L
            i += 1
            continue
        if size == 12.0 and all(('Bold' in s['font'] and 'Italic' in s['font']) for s in L['spans']) \
                and txt.strip() in ('Mises', 'Rothbard', 'Hoppe'):
            flush()
            elems.append(('h2', txt.strip()))
            prev = L
            i += 1
            continue
        if size == 12.0:
            # memo header lines in appendix
            flush()
            elems.append(('center', txt.strip()))
            prev = L
            i += 1
            continue
        if size >= 30:
            pending_dropcap = ''.join(s['t'] for s in L['spans']).lstrip()  # keeps a trailing space when the drop cap is a whole word ('I ')
            drop_bottom = L['bbox'][3]
            drop_page = L['page']
            prev = L
            i += 1
            continue
        r = render_line(L, ctx)
        if pending_dropcap:
            r = pending_dropcap + r.lstrip()
            pending_dropcap = ''
            flush()
            para = {'type': 'p', 'lines': [r]}
            prev = L
            i += 1
            continue
        # classify line type
        if size == 12.0:
            pass
        boldital = all(('Bold' in s['font'] and 'Italic' in s['font']) for s in L['spans'])
        if size == 12.0 and boldital:
            pass
        if boldital and size in (11.5, 12.0) and not is_allcaps(txt):
            flush()
            if txt.strip() in ('Mises', 'Rothbard', 'Hoppe'):
                elems.append(('h2', tidy(r).strip('*')))
            else:
                elems.append(('center', tidy(r)))
            prev = L
            i += 1
            continue
        if size == 11.5 and is_allcaps(txt) and not txt.startswith('—'):
            if para is None or para['type'] != 'h2':
                flush()
                para = {'type': 'h2', 'lines': [r]}
            else:
                para['lines'].append(r)
            prev = L
            i += 1
            continue
        if size == 11.5 and re.fullmatch(r'\d', txt.strip()) and L['x0'] > 150:
            flush()
            elems.append(('h2', txt.strip()))
            prev = L
            i += 1
            continue
        if para is not None and para['type'] == 'h2':
            flush()
        if txt.strip().startswith('•'):
            flush()
            para = {'type': 'li', 'lines': [re.sub(r'^•\s*', '', r.strip())]}
            prev = L
            i += 1
            continue
        quote = size == 10.0
        # epigraph: italic 11.5 lines placed before the chapter text starts, right aligned
        ltype = 'quote' if quote else 'p'
        if para is not None and para['type'] == 'li' and L['x0'] > ml + 28 and size == 11.5:
            para['lines'].append(r)  # continuation line of a bullet item (hanging indent)
            prev = L
            i += 1
            continue
        if para is not None and para['type'] == 'li':
            flush()
        if False:
            para['lines'].append(r)
            prev = L
            i += 1
            continue
        new = False
        if para is None:
            new = True
        elif para['type'] != ltype:
            new = True
        else:
            indented = L['x0'] > ml + 10
            if indented and L['page'] == drop_page and L['bbox'][1] < drop_bottom - 2:
                indented = False  # lines beside a drop cap are indented by the drop cap
            gap = None
            if prev is not None and prev['kind'] == 'line' and prev['page'] == L['page']:
                gap = L['bbox'][1] - prev['bbox'][1]
            if quote:
                if gap is not None and gap > 18:
                    new = True
                elif prev is not None and prev['page'] != L['page'] and prev['kind']=='line' and prev['size']==10.0 \
                        and L['x0'] > prev['x0'] + 6:
                    new = True  # quote paragraph continuing onto a new page starts further indented
            else:
                if indented:
                    new = True
                elif gap is not None and gap > 18:
                    new = True
                elif prev is not None and prev['page'] != L['page'] and indented:
                    new = True
        if new:
            flush()
            para = {'type': ltype, 'lines': [r]}
        else:
            para['lines'].append(r)
        prev = L
        i += 1
    flush()
    return elems


def build_notes(notes, ctx):
    """Group footnote-area lines into footnote definitions and unnumbered notes (author bios,
    continuation paragraphs). Returns list of (label or None, [paragraph strings])."""
    out = []
    cur = None
    prev = None

    def flush_para():
        if cur is not None and cur['lines']:
            cur['paras'].append(tidy(join_lines(cur['lines'])))
            cur['lines'] = []

    for L in notes:
        if L['kind'] != 'line':
            continue
        ml = L['ml']
        num = fn_label_start(L)
        spans = L['spans']
        if num is not None:
            if r1(spans[0]['size']) in (6.0,) and re.fullmatch(r'\d+', spans[0]['t'].strip()):
                spans = spans[1:]
            else:
                spans = [dict(spans[0], t=re.sub(r'^\d+\u2002', '', spans[0]['t']))] + list(spans[1:])
        r = render_spans(spans, ctx).strip()
        gap = None
        if prev is not None and prev['page'] == L['page']:
            gap = L['bbox'][1] - prev['bbox'][1]
        quote = L['x0'] >= ml + 12
        if num is not None:
            flush_para()
            cur = {'label': num, 'paras': [], 'lines': [r], 'quote': False, 'bio': False}
            out.append(cur)
        else:
            bio = bool(L.get('bio'))
            indented_fn = (ml + 6 <= L['x0'] < ml + 12)
            if indented_fn and prev is not None and prev['text'].rstrip().endswith(':'):
                indented_fn = False  # wrapped line after a colon, not a new paragraph
            newnote = False
            cross_page = prev is not None and prev['page'] != L['page']
            if cur is None:
                newnote = True
            elif bio and not cur.get('bio'):
                newnote = True
            elif (not bio) and cur.get('bio') and not cross_page:
                newnote = True
            elif cross_page:
                newnote = False
            elif gap is not None and gap > 18 and not quote and not indented_fn:
                newnote = True
            if newnote:
                flush_para()
                cur = {'label': None, 'paras': [], 'lines': [], 'quote': quote, 'bio': bio}
                out.append(cur)
                if quote:
                    cur['lines'].append('> ' + r)
                else:
                    cur['lines'].append(r)
            else:
                if bio:
                    cur['bio'] = True
                if quote != cur.get('quote', False):
                    flush_para()
                    cur['quote'] = quote
                    cur['lines'].append(('> ' + r) if quote else r)
                elif quote:
                    deeper = (cross_page and prev is not None and prev['kind']=='line'
                              and L['x0'] > prev['x0'] + 6)
                    if (indented_or_gap(L, prev, ml, gap) and not cross_page) or deeper:
                        flush_para()
                    cur['lines'].append('> ' + r)
                elif indented_fn and not cross_page:
                    flush_para()
                    cur['lines'].append(r)
                elif gap is not None and gap > 14 and bio:
                    flush_para()
                    cur['lines'].append(r)
                else:
                    cur['lines'].append(r)
        prev = L
    flush_para()
    return out


def indented_or_gap(L, prev, ml, gap):
    if gap is not None and gap > 16:
        return True
    if prev is not None and L['x0'] > prev['x0'] + 6:
        return True
    return False


SRC_NOTE = ("Extracted from the free PDF *Rothbard at 100: A Tribute and Assessment*, "
            "Stephan Kinsella and Hans-Hermann Hoppe, eds. (Papinian Press and The Saif House, 2026), "
            "CC BY 4.0. ")


def title_case(t):
    small = {'a', 'an', 'the', 'and', 'of', 'in', 'on', 'to', 'for', 'with', 'as', 'at', 'by', 'from', 'or'}
    words = t.lower().split(' ')
    out = []
    for i, w in enumerate(words):
        if not w:
            out.append(w); continue
        # keep acronyms
        if w.upper() == w and len(w) > 1 and w.isalpha() and w in ('unlv',):
            out.append(w.upper()); continue
        if i > 0 and w in small:
            out.append(w); continue
        # capitalize first letter, and letter after opening quote/parenthesis
        w2 = ''
        cap = True
        for ch in w:
            if cap and ch.isalpha():
                w2 += ch.upper(); cap = False
            else:
                w2 += ch
                if ch in '“"(-—/':
                    cap = True
        out.append(w2)
    return ' '.join(out)


def fmt_note_paras(paras):
    res = []
    for p in paras:
        if p.startswith('> '):
            res.append('> ' + p[2:])
        else:
            res.append(p)
    return '\n    >\n    '.join(res) if all(p.startswith('>') for p in res) else '\n    '.join(
        ('    ' + x if False else x) for x in res)


def emit_chapter(doc, name, first, last):
    body, notes = classify_chapter(doc, first, last, name)
    ctx = {}
    els = build_body(doc, body, ctx, set())
    fn_lines = [L for L in notes if not L.get('bio')]
    bio_lines = [L for L in notes if L.get('bio')]
    fns = build_notes(fn_lines, ctx)
    bios = [f for f in fns if f['label'] is None] + build_notes(bio_lines, ctx)
    fns = [f for f in fns if f['label'] is not None]
    out = []
    for typ, text in els:
        if typ == 'title':
            out.append('# ' + fix_heading(title_case(text)))
        elif typ == 'author':
            out.append(text)
        elif typ == 'h2':
            out.append('## ' + (text if text.isdigit() else fix_heading(title_case(text))))
        elif typ == 'center':
            out.append(text)
        elif typ == 'p':
            out.append(text)
        elif typ == 'quote':
            out.append('\n'.join('> ' + x for x in text.split('\n')))
        elif typ == 'li':
            out.append('- ' + text)
            if out and len(out) > 1 and out[-2].lstrip(chr(0)).startswith('- '):
                out[-1] = '\x00' + out[-1]  # marker: join with previous list item by single newline
        elif typ in ('break', 'figure', 'table', 'caption'):
            out.append(text)
    if bios:
        paras = []
        for b in bios:
            paras.extend(b['paras'])
        out.append('*[Author note (unnumbered, printed at the foot of the opening page):]*\n\n' + '\n\n'.join(paras))
    for f in fns:
        out.append(f"[^{f['label']}]: " + fmt_note_paras(f['paras']))
    return '\n\n'.join(out).replace('\n\n\x00', '\n') + '\n', els, fns, bios, ctx


ROMAN = {'Ii': 'II', 'Iii': 'III', 'Iv': 'IV', 'Vi': 'VI', 'Vii': 'VII', 'Viii': 'VIII', 'Ix': 'IX'}


def fix_heading(t):
    t = t.replace('Unlv', 'UNLV')
    t = re.sub(r': an ', ': An ', t)
    t = re.sub(r': the ', ': The ', t)
    t = re.sub(r'\b(Ii|Iii|Iv|Vi|Vii|Viii|Ix)\b', lambda m: ROMAN[m.group(1)], t)
    t = re.sub(r'(\d+\.|\b[IVX]+\.) the ', r'\1 The ', t)
    return t


def plain_lines(doc, first, last):
    out = []
    for pno in range(first, last + 1):
        for L in page_lines(doc[pno - 1], pno):
            if L['kind'] == 'line':
                L['ml'] = 63 if pno % 2 == 1 else 45
                out.append(L)
    return out


def emit_bibliography(doc):
    ctx = {}
    entries = []
    entries_sub = []
    cur = None
    prev = None
    for L in plain_lines(doc, 291, 314):
        ml = L['ml']
        r = render_line(L, ctx).strip()
        if cur is None or L['x0'] < ml + 6 or L['text'].lstrip().startswith('——'):
            cur = [r]
            entries.append(cur)
            cur_sub = L['x0'] >= ml + 6
            entries_sub.append(cur_sub)
        else:
            cur.append(r)
        prev = L
    body = []
    for e, sub in zip(entries, entries_sub):
        t = tidy(join_lines(e))
        if t.startswith('— BIBLIOGRAPHY —'):
            continue
        body.append(('    ' + t) if sub else t)  # indented sub-entries (chapters within a book)
    return '# Bibliography\n\n' + '\n\n'.join(body) + '\n', len(body), ctx


def emit_back(doc, first, last, title):
    ctx = {}
    paras = []
    cur = []
    prev = None
    for L in plain_lines(doc, first, last):
        if L['size'] == 17.0:
            continue  # section ornament "— EDITORS —"
        if prev is not None and prev['page'] == L['page'] and L['bbox'][1] - prev['bbox'][1] > 24 and cur:
            paras.append(cur); cur = []
        elif prev is not None and prev['page'] != L['page'] and L['x0'] > L['ml'] + 10 and cur and False:
            pass
        cur.append((L, render_line(L, ctx).strip()))
        prev = L
    if cur:
        paras.append(cur)
    out = []
    for p in paras:
        lines = [r for _, r in p]
        sizes = [L['size'] for L, _ in p]
        text = tidy(join_lines(lines))
        if all(s == 10.0 for s in sizes):
            # centered list lines or block quote: keep each line separate if centered
            xs = [round(L['x0']) for L, _ in p]
            if len(set(xs)) > 1 or (p[0][0]['x0'] > 100):
                out.append('\n'.join(tidy(x) for x in lines) if p[0][0]['x0'] > 100 and len(set(xs)) > 1 else text)
            else:
                out.append('\n'.join('> ' + tidy(x) for x in lines))
        else:
            out.append(text)
    return '# ' + title + '\n\n' + '\n\n'.join(out) + '\n'


def emit_front(doc):
    ctx = {}
    parts = []
    # title page
    parts.append('# Rothbard at 100\n\n## A Tribute and Assessment\n\nEdited by\n\nStephan Kinsella and Hans-Hermann Hoppe')
    # copyright page: keep line structure
    cp = [tidy(render_line(L, ctx)) for L in plain_lines(doc, 4, 4)]
    fixed = []
    i = 0
    while i < len(cp):
        t = cp[i]
        if t.startswith('ISBN'):
            # join label with number on same visual line (merged already?) 
            fixed.append(t)
        else:
            fixed.append(t)
        i += 1
    parts.append('## Copyright Page\n\n' + '\n\n'.join(fixed))
    return parts


if __name__ == '__main__':
    pass


def _ital(L):
    return all('Italic' in s['font'] for s in L['spans'])


def emit_frontmatter(doc):
    ctx = {}
    out = ['# Rothbard at 100', '*A Tribute and Assessment*', 'Edited by  \nStephan Kinsella and Hans-Hermann Hoppe']
    cp = plain_lines(doc, 4, 4)
    paras = []
    cur = []
    prev = None
    for L in cp:
        if prev is not None and L['bbox'][1] - prev['bbox'][1] > 16 and cur:
            paras.append(cur); cur = []
        cur.append(tidy(render_line(L, ctx)))
        prev = L
    paras.append(cur)
    cpmd = []
    for p in paras:
        if p[0].startswith('ISBN'):
            cpmd.append('  \n'.join(p))
        else:
            cpmd.append(tidy(join_lines(p)))
    out.append('## Copyright Page\n\n' + '\n\n'.join(cpmd))
    # dedication
    dl = plain_lines(doc, 5, 5)
    ded = [tidy(render_line(L, ctx)) for L in dl[:2]]
    names = [tidy(render_line(L, ctx)) for L in dl[2:16]]
    thanks = [tidy(render_line(L, ctx)).strip('*') for L in dl[16:] if not _ital(L)]
    out.append('## Dedication\n\n' + ' '.join(ded) + '\n\n' + '  \n'.join(names) + '\n\n*Special thanks*\n\n' + '  \n'.join(thanks))
    # contents
    toc = []
    pending = None
    for L in plain_lines(doc, 7, 8):
        t = tidy(render_line(L, ctx)).replace('\x07', '').strip()
        if L['size'] == 22.0:
            toc.append('# Contents')
            continue
        if L['size'] == 17.0:
            toc.append('**' + t.strip('*') + '**')
            continue
        if _ital(L):
            toc.append('  \n*' + t.strip('*') + '*')
            continue
        t = re.sub(r'\.{3,}\s*', ' … ', t)
        t = re.sub(r'\s+', ' ', t).strip()
        if pending is not None:
            pending += ' ' + t
            if '…' in t:
                toc.append(pending); pending = None
            continue
        if '…' not in t:
            pending = t
            continue
        toc.append(t)
    # join title lines and author lines: toc items separated by blank lines
    res = []
    for item in toc:
        if item.startswith('  \n*') and res:
            res[-1] = res[-1] + item
        else:
            res.append(item)
    out.append('\n\n'.join(res) + '\n\n*[The page numbers in this Contents list are the English print edition’s page numbers. They are kept only as a record of the source; the Bulgarian edition’s contents page numbers must be rebuilt from the final Bulgarian layout.]*')
    return '\n\n'.join(out) + '\n'


def emit_part(doc, pno):
    t = [L['text'] for L in plain_lines(doc, pno, pno)][0]
    return '# ' + t.strip().title() + '\n'


def emit_bios(doc, first, last, title, split_contributors=False):
    ctx = {}
    blocks = []  # (heading or None, [lines])
    cur = []
    prev = None
    heads = []
    items = []
    for L in plain_lines(doc, first, last):
        if L['size'] == 17.0:
            if cur:
                items.append(('para', cur)); cur = []
            items.append(('head', L['text'].strip(' —-')))
            prev = None
            continue
        cross = prev is not None and prev['page'] != L['page']
        if cross and prev['size'] == 10.0 and L['size'] == 10.0:
            cross = False  # block quote continuing on the next page
        if prev is not None and (cross or (prev['page'] == L['page'] and L['bbox'][1] - prev['bbox'][1] > 24)):
            if cur:
                items.append(('para', cur)); cur = []
        cur.append(L)
        prev = L
    if cur:
        items.append(('para', cur))
    out = []
    for kind, val in items:
        if kind == 'head':
            out.append('# ' + fix_heading(title_case(val)))
        else:
            lines = val
            paras = []
            p = []
            quote = None
            for L in lines:
                q = L['size'] == 10.0
                if quote is None:
                    quote = q
                if (q != quote and p) or (not q and L['x0'] > L['ml'] + 10):
                    paras.append((quote, p)); p = []
                quote = q
                p.append(tidy(render_line(L, ctx)))
            paras.append((quote, p))
            for q, p in paras:
                text = tidy(join_lines(p))
                out.append('\n'.join('> ' + x for x in [text]) if q else text)
    return '\n\n'.join(out) + '\n'


def insert_appendix_ocr(md):
    """After each appendix scan image, add the OCR draft (unverified) in a fenced block."""
    def rep(m):
        pno = m.group(1)
        path = os.path.join(EN, 'appendix-ocr', 'p' + pno + '.txt')
        if not os.path.exists(path):
            return m.group(0)
        txt = open(path, encoding='utf-8').read().strip()
        fence = chr(96) * 3
        return (m.group(0) + '\n\n*[CHECK: OCR draft of the scanned page above, produced automatically '
                'with Tesseract; not verified against the scan. Translate from the image.]*\n\n' + fence + 'text\n'
                + txt + '\n' + fence)
    return re.sub(r'!\[\]\(images/p(\d+)-figure\.png\)', rep, md)


def main():
    doc = pymupdf.open(PDF)
    os.makedirs(EN, exist_ok=True)
    for name, kind, first, last in SECTIONS:
        if kind == 'chapter':
            md, els, fns, bios, ctx = emit_chapter(doc, name, first, last)
            if name.startswith('25-'):
                md = insert_appendix_ocr(md)
        elif kind == 'front':
            md = emit_frontmatter(doc)
        elif kind == 'part':
            md = emit_part(doc, first)
        elif kind == 'bib':
            md = emit_bibliography(doc)[0]
        elif kind == 'back':
            md = emit_bios(doc, first, last, name)
        else:
            continue
        with open(os.path.join(EN, name), 'w', encoding='utf-8') as f:
            f.write(md)
    print('written')


main()
