import pytest

from src.reader import parse_html
from src.sections import get_section_lookup
from src.glossaries import (
    get_glossaries,
    get_glossary_terms,
    get_term,
    get_definitions,
    extract_glossaries,
)

@pytest.mark.parametrize('html, expected', [
    ('<dl></dl>', 0),
    ('<dl class="glossary"></dl>', 1),
    ('<dl class="glossary other"></dl>', 1),
    (
        '<dl class="glossary"></dl>'
        '<dl class="glossary"></dl>',
        2,
    ),
    ('<div class="glossary"></div>', 0),
    ('<p>Ordinary article</p>', 0),
])
def test_get_glossaries(html, expected):
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')

    assert len(get_glossaries(content)) == expected

@pytest.mark.parametrize('html, expected', [
    ('<dl></dl>', []),
    (
        '<dl><dt>Term</dt><dd>Definition</dd></dl>',
        [('Term', ['Definition'])],
    ),
    (
        '<dl><dt>Term</dt><dd>First</dd><dd>Second</dd></dl>',
        [('Term', ['First', 'Second'])],
    ),
    (
        '<dl><dt>A</dt><dd>First</dd>'
        '<dt>B</dt><dd>Second</dd></dl>',
        [('A', ['First']), ('B', ['Second'])],
    ),
    (
        '<dl><dt>Undefined term</dt></dl>',
        [('Undefined term', [])],
    ),
    (
        '<dl><dd>Orphan definition</dd>'
        '<dt>Term</dt><dd>Definition</dd></dl>',
        [('Term', ['Definition'])],
    ),
])
def test_get_glossary_terms(html, expected):
    document = parse_html(html.encode('utf-8'))
    glossary = document.css_first('dl')

    groups = get_glossary_terms(glossary)

    actual = [
        (
            group['term'].text(),
            [node.text() for node in group['definitions']],
        )
        for group in groups
    ]

    assert actual == expected

@pytest.mark.parametrize('html, expected', [
    (
        '<dt id="Algebra"><dfn>'
        '<a href="Algebra">Algebra</a></dfn></dt>',
        {
            'term': 'Algebra',
            'anchor': 'Algebra',
            'target_path': 'Algebra',
        },
    ),
    (
        '<dt id="Geometry"><dfn>Geometry</dfn></dt>',
        {
            'term': 'Geometry',
            'anchor': 'Geometry',
            'target_path': None,
        },
    ),
    (
        '<dt>Topology</dt>',
        {
            'term': 'Topology',
            'anchor': None,
            'target_path': None,
        },
    ),
    (
        '<dt><dfn><a href="https://example.com">'
        'Term</a></dfn></dt>',
        {
            'term': 'Term',
            'anchor': None,
            'target_path': None,
        },
    ),
    (
        '<dt id="数学"><dfn>数学</dfn></dt>',
        {
            'term': '数学',
            'anchor': '数学',
            'target_path': None,
        },
    ),
    (
        '<dt><dfn>H<sub>2</sub>O</dfn></dt>',
        {
            'term': 'H_{2}O',
            'anchor': None,
            'target_path': None,
        },
    ),
])
def test_get_term(html, expected):
    document = parse_html(html.encode('utf-8'))
    node = document.css_first('dt')

    assert get_term(node, 'Glossary_of_science') == expected

@pytest.mark.parametrize(
    'html, definitions, targets, cross_refs, references',
    [
        ('<dl></dl>', [], [], [], []),
        (
            '<dl><dd>A definition</dd></dl>',
            ['A definition'], [], [], [],
        ),
        (
            '<dl><dd>First</dd><dd>Second</dd></dl>',
            ['First', 'Second'], [], [], [],
        ),
        (
            '<dl><dd>A branch of '
            '<a href="Mathematics">mathematics</a></dd></dl>',
            ['A branch of mathematics'],
            ['Mathematics'], [], [],
        ),
        (
            '<dl><dd>See <a href="#Algebra">'
            'Algebra</a></dd></dl>',
            ['See Algebra'], [], ['Algebra'], [],
        ),
        (
            '<dl><dd>Definition'
            '<sup class="reference">'
            '<a href="#cite_note-1">1</a>'
            '</sup></dd></dl>',
            ['Definition'], [], [], ['cite_note-1'],
        ),
        (
            '<dl><dd>See <a href="#Number%20theory">'
            'Number theory</a></dd></dl>',
            ['See Number theory'], [],
            ['Number theory'], [],
        ),
        (
            '<dl><dd>שלום π 数学</dd></dl>',
            ['שלום π 数学'], [], [], [],
        ),
        (
            '<dl><dd>First<br>Second</dd></dl>',
            ['First\nSecond'], [], [], [],
        ),
        (
            '<dl><dd>x<sup>2</sup></dd></dl>',
            ['x^{2}'], [], [], [],
        ),
    ],
)
def test_get_definitions(
    html, definitions, targets, cross_refs, references
):
    document = parse_html(html.encode('utf-8'))
    nodes = document.css('dd')

    record = get_definitions(nodes, 'Glossary_of_science')

    assert record['definitions'] == definitions
    assert [
        link['target_path'] for link in record['links']
    ] == targets
    assert record['cross_references'] == cross_refs
    assert record['reference_ids'] == references

def test_extract_glossaries():
    html = '''
    <h2>Algebra</h2>
    <dl class="glossary">
        <dt id="Group">
            <dfn><a href="Group_(mathematics)">Group</a></dfn>
        </dt>
        <dd>An algebraic structure.</dd>
        <dd>A set with a binary operation.</dd>
        <dt id="Ring"><dfn>Ring</dfn></dt>
        <dd>See <a href="#Group">Group</a>.</dd>
    </dl>
    <h2>Geometry</h2>
    <dl class="glossary">
        <dt id="Triangle"><dfn>Triangle</dfn></dt>
        <dd>A polygon with three sides.</dd>
    </dl>
    <dl>
        <dt>Ordinary term</dt>
        <dd>Not part of a glossary.</dd>
    </dl>
    '''

    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    lookup = get_section_lookup(content)

    record = extract_glossaries(
        content,
        'Glossary_of_mathematics',
        lookup,
    )

    assert record['path'] == 'Glossary_of_mathematics'

    terms = record['terms']

    assert len(terms) == 3
    assert [term['index'] for term in terms] == [0, 1, 2]
    assert [term['section_index'] for term in terms] == [0, 0, 1]
    assert [term['term'] for term in terms] == [
        'Group', 'Ring', 'Triangle',
    ]
    assert [term['anchor'] for term in terms] == [
        'Group', 'Ring', 'Triangle',
    ]
    assert [term['target_path'] for term in terms] == [
        'Group_(mathematics)', None, None,
    ]

    assert terms[0]['definitions'] == [
        'An algebraic structure.',
        'A set with a binary operation.',
    ]
    assert terms[1]['cross_references'] == ['Group']
    assert terms[2]['definitions'] == [
        'A polygon with three sides.',
    ]
