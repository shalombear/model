import re
from pathlib import Path

from libzim.reader import Archive
from selectolax.lexbor import LexborHTMLParser

projects = Path(__file__).resolve().parents[2]
zim_path = projects / 'data' / 'wiki' / 'wikipedia_en_all_nopic_2026-06.zim'

drops = 'style, script, link, noscript'
drops += ', .hatnote, .navbox, .sidebar, .vertical-navbox'
drops += ', .reference, .mw-cite-backlink, .mw-editsection'
drops += ', .reflist, .references, .mw-references-wrap'
drops += ', .authority-control, .sistersitebox'
drops += ', .ambox, .ombox, .metadata, .mw-empty-elt'
drops += ', [style*="display:none"], [style*="display: none"]'

def parse_span(value):
    match = re.match(r'\s*([0-9]+)', value)
    span = int(match.group(1)) if match else 1

    return max(1, span)

def serialize_table(table):
    rows = []
    is_infobox = 'infobox' in table.attributes.get('class', '').split()

    for child in table.iter():
        if child.tag == 'caption':
            caption = serialize(child).strip()
            if caption:
                rows.append(caption)

    occupied = {}
    for row in table.css('tr'):
        if row.parent.tag in {'tbody', 'thead', 'tfoot'}:
            owner = row.parent.parent
        else:
            owner = row.parent

        if owner != table:
            continue

        cells = []
        column = 0
        for cell in row.iter():
            if cell.tag not in {'td', 'th'}:
                continue

            while occupied.get(column, 0) > 0:
                cells.append('')
                column += 1

            value = serialize(cell).strip()
            value = re.sub(r'\s*\n\s*', '; ', value)
            cells.append(value)
            colspan = parse_span(cell.attributes.get('colspan', '1'))
            cells.extend([''] * (colspan - 1))

            rowspan = parse_span(cell.attributes.get('rowspan', '1'))
            if rowspan > 1:
                for offset in range(colspan):
                    occupied[column + offset] = rowspan

            column += colspan

        if occupied:
            last_column = max(occupied)

            if column <= last_column:
                cells.extend([''] * (last_column - column + 1))

        if cells:
            if is_infobox:
                values = [cell for cell in cells if cell]

                if values:
                    rows.append(': '.join(values))
            else:
                rows.append('\t'.join(cells))

        occupied = {
            column: remaining - 1
            for column, remaining in occupied.items()
            if remaining > 1
        }

    text = '\n'.join(rows)

    return text

def serialize(node):
    parts = []

    for child in node.iter(include_text=True):
        if child.is_text_node:
            parts.append(child.text())
            continue

        tag = child.tag
        classes = child.attributes.get('class', '').split()

        if 'reference' in classes:
            continue

        if tag in ('sub', 'sup'):
            value = child.text().strip()

            if value:
                marker = '_' if tag == 'sub' else '^'
                parts.append(f'{marker}{{{value}}}')
            continue

        if tag == 'math':
            latex = child.attributes.get('alttext')

            if latex:
                parts.append(latex)
                continue

        if tag == 'table':
            parts.append('\n\n')
            parts.append(serialize_table(child))
            parts.append('\n\n')
            continue
        if tag == 'br':
            parts.append(' ')
            continue

        if tag in {'ul', 'ol'}:
            parts.append('\n')

        parts.append(serialize(child))
        style = child.attributes.get('style', '')
        style = style.replace(' ', '').lower()

        if tag == 'span' and 'display:block' in style:
            parts.append('\n')
        elif tag in {'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6'}:
            parts.append('\n\n')
        elif tag in {'div', 'li', 'dt', 'dd', 'tr'}:
            parts.append('\n')
        elif tag in {'td', 'th'}:
            parts.append('\t')

    text = ''.join(parts)

    return text

def extract_text(entry):
    if entry.is_redirect:
        return None

    item = entry.get_item()

    if item.mimetype != 'text/html':
        return None

    text = extract_html(bytes(item.content))

    return text


def extract_html(html):
    document = LexborHTMLParser(html)
    if document.css_first('body.ns-0') is None:
        return None

    article = document.css_first('#mw-content-text .mw-parser-output')
    if article is None:
        return None

    for node in article.css(drops):
        node.decompose()

    protected = {}

    for index, node in enumerate(article.css('pre')):
        marker = f'\ue000{index}\ue001'
        protected[marker] = '\n\n' + node.text() + '\n\n'
        node.replace_with(marker)

    text = serialize(article)
    text = text.replace('\u2060', '')
    text = text.replace('\u00ad', '')
    text = text.replace('\u200b', '')
    text = text.replace('\u00a0', ' ')
    text = re.sub(r' +', ' ', text)
    text = re.sub(r' +\n', '\n', text)
    text = re.sub(r'\n +', '\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = text.strip(' \n\r')

    for marker, original in protected.items():
        text = text.replace(marker, original)

    return text

if __name__ == '__main__':
    zim = Archive(zim_path)

    paths = [
        'North_Hills_(Montana)',
        'Stericantellated_tesseractic_honeycomb',
        'Euzanne',
        'Bissounel_Formation',
        'Aerial_Knight',
    ]

    for path in paths:
        entry = zim.get_entry_by_path(path)
        html = bytes(entry.get_item().content).decode('utf-8')

        print(f'\n{path}')
        print(html)