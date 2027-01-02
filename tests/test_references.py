import pytest

from src.reader import parse_html
from src.sections import get_section_lookup
from src.references import (
    get_citations,
    get_references,
    get_reference_id,
    get_identifier,
    get_source_links,
    extract_citation,
    get_reference_occurrences,
    extract_reference,
    extract_external_links,
    extract_references,
)

@pytest.mark.parametrize('html, expected', [
    ('<p>Ordinary text</p>', 0),
    ('<cite>Source</cite>', 1),
    ('<cite class="citation book">Book</cite>', 1),
    ('<cite class="citation journal cs1">Article</cite>', 1),
    ('<span class="citation">Source</span>', 0),
    ('<cite>First</cite><cite>Second</cite>', 2),
    ('<li id="cite_note-1"><cite>Source</cite></li>', 1),
])
def test_get_citations(html, expected):
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')

    assert len(get_citations(content)) == expected

@pytest.mark.parametrize('html, expected', [
    ('<p>Ordinary text</p>', 0),
    ('<li id="cite_note-1">Reference</li>', 1),
    ('<li id="cite_note-Smith-2">Reference</li>', 1),
    ('<li id="other">Reference</li>', 0),
    ('<div id="cite_note-1">Reference</div>', 0),
    (
        '<ol class="references">'
        '<li id="cite_note-1">First</li>'
        '<li id="cite_note-2">Second</li>'
        '</ol>',
        2,
    ),
])
def test_get_references(html, expected):
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')

    assert len(get_references(content)) == expected

@pytest.mark.parametrize('html, expected', [
    (
        '<li id="cite_note-1"><cite>Source</cite></li>',
        'cite_note-1',
    ),
    (
        '<li id="cite_note-Smith-2">'
        '<span><cite>Source</cite></span></li>',
        'cite_note-Smith-2',
    ),
    (
        '<li id="other"><cite>Source</cite></li>',
        None,
    ),
    ('<cite>Source</cite>', None),
    (
        '<div id="cite_note-1"><cite>Source</cite></div>',
        None,
    ),
])
def test_get_reference_id(html, expected):
    document = parse_html(html.encode('utf-8'))
    node = document.css_first('cite')

    assert get_reference_id(node) == expected

@pytest.mark.parametrize('href, scheme, value', [
    (
        'https://doi.org/10.1000/182',
        'doi', '10.1000/182',
    ),
    (
        'https://dx.doi.org/10.1000/182',
        'doi', '10.1000/182',
    ),
    (
        'https://doi.org/10.1000%2F182',
        'doi', '10.1000/182',
    ),
    (
        'https://pubmed.ncbi.nlm.nih.gov/123456/',
        'pmid', '123456',
    ),
    (
        'https://pmc.ncbi.nlm.nih.gov/articles/PMC123456/',
        'pmc', 'PMC123456',
    ),
    (
        'https://www.jstor.org/stable/123456',
        'jstor', '123456',
    ),
    (
        'https://jstor.org/stable/123456',
        'jstor', '123456',
    ),
    (
        'https://arxiv.org/abs/2401.12345',
        'arxiv', '2401.12345',
    ),
    (
        'https://arxiv.org/abs/2401.12345v2',
        'arxiv', '2401.12345v2',
    ),
    (
        './Special:BookSources/9780123456789',
        'isbn', '9780123456789',
    ),
    (
        'https://en.wikipedia.org/wiki/'
        'Special:BookSources/9780123456789',
        'isbn', '9780123456789',
    ),
    ('https://example.com/article', None, None),
    ('https://doi.org/', None, None),
    ('https://arxiv.org/search/', None, None),
    ('https://jstor.org/', None, None),
    ('https://pmc.ncbi.nlm.nih.gov/', None, None),
    ('Mathematics', None, None),
])
def test_get_identifier(href, scheme, value):
    identifier = get_identifier({'href': href})

    if scheme is None:
        assert identifier is None
    else:
        assert identifier == {
            'scheme': scheme,
            'value': value,
            'url': href,
        }

@pytest.mark.parametrize('html, expected', [
    ('<cite>Source</cite>', []),
    (
        '<cite><a href="Mathematics">Mathematics</a></cite>',
        ['Mathematics'],
    ),
    (
        '<cite><a href="https://example.com">Source</a></cite>',
        ['https://example.com'],
    ),
    (
        '<cite><a href="#cite_note-1">[1]</a></cite>',
        [],
    ),
    (
        '<cite><a href="#cite_ref-1">Backlink</a></cite>',
        [],
    ),
    (
        '<cite><a href="#CITEREFSmith2020">Smith</a></cite>',
        ['#CITEREFSmith2020'],
    ),
    (
        '<cite><a href="">Empty</a></cite>',
        [],
    ),
    (
        '<cite>'
        '<a href="Mathematics">Mathematics</a>'
        '<a href="#cite_note-1">[1]</a>'
        '<a href="https://example.com">Source</a>'
        '</cite>',
        ['Mathematics', 'https://example.com'],
    ),
])
def test_get_source_links(html, expected):
    document = parse_html(html.encode('utf-8'))
    node = document.css_first('cite')

    links = get_source_links(node, 'Physics')

    assert [link['href'] for link in links] == expected

