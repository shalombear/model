from src.reader import unique_nodes
from src.links import extract_link
from src.lists import get_item_references
from src.tables import serialize

LINGUISTIC_SELECTOR = (
    '.IPA, .tr, .transliteration, span[lang], i[lang], '
    'b[lang], q[lang], blockquote[lang]'
)

def get_linguistic_nodes(content):
    return list(unique_nodes(content.css(LINGUISTIC_SELECTOR)))

def parse_language_tag(tag):
    parts = tag.split('-') if tag else []

    language = parts[0].lower() if parts else None
    script = None
    notation = None

    for part in parts[1:]:
        if len(part) == 4 and part.isalpha():
            script = part.title()
        elif part.lower() in ('fonipa', 'fonupa', 'fonxsamp'):
            notation = part.lower()

    return {
        'language': language,
        'script': script,
        'notation': notation,
    }

def classify_linguistic_node(node, language):
    classes = node.attributes.get('class', '').split()

    if 'IPA' in classes or language['notation'] == 'fonipa':
        return 'pronunciation'

    if language['notation'] is not None:
        return 'phonetic_notation'

    if 'tr' in classes or 'transliteration' in classes:
        return 'transliteration'

    return 'language_sample'

def extract_linguistic_node(node, source_path):
    attributes = node.attributes
    language_tag = attributes.get('lang')
    language = parse_language_tag(language_tag)
    links = []

    for anchor in node.css('a[href]'):
        if anchor.attributes['href'].startswith('#cite_note'):
            continue

        link = extract_link(anchor, source_path)

        if link is not None:
            links.append(link)

    record = {
        'type': classify_linguistic_node(node, language),
        'text': serialize(node).strip() or None,
        'language_tag': language_tag,
        'language': language['language'],
        'script': language['script'],
        'notation': language['notation'],
        'direction': attributes.get('dir'),
        'links': links,
        'reference_ids': get_item_references(node),
    }

    return record

def extract_linguistics(content, source_path, section_lookup):
    records = []

    for node in get_linguistic_nodes(content):
        record = extract_linguistic_node(node, source_path)

        if record['text'] is None:
            continue

        record['path'] = source_path
        record['index'] = len(records)
        record['section_index'] = section_lookup.get(node.mem_id)

        records.append(record)

    return records
