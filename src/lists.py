from src.links import extract_link


LIST_SELECTOR = 'ul, ol'

EXCLUDED_CLASSES = {
    'navbox',
    'sidebar',
    'infobox',
    'references',
    'reflist',
    'hatnote',
    'authority-control',
    'glossary',
    'toc'
}

EXCLUDED_SECTIONS = {
    'see also',
    'references',
    'notes',
    'footnotes',
    'bibliography',
    'further reading',
    'external links',
    'sources',
}

def is_excluded_list(node):
    current = node

    while current is not None:
        classes = current.attributes.get('class', '').split()

        if not EXCLUDED_CLASSES.isdisjoint(classes):
            return True

        if current.tag == 'table':
            return True

        current = current.parent

    return False

def get_excluded_sections(sections):
    excluded = set()

    for section in sections:
        heading = section['heading'].strip().casefold()
        parent_index = section['parent_index']

        if heading in EXCLUDED_SECTIONS or parent_index in excluded:
            excluded.add(section['index'])

    return excluded

def get_root_lists(content, section_lookup, excluded_sections):
    lists = []

    for node in content.css(LIST_SELECTOR):
        if is_excluded_list(node):
            continue

        section_index = section_lookup.get(node.mem_id)
        if section_index in excluded_sections:
            continue

        parent = node.parent
        while parent is not None:
            if parent.tag in ('ul', 'ol'):
                break
            parent = parent.parent

        if parent is None:
            lists.append(node)

    return lists

def get_list_items(node):
    items = [
        child
        for child in node.iter()
        if child.tag == 'li'
    ]
    return items

def get_nested_lists(item):
    lists = []

    for node in item.css(LIST_SELECTOR):
        if is_excluded_list(node):
            continue

        parent = node.parent
        while parent is not None and parent != item:
            if parent.tag in ('ul', 'ol'):
                break
            parent = parent.parent

        if parent == item:
            lists.append(node)

    return lists

def collect_item_text(node, parts):
    for child in node.iter(include_text=True):
        if child.is_text_node:
            parts.append(child.text())
        elif child.tag in ('sub', 'sup'):
            classes = child.attributes.get('class', '').split()
            if 'reference' not in classes:
                value = child.text().strip()
                marker = '_' if child.tag == 'sub' else '^'
                if value:
                    parts.append(f'{marker}{{{value}}}')
        elif child.tag == 'br':
            parts.append('\n')
        elif child.tag not in ('ul', 'ol', 'style', 'script'):
            classes = child.attributes.get('class', '').split()
            if 'reference' not in classes:
                collect_item_text(child, parts)

def get_item_text(item):
    parts = []
    collect_item_text(item, parts)
    text = ''.join(parts).strip()

    return text

def get_item_links(item, source_path):
    links = []

    for node in item.css('a[href]'):
        parent = node.parent

        while parent is not None and parent != item:
            if parent.tag in ('ul', 'ol'):
                break
            if 'reference' in parent.attributes.get('class', '').split():
                break
            parent = parent.parent

        if parent == item:
            link = extract_link(node, source_path)
            if link is not None:
                links.append(link)

    return links

def get_item_references(item):
    references = []

    for node in item.css('.reference a[href]'):
        parent = node.parent

        while parent is not None and parent != item:
            if parent.tag in ('ul', 'ol'):
                break
            parent = parent.parent

        if parent == item:
            href = node.attributes['href']
            if href.startswith('#cite_note'):
                references.append(href[1:])

    return references

def extract_list_items(node, source_path, section_lookup,
                       items, parent_index=None):
    list_index = len(items)

    for item in get_list_items(node):
        index = len(items)
        links = get_item_links(item, source_path)

        primary_target = next(
            (
                link['target_path']
                for link in links
                if link['type'] == 'internal'
                and link['target_path'] is not None
            ),
            None,
        )

        record = {
            'index': index,
            'section_index': section_lookup.get(item.mem_id),
            'parent_index': parent_index,
            'list_index': list_index,
            'list_type': node.tag,
            'list_start': node.attributes.get('start'),
            'list_reversed': 'reversed' in node.attributes,
            'item_value': item.attributes.get('value'),
            'text': get_item_text(item),
            'primary_target': primary_target,
            'links': links,
            'reference_ids': get_item_references(item),
        }
        items.append(record)

        for nested in get_nested_lists(item):
            extract_list_items(
                nested, source_path, section_lookup,
                items, index,
            )

def extract_lists(content, source_path, classifications,
                  sections, section_lookup):
    items = []
    excluded_sections = get_excluded_sections(sections)

    for node in get_root_lists(
            content, section_lookup, excluded_sections
    ):
        extract_list_items(
            node, source_path, section_lookup, items
        )

    record = {
        'path': source_path,
        'classifications': classifications,
        'items': items,
    }
    return record