@pytest.mark.parametrize('classes, expected', [
    ('citation book cs1', 'book'),
    ('citation journal cs1', 'journal'),
    ('citation web cs1', 'web'),
    ('citation news cs1', 'news'),
    ('citation thesis cs1', 'thesis'),
    ('citation AV-media cs1', 'AV-media'),
    ('citation cs1', None),
    ('unknown', None),
    ('', None),
])
def test_extract_citation(classes, expected):
    html = f'''
    <h2>References</h2>
    <ol class="references">
        <li id="cite_note-1">
            <cite id="CITEREFSmith2020" class="{classes}">
                Smith (2020).
                <a href="https://doi.org/10.1000/182">DOI</a>
                <a href="https://doi.org/10.1000/182">DOI</a>
            </cite>
        </li>
    </ol>
    '''

    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    lookup = get_section_lookup(content)
    node = content.css_first('cite')

    citation = extract_citation(
        node, 'Mathematics', lookup, 0
    )

    assert citation['path'] == 'Mathematics'
    assert citation['index'] == 0
    assert citation['section_index'] == 0
    assert citation['citation_id'] == 'CITEREFSmith2020'
    assert citation['reference_id'] == 'cite_note-1'
    assert citation['type'] == expected
    assert 'Smith (2020).' in citation['text']
    assert citation['classes'] == classes.split()
    assert len(citation['links']) == 2

    assert citation['identifiers'] == [{
        'scheme': 'doi',
        'value': '10.1000/182',
        'url': 'https://doi.org/10.1000/182',
    }]

def test_get_reference_occurrences():
    html = '''
    <p>Introduction
        <sup class="reference" id="cite_ref-1">
            <a href="#cite_note-1">[1]</a>
        </sup>
    </p>
    <h2>History</h2>
    <p>History
        <sup class="reference" id="cite_ref-1_2">
            <span><a href="#cite_note-1">[1]</a></span>
        </sup>
        <sup class="reference" id="cite_ref-2">
            <a href="#cite_note-2">[2]</a>
        </sup>
        <sup class="reference">
            <a href="#cite_note-3">[3]</a>
        </sup>
        <a href="#cite_note-4">Ordinary link</a>
    </p>
    '''

    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    lookup = get_section_lookup(content)

    occurrences = get_reference_occurrences(content, lookup)

    assert set(occurrences) == {
        'cite_note-1', 'cite_note-2', 'cite_note-3',
    }

    assert occurrences['cite_note-1'] == [
        {
            'index': 0,
            'anchor': 'cite_ref-1',
            'section_index': None,
            'text': '[1]',
            'context_type': 'reference',
        },
        {
            'index': 1,
            'anchor': 'cite_ref-1_2',
            'section_index': 0,
            'text': '[1]',
            'context_type': 'reference',
        },
    ]

    assert occurrences['cite_note-2'] == [{
        'index': 2,
        'anchor': 'cite_ref-2',
        'section_index': 0,
        'text': '[2]',
        'context_type': 'reference',
    }]

    assert occurrences['cite_note-3'] == [{
        'index': 3,
        'anchor': None,
        'section_index': 0,
        'text': '[3]',
        'context_type': 'reference',
    }]

@pytest.mark.parametrize('citations, expected', [
    ([], None),
    (
        [{'citation_id': 'CITEREFSmith2020', 'index': 0}],
        'bibliographic',
    ),
    (
        [{'citation_id': None, 'index': 0}],
        'bibliographic',
    ),
    (
        [
            {'citation_id': 'CITEREFSmith2020', 'index': 0},
            {'citation_id': None, 'index': 1},
        ],
        'bibliographic',
    ),
])
def test_extract_reference(citations, expected):
    html = '''
    <h2>References</h2>
    <ol class="references">
        <li id="cite_note-1">
            <span class="mw-cite-backlink">
                <a href="#cite_ref-1">Backlink</a>
            </span>
            <span class="reference-text">
                <a href="https://example.com">Source</a>
            </span>
        </li>
    </ol>
    '''

    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    lookup = get_section_lookup(content)
    node = content.css_first('li')

    occurrences = [{
        'index': 0,
        'anchor': 'cite_ref-1',
        'section_index': None,
        'text': '[1]',
        'context_type': 'reference',
    }]

    reference = extract_reference(
        node, 'Mathematics', lookup,
        0, occurrences, citations,
    )

    assert reference['path'] == 'Mathematics'
    assert reference['index'] == 0
    assert reference['section_index'] == 0
    assert reference['reference_id'] == 'cite_note-1'
    assert reference['type'] == expected
    assert reference['text'] == 'Source'
    assert reference['occurrences'] == occurrences

    assert reference['citation_ids'] == [
        citation['citation_id']
        for citation in citations
        if citation['citation_id'] is not None
    ]

    assert reference['citation_indices'] == [
        citation['index'] for citation in citations
    ]

    assert [
        link['href'] for link in reference['links']
    ] == ['https://example.com']

