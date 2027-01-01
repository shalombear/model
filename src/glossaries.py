from src.links import extract_link
from src.lists import get_item_text, get_item_references


GLOSSARY_SELECTOR = 'dl.glossary'


def get_glossaries(content):
    glossaries = content.css(GLOSSARY_SELECTOR)
    return glossaries

def get_glossary_terms(glossary):
    groups = []
    current = None

    for node in glossary.iter():
        if node.tag == 'dt':
            current = {
                'term': node,
                'definitions': [],
            }
            groups.append(current)

        elif node.tag == 'dd' and current is not None:
            current['definitions'].append(node)

    return groups

def get_term(node, source_path):
    definition_term = node.css_first('dfn')
    if definition_term is None:
        definition_term = node

    anchor = node.attributes.get('id')
    link_node = definition_term.css_first('a[href]')
    target_path = None

    if link_node is not None:
        link = extract_link(link_node, source_path)
        if link is not None and link['type'] == 'internal':
            target_path = link['target_path']

    term = {
        'term': get_item_text(definition_term),
        'anchor': anchor,
        'target_path': target_path,
    }
    return term

def get_definitions(nodes, source_path):
    definitions = []
    links = []
    cross_references = []
    reference_ids = []

    for node in nodes:
        definitions.append(get_item_text(node))
        reference_ids.extend(get_item_references(node))

        for anchor in node.css('a[href]'):
            link = extract_link(anchor, source_path)
            if link is None:
                continue

            if link['type'] == 'local_fragment':
                fragment = link['fragment']
                if fragment is None:
                    continue
                if fragment.startswith('cite_note'):
                    continue
                cross_references.append(fragment)
            else:
                links.append(link)

    record = {
        'definitions': definitions,
        'links': links,
        'cross_references': cross_references,
        'reference_ids': reference_ids,
    }
    return record

def extract_glossaries(content, source_path, section_lookup):
    terms = []

    for glossary in get_glossaries(content):
        for group in get_glossary_terms(glossary):
            node = group['term']
            term = get_term(node, source_path)

            term['index'] = len(terms)
            term['section_index'] = section_lookup.get(node.mem_id)

            term.update(
                get_definitions(group['definitions'], source_path)
            )

            terms.append(term)

    record = {
        'path': source_path,
        'terms': terms,
    }
    return record
