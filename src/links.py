from urllib.parse import urlsplit, parse_qs

from src.reader import normalize_target

CONTEXT_PRIORITY = {
    'prose': 0,
    'list': 1,
    'table': 2,
    'glossary': 3,
    'navigation': 4,
    'infobox': 5,
    'authority_control': 6,
    'reference': 7,
    'citation': 8,
}

def classify_link(node):
    href = node.attributes.get('href', '')
    classes = node.attributes.get('class', '').split()

    if 'extiw' in classes:
        return 'interwiki'

    if 'new' in classes:
        return 'redlink'

    if href.startswith('/w/index.php'):
        return 'wiki_action'

    if href.startswith('#'):
        return 'local_fragment'

    parsed = urlsplit(href)
    if parsed.netloc or parsed.scheme in {
        'http', 'https', 'ftp', 'mailto', 'tel', 'geo',
        'data', 'javascript',
    }:
        return 'external'

    return 'internal'

def get_link_target(href, link_type, source_path):
    if link_type in ('internal', 'local_fragment'):
        target_path, fragment = normalize_target(href, source_path)
    elif link_type == 'redlink':
        parsed = urlsplit(href)
        query = parse_qs(parsed.query)
        title = query.get('title', [None])[0]
        target_path = title.replace(' ', '_') if title else None
        fragment = parsed.fragment or None
    else:
        target_path = None
        fragment = urlsplit(href).fragment or None

    return target_path, fragment

def get_link_context(node):
    parent = node.parent
    context = 'prose'

    while parent is not None:
        classes = parent.attributes.get('class', '').split()
        candidate = 'prose'

        if parent.tag == 'cite':
            candidate = 'citation'
        elif 'reference' in classes or 'references' in classes:
            candidate = 'reference'
        elif 'authority-control' in classes:
            candidate = 'authority_control'
        elif 'infobox' in classes:
            candidate = 'infobox'
        elif any(c in classes for c in ('hatnote', 'navbox', 'sidebar')):
            candidate = 'navigation'
        elif 'glossary' in classes:
            candidate = 'glossary'
        elif parent.tag == 'table':
            candidate = 'table'
        elif parent.tag in ('ul', 'ol'):
            candidate = 'list'

        if CONTEXT_PRIORITY[candidate] > CONTEXT_PRIORITY[context]:
            context = candidate

        parent = parent.parent

    return context

def extract_link(node, source_path):
    href = node.attributes.get('href', '')
    if not href:
        return None

    parent = node.parent

    while parent is not None:
        classes = parent.attributes.get('class', '').split()

        if 'mw-editsection' in classes:
            return None

        parent = parent.parent

    link_type = classify_link(node)
    target_path, fragment = get_link_target(
        href, link_type, source_path
    )

    link = {
        'href': href,
        'text': node.text().strip(),
        'title': node.attributes.get('title'),
        'type': link_type,
        'target_path': target_path,
        'fragment': fragment,
        'canonical_path': None,
        'classes': node.attributes.get('class', '').split(),
    }
    return link

def extract_links(content, source_path, section_lookup):
    links = []

    for node in content.css('a[href]'):
        link = extract_link(node, source_path)
        if link is None:
            continue

        link['source_path'] = source_path
        link['index'] = len(links)
        link['section_index'] = section_lookup.get(node.mem_id)
        link['context_type'] = get_link_context(node)

        links.append(link)

    return links


