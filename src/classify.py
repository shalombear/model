import re

TITLE_PREFIXES = {
    'list of ': 'list',
    'lists of ': 'list',
    'outline of ': 'outline',
    'index of ': 'index',
    'glossary of ': 'glossary',
    'timeline of ': 'timeline',
    'timelines of ': 'timeline',
}
CORPUS_EXCLUSIONS = {
    'list',
    'disambiguation',
    'portal',
}

def get_namespace(document):
    body = document.css_first('body')
    if body is None:
        return None

    classes = body.attributes.get('class', '')
    match = re.search(r'(?:^|\s)ns-(-?\d+)(?:\s|$)', classes)
    namespace = int(match.group(1)) if match else None

    return namespace

def get_article_content(document):
    content = document.css_first(
        '#mw-content-text .mw-parser-output'
    )
    return content

def classify_title(title):
    normalized = title.casefold()
    classifications = [
        classification
        for prefix, classification in TITLE_PREFIXES.items()
        if normalized.startswith(prefix)
    ]
    if normalized.endswith(' (disambiguation)'):
        classifications.append('disambiguation')

    return classifications

def classify_namespace(namespace):
    classifications = []
    if namespace == 100:
        classifications.append('portal')
    return classifications

def classify_structure(content):
    classifications = []

    if content.css_first('dl.glossary') is not None:
        classifications.append('glossary')

    return classifications

def classify_article(title, namespace, content):
    classifications = set(classify_title(title))
    classifications.update(classify_namespace(namespace))

    if content is not None:
        classifications.update(classify_structure(content))

    return sorted(classifications)

def get_disambiguation_links(content):
    links = [
        node.attributes['href']
        for node in content.css('a.mw-disambig[href]')
    ]
    return links

def is_unavailable(document):
    marker = document.css_first(
        'link[href$="download_error_placeholder.css"]'
    )
    return marker is not None

def is_corpus_eligible(namespace, classifications):
    if namespace != 0:
        return False

    return CORPUS_EXCLUSIONS.isdisjoint(classifications)
