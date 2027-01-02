import re
from pathlib import Path

from libzim.reader import Archive
from selectolax.lexbor import LexborHTMLParser

from src.reader import unique_nodes
from src.tables import serialize

projects = Path(__file__).resolve().parents[2]
zim_path = projects / 'data' / 'wiki' / 'wikipedia_en_all_nopic_2026-06.zim'

drops = 'style, script, link, noscript'
drops += ', .hatnote, .navbox, .sidebar, .vertical-navbox'
drops += ', .reference, .mw-cite-backlink, .mw-editsection'
drops += ', .reflist, .references, .mw-references-wrap'
drops += ', .authority-control, .sistersitebox'
drops += ', .ambox, .ombox, .metadata, .mw-empty-elt'
drops += ', [style*="display:none"], [style*="display: none"]'
drops += ', #toc, .toc'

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
    return extract_document(document)

def extract_document(document):
    if document.css_first('body.ns-0') is None:
        return None

    article = document.css_first('#mw-content-text .mw-parser-output')
    if article is None:
        return None

    for node in reversed(list(unique_nodes(article.css(drops)))):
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