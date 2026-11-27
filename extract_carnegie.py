# -*- coding: utf-8 -*-
"""Extract Andrew Carnegie, *The Gospel of Wealth* (Carnegie Corporation of New York, 2017).

The PDF is born-digital, not a scan: the body is set in Georgia 9.5pt, so the text
layer is exact and the work is all layout. From pymupdf line geometry:
  * body text sits at the page's left margin (54pt on odd pages, 36pt on even);
    block quotations are indented 18pt past it, verse further still
  * paragraphs are separated by a blank line (a 28pt line step instead of 14pt),
    not by an indent; across a page break, a paragraph ends when the page's last
    line is short and closes a sentence
  * pull quotes (Georgia-Italic 12/18pt), running heads, page numbers and the
    section titles (MuseoSlab) are set in other faces and are dropped by font
  * the opening 'T' of each part is a drop-cap graphic and is restored
  * small caps (Georgia-SC700) are the lowercase of 'North American Review' and
    rejoin with their capital
The 2017 edition's endnotes and 'About Andrew Carnegie' are not part of the essay
and are left out.

Usage: python extract_carnegie.py   ->  carnegie_clean.json
"""

import fitz, re, json, html
from collections import Counter

PDF = 'carnegie_gospel_of_wealth.pdf'
OUT = 'carnegie_clean.json'
SOURCE_URL = ('https://media.carnegie.org/filer_public/0a/e1/'
              '0ae166c5-fca3-4adf-82a7-74c0534cd8de/gospel_of_wealth_2017.pdf')

PARTS = [('I', 'Wealth', range(6, 21)),
         ('II', 'The Best Fields for Philanthropy', range(21, 43))]
BODY_FONTS = {'Georgia', 'Georgia-Italic', 'Georgia-SC700'}
FIELDS = ('FIRST', 'SECOND', 'THIRD', 'FOURTH', 'FIFTH', 'SIXTH', 'SEVENTH')

# Posts: (part, first words of the paragraph that opens the post, title).
POSTS = [
    ('I', 'The problem of our age', 'Wealth, I: The Law of Competition'),
    ('I', 'There are but three modes', 'Wealth, II: The Three Modes of Disposal'),
    ('II', 'The reception given', 'The Best Fields for Philanthropy, I: A Reply to Critics'),
    ('II', 'FIRST', 'The Best Fields for Philanthropy, II: Universities and Libraries'),
    ('II', 'THIRD', 'The Best Fields for Philanthropy, III: Hospitals, Parks and Halls'),
    ('II', 'SIXTH', 'The Best Fields for Philanthropy, IV: Baths, Churches and the Gospel'),
]

d = fitz.open(PDF)


def page_lines(pno):
    """Body-type lines of a page, top to bottom: (y, x, x1, html_text)."""
    out = []
    for b in d[pno].get_text('dict')['blocks']:
        for l in b.get('lines', []):
            spans = [s for s in l['spans'] if s['text'].strip() or s['text'] == ' ']
            # Every span must be body face and size (plus the field run-in heads).
            if not any(s['text'].strip() for s in spans):
                continue
            if not all((s['font'] in BODY_FONTS and abs(s['size'] - 9.5) < .3)
                       or (s['font'] == 'Futura-Book' and s['text'].strip() in FIELDS)
                       or (s['font'] == 'Georgia-SC700')
                       or not s['text'].strip() for s in spans):
                continue
            parts = []
            for s in spans:
                t = html.escape(s['text'], quote=False)
                if s['font'] == 'Georgia-Italic' and t.strip():
                    lead, core, trail = re.match(r'^(\s*)(.*?)(\s*)$', t).groups()
                    t = f'{lead}<em>{core}</em>{trail}'
                elif s['font'] == 'Georgia-SC700':
                    t = t.lower()
                elif s['font'] == 'Futura-Book':
                    t = f'<strong>{t.strip().capitalize()}</strong>'
                parts.append(t)
            text = re.sub(r'\s+', ' ', ''.join(parts)).strip()
            out.append((l['bbox'][1], l['bbox'][0], l['bbox'][2], text))
    out.sort()
    return out


# ---------------------------------------------------------------- blocks
def line_ends_par(line):
    return line[2] < 270 and re.search(r'[.?!:”]$', line[3]) is not None


