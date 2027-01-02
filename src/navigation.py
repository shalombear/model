from src.links import extract_link, get_link_context
from src.reader import unique_nodes


NAVIGATION_SELECTOR = (
    '.hatnote, .navbox, .sidebar, .vertical-navbox'
)
EXCLUDED_CLASSES = {'authority-control'}
RELATIONSHIP_PREFIXES = {
    'main article': 'main_article',
    'further information': 'further_information',
    'further reading': 'further_reading',
    'see also': 'see_also',
    'not to be confused with': 'distinction',
    'for other uses': 'disambiguation',
    'for the': 'disambiguation',
}


def get_navigation_nodes(content):
    nodes = []

    for node in unique_nodes(content.css(NAVIGATION_SELECTOR)):
        classes = node.attributes.get('class', '').split()

        if not EXCLUDED_CLASSES.isdisjoint(classes):
            continue

        parent = node.parent

        while parent is not None:
            parent_classes = parent.attributes.get('class', '').split()

            if not EXCLUDED_CLASSES.isdisjoint(parent_classes):
                break

            parent = parent.parent

        if parent is None:
            nodes.append((node, classify_navigation(classes)))

    return nodes

def classify_navigation(classes):

    if 'hatnote' in classes:
        return 'hatnote'

    if 'sidebar' in classes or 'vertical-navbox' in classes:
        return 'sidebar'

    if 'navbox' in classes:
        return 'navbox'

    return None

def get_relationship_type(node):
    text = node.text().strip().casefold()

    for prefix, relationship in RELATIONSHIP_PREFIXES.items():
        if text.startswith(prefix):
            return relationship

    if 'redirects here' in text:
        return 'redirect_disambiguation'

    return None

def get_navigation_groups(node, source_path):
    groups = []

    for row in node.css('tr'):
        parent = row.parent

        while parent is not None and parent != node:
            classes = parent.attributes.get('class', '').split()

            if classify_navigation(classes) is not None:
                break

            parent = parent.parent

        if parent != node:
            continue

        label = None
        content = None

        for child in row.iter():
            classes = child.attributes.get('class', '').split()

            if 'navbox-group' in classes or 'sidebar-heading' in classes:
                label = child

            elif 'navbox-list' in classes or 'sidebar-content' in classes:
                content = child

        if content is None:
            continue

        links = []
        for anchor in content.css('a[href]'):
            parent = anchor.parent

            while parent is not None and parent != content:
                classes = parent.attributes.get('class', '').split()

                if (
                        'navbox-list' in classes
                        or 'sidebar-content' in classes
                        or classify_navigation(classes) is not None
                ):
                    break

                parent = parent.parent

            if parent != content:
                continue

            link = extract_link(anchor, source_path)

            if link is not None:
                links.append(link)

        label_links = []

        if label is not None:
            for anchor in label.css('a[href]'):
                link = extract_link(anchor, source_path)

                if link is not None:
                    label_links.append(link)

        groups.append({
            'index': len(groups),
            'label': label.text().strip() if label else None,
            'relationship_type': None,
            'label_links': label_links,
            'links': links,
        })

    return groups

def get_see_also(content, source_path, sections, section_lookup):
    section_indices = set()

    for section in sections:
        if (
            section['heading'].strip().casefold() == 'see also'
            or section['parent_index'] in section_indices
        ):
            section_indices.add(section['index'])

    if not section_indices:
        return []

    links = []

    for anchor in content.css('a[href]'):
        section_index = section_lookup.get(anchor.mem_id)

        if section_index not in section_indices:
            continue

        if get_link_context(anchor) not in ('prose', 'list'):
            continue

        link = extract_link(anchor, source_path)

        if link is not None and link['type'] == 'internal':
            links.append(link)

    return links

def get_navigation_title(node):
    title = node.css_first(
        '.navbox-title, .sidebar-title, .sidebar-top'
    )

    if title is None:
        return None

    return title.text().strip() or None

def extract_navigation(content, source_path, sections, section_lookup):
    records = []

    for node, navigation_type in get_navigation_nodes(content):
        relationship_type = (
            get_relationship_type(node)
            if navigation_type == 'hatnote'
            else None
        )
        groups = (
            get_navigation_groups(node, source_path)
            if navigation_type in ('navbox', 'sidebar')
            else []
        )
        links = []

        for anchor in node.css('a[href]'):
            parent = anchor.parent

            while parent is not None and parent != node:
                classes = parent.attributes.get('class', '').split()

                if (
                        'navbox-list' in classes
                        or 'sidebar-content' in classes
                        or 'navbox-group' in classes
                        or 'sidebar-heading' in classes
                        or classify_navigation(classes) is not None
                ):
                    break

                parent = parent.parent

            if parent != node:
                continue

            link = extract_link(anchor, source_path)

            if link is not None:
                links.append(link)

        records.append({
            'path': source_path,
            'index': len(records),
            'section_index': section_lookup.get(node.mem_id),
            'type': navigation_type,
            'title': (
                get_navigation_title(node)
                if navigation_type != 'hatnote'
                else None
            ),
            'text': node.text().strip() if navigation_type == 'hatnote' else None,
            'relationship_type': relationship_type,
            'groups': groups,
            'links': links,
        })

    links = get_see_also(
        content, source_path, sections, section_lookup
    )

    if links:
        records.append({
            'path': source_path,
            'index': len(records),
            'section_index': None,
            'type': 'see_also',
            'title': 'See also',
            'text': None,
            'relationship_type': 'see_also',
            'groups': [],
            'links': links,
        })

    return records