def test_extract_external_links():
    html = '''
    <p>
        <a href="Mathematics">Mathematics</a>
        <a href="#History">History</a>
        <a href="">Empty</a>
        <a href="https://example.com"
           class="external text"
           title="Example">Example</a>
        <a href="https://fr.wikipedia.org/wiki/Math"
           class="extiw">French</a>
    </p>
    <h2>References</h2>
    <ol class="references">
        <li id="cite_note-1">
            <cite>
                <a href="https://doi.org/10.1000/182">DOI</a>
            </cite>
        </li>
    </ol>
    <h2>External links</h2>
    <ul>
        <li><a href="https://example.org">Resource</a></li>
    </ul>
    '''

    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    lookup = get_section_lookup(content)

    records = extract_external_links(
        content, 'Physics', lookup
    )

    assert len(records) == 3

    assert [record['index'] for record in records] == [
        0, 1, 2,
    ]

    assert [record['section_index'] for record in records] == [
        None, 0, 1,
    ]

    assert [record['domain'] for record in records] == [
        'example.com', 'doi.org', 'example.org',
    ]

    assert [record['context_type'] for record in records] == [
        'prose', 'citation', 'list',
    ]

    assert [record['reference_id'] for record in records] == [
        None, 'cite_note-1', None,
    ]

    assert all(record['path'] == 'Physics' for record in records)
    assert all(record['project'] is None for record in records)

    assert records[0] == {
        'path': 'Physics',
        'index': 0,
        'section_index': None,
        'url': 'https://example.com',
        'domain': 'example.com',
        'anchor_text': 'Example',
        'title': 'Example',
        'classes': ['external', 'text'],
        'context_type': 'prose',
        'reference_id': None,
        'project': None,
    }

def test_extract_references():
    html = '''
    <p>Introduction
        <sup class="reference" id="cite_ref-1">
            <a href="#cite_note-1">[1]</a>
        </sup>
    </p>
    <h2>History</h2>
    <p>Historical information
        <sup class="reference" id="cite_ref-1_2">
            <a href="#cite_note-1">[1]</a>
        </sup>
        <sup class="reference" id="cite_ref-2">
            <a href="#cite_note-2">[2]</a>
        </sup>
    </p>
    <h2>References</h2>
    <ol class="references">
        <li id="cite_note-1">
            <span class="reference-text">
                <cite id="CITEREFSmith2020"
                      class="citation journal cs1">
                    Smith (2020).
                    <a href="https://doi.org/10.1000/182">DOI</a>
                </cite>
            </span>
        </li>
        <li id="cite_note-2">
            <span class="reference-text">
                Explanatory note.
            </span>
        </li>
        <li id="cite_note-3">
            <span class="reference-text">
                <cite class="citation book cs1">
                    Unidentified book.
                </cite>
            </span>
        </li>
    </ol>
    <h2>Bibliography</h2>
    <ul>
        <li>
            <cite id="CITEREFJones2021" class="citation book">
                Jones (2021).
            </cite>
        </li>
    </ul>
    <h2>External links</h2>
    <ul>
        <li>
            <a href="https://example.com">Resource</a>
        </li>
    </ul>
    '''

    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    lookup = get_section_lookup(content)

    records = extract_references(
        content, 'Mathematics', lookup
    )

    assert set(records) == {
        'citations', 'references', 'external_links',
    }

    citations = records['citations']
    references = records['references']
    external_links = records['external_links']

    assert len(citations) == 3
    assert len(references) == 3
    assert len(external_links) == 2

    assert [citation['reference_id'] for citation in citations] == [
        'cite_note-1', 'cite_note-3', None,
    ]

    assert [citation['type'] for citation in citations] == [
        'journal', 'book', 'book',
    ]

    assert [reference['type'] for reference in references] == [
        'bibliographic', None, 'bibliographic',
    ]

    assert references[0]['citation_ids'] == ['CITEREFSmith2020']
    assert references[0]['citation_indices'] == [0]
    assert len(references[0]['occurrences']) == 2

    assert [
        occurrence['section_index']
        for occurrence in references[0]['occurrences']
    ] == [None, 0]

    assert references[1]['citation_ids'] == []
    assert references[1]['citation_indices'] == []
    assert len(references[1]['occurrences']) == 1
    assert references[1]['text'] == 'Explanatory note.'

    assert references[2]['citation_ids'] == []
    assert references[2]['citation_indices'] == [1]
    assert references[2]['occurrences'] == []

    assert external_links[0]['reference_id'] == 'cite_note-1'
    assert external_links[1]['reference_id'] is None

    assert [record['section_index'] for record in external_links] == [
        1, 3,
    ]

    assert all(
        record['path'] == 'Mathematics'
        for dataset in records.values()
        for record in dataset
    )