def blocks_of(pages):
    """Paragraph and quotation blocks: [kind, [lines]] with kind in p/quote/verse."""
    blocks = []
    prev_y, prev_kind = None, None
    for pno in pages:
        lines = page_lines(pno)
        margin = Counter(round(x) for _, x, _, _ in lines).most_common(1)[0][0]
        for i, (y, x, x1, t) in enumerate(lines):
            if i == 0 and x > margin + 100:           # the drop-cap line
                t, x = 'T' + t, margin
            indent = x - margin
            kind = 'verse' if indent > 40 else 'quote' if indent > 10 else 'p'
            if i == 0:
                # Page break: carry on the block unless the last page's final
                # line was short and ended a sentence.
                new = prev_kind != kind or ends_par
            else:
                gap = y - prev_y
                # A blank line (28pt step) is a paragraph break; a wider gap is a
                # pull quote set into the column, which breaks only a paragraph
                # that had already ended.
                new = kind != prev_kind or (18 < gap < 40) or \
                    (gap >= 40 and line_ends_par(lines[i - 1]))
            if kind == 'verse' and prev_kind == 'quote' and y - prev_y < 18:
                new = False                          # verse continues a quotation
            if kind in ('verse', 'quote') and blocks and blocks[-1][0] in ('verse', 'quote') \
                    and y - prev_y < 18:
                new = False
            if new or not blocks:
                blocks.append([kind, []])
            elif kind == 'verse':
                blocks[-1][0] = 'verse'
            blocks[-1][1].append(t)
            prev_y, prev_kind = y, ('quote' if kind == 'verse' else kind)
        ends_par = line_ends_par(lines[-1])
        prev_kind = 'quote' if blocks[-1][0] in ('quote', 'verse') else 'p'
    return blocks


# Line-end hyphens that belong to the word (everything else is a break and joins up).
TRUE_HYPHENS = set()


def join_lines(lines, keep_breaks=False):
    out = lines[0]
    for nxt in lines[1:]:
        m = re.search(r'(\w+)-$', out)
        if m and not keep_breaks:
            word = m.group(1) + '-' + re.match(r'[\w’]*', nxt).group(0)
            if word.lower() in TRUE_HYPHENS:
                out += nxt
            else:
                out = out[:-1] + nxt
                HYPH_JOINED.append(word)
        else:
            out += ('<br>' if keep_breaks else ' ') + nxt
    return out


HYPH_JOINED = []


def render(block):
    kind, lines = block
    if kind == 'p':
        return f'<p>{join_lines(lines)}</p>'
    if kind == 'verse':
        return f'<blockquote><p>{join_lines(lines, keep_breaks=True)}</p></blockquote>'
    return f'<blockquote><p>{join_lines(lines)}</p></blockquote>'


# ---------------------------------------------------------------- posts
def build():
    rendered = []                          # (part, block_html)
    for num, _, pages in PARTS:
        bl = blocks_of(pages)
        # Adjacent quotation blocks with a paragraph break between them are
        # separate paragraphs of one quotation: merge into one <blockquote>.
        for b in bl:
            rendered.append((num, b, render(b)))
    posts, cur = [], None
    starts = list(POSTS)
    for num, b, h in rendered:
        if starts and num == starts[0][0] and b[1][0].replace('<strong>', '').upper() \
                .startswith(starts[0][1].upper()):
            _, _, title = starts.pop(0)
            cur = {'title': title, 'blocks': []}
            posts.append(cur)
        cur['blocks'].append(h)
    assert not starts, f'post starts not found: {starts}'
    out = []
    for i, p in enumerate(posts):
        body = '\n'.join(p['blocks'])
        body = re.sub(r'</p></blockquote>\n<blockquote><p>', '</p>\n<p>', body)
        words = len(re.sub(r'<[^>]+>', ' ', body).split())
        out.append({
            'title': p['title'],
            'url': SOURCE_URL,
            'slug': re.sub(r'[^a-z0-9]+', '-', p['title'].lower()).strip('-'),
            'content_html': body,
            'word_count': words,
            'reading_time_minutes': max(1, round(words / 250)),
            'post_index': i,
        })
    return out


if __name__ == '__main__':
    posts = build()
    with open(OUT, 'w') as f:
        json.dump(posts, f, ensure_ascii=False, indent=2)
    for p in posts:
        print(f"{p['post_index']:2d} {p['word_count']:5d}  {p['title']}")
    print('hyphens joined:', sorted(set(HYPH_JOINED)))
