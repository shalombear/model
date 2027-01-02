from urllib.parse import urlsplit, unquote

from src.links import classify_link, extract_link, get_link_context
from src.tables import serialize

CITATION_SELECTOR = 'cite'
REFERENCE_SELECTOR = 'li[id^="cite_note"]'
OCCURRENCE_SELECTOR = '.reference a[href^="#cite_note"]'

CITATION_TYPES = {
    'book', 'journal', 'web', 'news', 'magazine',
    'conference', 'thesis', 'report', 'encyclopedia',
    'patent', 'speech', 'interview', 'dataset',
    'pressrelease', 'map', 'AV-media',
}

def get_citations(content):
    return content.css(CITATION_SELECTOR)

def get_references(content):
    return content.css(REFERENCE_SELECTOR)

def get_reference_id(node):
    while node is not None:
        identifier = node.attributes.get('id', '')

        if node.tag == 'li' and identifier.startswith('cite_note'):
            return identifier

        node = node.parent

    return None

def get_identifier(link):
    href = link['href']
    parsed = urlsplit(href)
    domain = parsed.hostname or ''
    path = unquote(parsed.path).strip('/')

    scheme = None
    value = None

    if domain in ('doi.org', 'dx.doi.org'):
        scheme = 'doi'
        value = path

    elif domain == 'pubmed.ncbi.nlm.nih.gov':
        scheme = 'pmid'
        value = path

    elif domain == 'pmc.ncbi.nlm.nih.gov':
        if path.startswith('articles/'):
            scheme = 'pmc'
            value = path.removeprefix('articles/')

    elif domain in ('jstor.org', 'www.jstor.org'):
        if path.startswith('stable/'):
            scheme = 'jstor'
            value = path.removeprefix('stable/')

    elif domain == 'arxiv.org':
        if path.startswith('abs/'):
            scheme = 'arxiv'
            value = path.removeprefix('abs/')

    elif 'Special:BookSources/' in path:
        scheme = 'isbn'
        value = path.split('Special:BookSources/', 1)[1]

    if scheme is None or not value:
        return None

    return {
        'scheme': scheme,
        'value': value,
        'url': href,
    }

def get_source_links(node, source_path):
    links = []

    for anchor in node.css('a[href]'):
        href = anchor.attributes.get('href', '')

        if href.startswith(('#cite_note', '#cite_ref')):
            continue

        link = extract_link(anchor, source_path)

        if link is not None:
            links.append(link)

    return links

def extract_citation(node, source_path, section_lookup, index):
    classes = node.attributes.get('class', '').split()
    links = get_source_links(node, source_path)

    citation_type = next(
        (value for value in classes if value in CITATION_TYPES),
        None,
    )

    identifiers = []

    for link in links:
        identifier = get_identifier(link)

        if identifier is not None and identifier not in identifiers:
            identifiers.append(identifier)

    return {
        'path': source_path,
        'index': index,
        'section_index': section_lookup.get(node.mem_id),
        'citation_id': node.attributes.get('id'),
        'reference_id': get_reference_id(node),
        'type': citation_type,
        'text': serialize(node).strip() or None,
        'identifiers': identifiers,
        'links': links,
        'classes': classes,
    }

def get_reference_occurrences(content, section_lookup):
    occurrences = {}

    for index, anchor in enumerate(
        content.css(OCCURRENCE_SELECTOR)
    ):
        reference_id = anchor.attributes['href'][1:]
        marker = anchor.parent

        while marker is not None:
            if 'reference' in marker.attributes.get('class', '').split():
                break

            marker = marker.parent

        occurrence = {
            'index': index,
            'anchor': marker.attributes.get('id') if marker is not None else None,
            'section_index': section_lookup.get(anchor.mem_id),
            'text': anchor.text().strip() or None,
            'context_type': get_link_context(anchor),
        }

        occurrences.setdefault(reference_id, []).append(occurrence)

    return occurrences

def extract_reference(
    node, source_path, section_lookup,
    index, occurrences, citations,
):
    reference_id = node.attributes['id']
    reference_text = node.css_first('.reference-text')

    if reference_text is None:
        reference_text = node

    return {
        'path': source_path,
        'index': index,
        'section_index': section_lookup.get(node.mem_id),
        'reference_id': reference_id,
        'type': 'bibliographic' if citations else None,
        'text': serialize(reference_text).strip() or None,
        'citation_ids': [
            citation['citation_id']
            for citation in citations
            if citation['citation_id'] is not None
        ],
        'citation_indices': [
            citation['index'] for citation in citations
        ],
        'occurrences': occurrences,
        'links': get_source_links(reference_text, source_path),
    }

def extract_external_links(content, source_path, section_lookup):
    records = []

    for anchor in content.css('a[href]'):
        if classify_link(anchor) != 'external':
            continue

        link = extract_link(anchor, source_path)

        records.append({
            'path': source_path,
            'index': len(records),
            'section_index': section_lookup.get(anchor.mem_id),
            'url': link['href'],
            'domain': urlsplit(link['href']).hostname,
            'anchor_text': link['text'],
            'title': link['title'],
            'classes': link['classes'],
            'context_type': get_link_context(anchor),
            'reference_id': get_reference_id(anchor),
            'project': None,
        })

    return records

def extract_references(content, source_path, section_lookup):
    citations = [
        extract_citation(
            node, source_path, section_lookup, index
        )
        for index, node in enumerate(get_citations(content))
    ]

    citations_by_reference = {}

    for citation in citations:
        reference_id = citation['reference_id']

        if reference_id is not None:
            citations_by_reference.setdefault(
                reference_id, []
            ).append(citation)

    occurrences = get_reference_occurrences(
        content, section_lookup
    )

    references = []

    for index, node in enumerate(get_references(content)):
        reference_id = node.attributes['id']

        references.append(extract_reference(
            node,
            source_path,
            section_lookup,
            index,
            occurrences.get(reference_id, []),
            citations_by_reference.get(reference_id, []),
        ))

    return {
        'citations': citations,
        'references': references,
        'external_links': extract_external_links(
            content, source_path, section_lookup
        ),
    }
