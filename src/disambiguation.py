from src.lists import extract_lists
from src.links import extract_link

def get_candidate(item):
    primary = next(
        (
            link for link in item['links']
            if link['type'] == 'internal'
            and link['target_path'] is not None
        ),
        None,
    )

    candidate = {
        'index': item['index'],
        'section_index': item['section_index'],
        'parent_index': item['parent_index'],
        'target_path': primary['target_path'] if primary else None,
        'fragment': primary['fragment'] if primary else None,
        'label': primary['text'] if primary else item['text'],
        'description': item['text'],
        'secondary_links': [
            link for link in item['links']
            if link is not primary
        ],
    }
    return candidate

def get_candidates(items):
    candidates = [
        get_candidate(item)
        for item in items
    ]
    return candidates

def get_related_terms(content, source_path, sections,
                      section_lookup):
    section_indexes = set()

    for section in sections:
        if (
            section['heading'].strip().casefold() == 'see also'
            or section['parent_index'] in section_indexes
        ):
            section_indexes.add(section['index'])

    links = []

    for node in content.css('a[href]'):
        if section_lookup.get(node.mem_id) not in section_indexes:
            continue

        link = extract_link(node, source_path)
        if link is not None and link['type'] == 'internal':
            links.append(link)

    return links

def extract_disambiguation(content, source_path, classifications,
                           classification_evidence, sections,
                           section_lookup):
    lists = extract_lists(
        content, source_path, classifications,
        sections, section_lookup,
    )

    record = {
        'path': source_path,
        'classification_evidence': classification_evidence,
        'candidates': get_candidates(lists['items']),
        'related_terms': get_related_terms(
            content, source_path, sections, section_lookup,
        ),
    }
    return record
