#!/usr/bin/env python3
"""Check 1:1 structural parity between en/<file>.md and bg/<file>.md.

Python 3, standard library only.

Usage:
  python3 tools/check_parity.py                 # check every en/*.md that has a bg/ counterpart
  python3 tools/check_parity.py 01-preface.md   # check one file
  python3 tools/check_parity.py --self en       # check footnote integrity inside one folder

Checks per file pair:
  - headings: count and level sequence (#, ##, ...)
  - blocks: number of Markdown blocks (paragraphs, quotes, list items, tables, figures, code blocks)
  - footnotes: reference and definition counts, numbering sequence, refs without definitions
  - [CHECK: ...] markers: listed (allowed during drafting, but must be resolved before delivery)
Exit status is 1 if any parity error is found.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FN_REF = re.compile(r'\[\^([^\]\s]+)\](?!:)')
FN_DEF = re.compile(r'^\[\^([^\]\s]+)\]:', re.M)
CHECK = re.compile(r'\[CHECK:[^\]]*\]')
CODE = re.compile(r'(?ms)^(`{3,}).*?^\1\s*$')


def split_blocks(text):
    protected = {}

    def keep(m):
        key = '\x00CODE%d\x00' % len(protected)
        protected[key] = m.group(0)
        return key

    # protect fenced code blocks so blank lines inside them do not split blocks
    text = CODE.sub(keep, text)
    return [b for b in re.split(r'\n\s*\n', text) if b.strip()]


def block_kind(b):
    s = b.lstrip()
    if s.startswith('\x00CODE'):
        return 'code'
    m = re.match(r'(#{1,6})\s', s)
    if m:
        return 'h%d' % len(m.group(1))
    if s.startswith('>'):
        return 'quote'
    if re.match(r'([-*+]|\d+\.)\s', s):
        return 'list'
    if s.startswith('|'):
        return 'table'
    if s.startswith('!['):
        return 'figure'
    if FN_DEF.match(s):
        return 'footnote'
    return 'para'


def analyse(text):
    blocks = split_blocks(text)
    kinds = [block_kind(b) for b in blocks]
    heads = [k for k in kinds if re.fullmatch(r'h\d', k)]
    body = '\n'.join(b for b, k in zip(blocks, kinds) if k != 'footnote')
    return {
        'blocks': len(blocks),
        'kinds': kinds,
        'headings': heads,
        'refs': FN_REF.findall(body),
        'all_refs': FN_REF.findall(text),
        'defs': FN_DEF.findall(text),
        'checks': CHECK.findall(text),
    }


def footnote_problems(a, label):
    probs = []
    defs = a['defs']
    if len(defs) != len(set(defs)):
        probs.append('%s: duplicate footnote definitions' % label)
    key = lambda x: (len(x), x)
    missing = sorted(set(a['all_refs']) - set(defs), key=key)
    if missing:
        probs.append('%s: references without definition: %s' % (label, ', '.join(missing)))
    unused = sorted(set(defs) - set(a['all_refs']), key=key)
    if unused:
        probs.append('%s: definitions never referenced: %s' % (label, ', '.join(unused)))
    numeric = [d for d in defs if d.isdigit()]
    if len(numeric) == len(defs) and numeric != [str(i) for i in range(1, len(numeric) + 1)]:
        probs.append('%s: footnote definitions out of order: %s' % (label, ', '.join(defs)))
    return probs


def compare(en_path, bg_path):
    en = analyse(open(en_path, encoding='utf-8').read())
    bg = analyse(open(bg_path, encoding='utf-8').read())
    errors, notes = [], []
    if en['headings'] != bg['headings']:
        errors.append('headings differ: en %s vs bg %s' % (en['headings'], bg['headings']))
    if en['blocks'] != bg['blocks']:
        errors.append('block count differs: en %d vs bg %d' % (en['blocks'], bg['blocks']))
    else:
        diff = [(i + 1, a, b) for i, (a, b) in enumerate(zip(en['kinds'], bg['kinds'])) if a != b]
        if diff:
            errors.append('block types differ at block(s): ' + ', '.join('%d (%s/%s)' % d for d in diff[:10]))
    if len(en['refs']) != len(bg['refs']):
        errors.append('footnote reference count differs: en %d vs bg %d' % (len(en['refs']), len(bg['refs'])))
    if en['defs'] != bg['defs']:
        errors.append('footnote definitions differ: en [%s] vs bg [%s]' % (', '.join(en['defs']), ', '.join(bg['defs'])))
    errors += footnote_problems(bg, 'bg')
    if bg['checks']:
        notes.append('%d [CHECK: ...] marker(s) in bg' % len(bg['checks']))
    if en['checks']:
        notes.append('%d [CHECK: ...] marker(s) in en' % len(en['checks']))
    return errors, notes


def main(argv):
    if len(argv) >= 2 and argv[1] == '--self':
        folder = os.path.join(ROOT, argv[2] if len(argv) > 2 else 'en')
        bad = 0
        for name in sorted(os.listdir(folder)):
            if not name.endswith('.md'):
                continue
            a = analyse(open(os.path.join(folder, name), encoding='utf-8').read())
            probs = footnote_problems(a, name)
            print('%-58s blocks %4d  headings %2d  fn refs %3d  defs %3d  CHECK %2d  %s' % (
                name, a['blocks'], len(a['headings']), len(a['refs']), len(a['defs']), len(a['checks']),
                'OK' if not probs else 'PROBLEM'))
            for p in probs:
                print('    ' + p)
            bad += bool(probs)
        return 1 if bad else 0
    en_dir, bg_dir = os.path.join(ROOT, 'en'), os.path.join(ROOT, 'bg')
    names = argv[1:] or sorted(n for n in os.listdir(en_dir) if n.endswith('.md'))
    bad = checked = 0
    for name in names:
        en_path, bg_path = os.path.join(en_dir, name), os.path.join(bg_dir, name)
        if not os.path.exists(bg_path):
            print('%-58s no bg/ counterpart yet (skipped)' % name)
            continue
        checked += 1
        errors, notes = compare(en_path, bg_path)
        print('%-58s %s' % (name, 'OK' if not errors else 'MISMATCH'))
        for e in errors:
            print('    ERROR ' + e)
        for n in notes:
            print('    note  ' + n)
        bad += bool(errors)
    print('%d file(s) checked, %d with errors' % (checked, bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
