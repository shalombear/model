import pytest

from src.reader import parse_html
from src.sections import (
    get_headings,
    get_heading_level,
    get_heading_anchor,
    get_alternate_anchors,
    get_heading_text,
    get_section,
    get_sections,
    get_section_lookup,
)

def test_get_headings():
    document = parse_html(b'''
        <h2>History</h2>
        <p>Text</p>
        <h3>Origins</h3>
        <h2>Applications</h2>
    ''')
    content = document.css_first('body')
    headings = get_headings(content)

    assert [node.tag for node in headings] == ['h2', 'h3', 'h2']

@pytest.mark.parametrize('level', range(1, 7))
def test_get_heading_level(level):
    html = f'<h{level}>Heading</h{level}>'
    document = parse_html(html.encode('utf-8'))
    heading = document.css_first(f'h{level}')

    assert get_heading_level(heading) == level

@pytest.mark.parametrize('html, expected', [
    ('<h2 id="History">History</h2>', 'History'),
    ('<h2 id="Number_theory">Number theory</h2>', 'Number_theory'),
    ('<h2>History</h2>', None),
    ('<h2 id="">History</h2>', None),
    ('<h2 id="数学">Mathematics</h2>', '数学'),
])
def test_get_heading_anchor(html, expected):
    document = parse_html(html.encode('utf-8'))
    heading = document.css_first('h2')

    assert get_heading_anchor(heading) == expected

@pytest.mark.parametrize('html, expected', [
    ('<h2>History</h2>', []),
    ('<h2><span id="Old_anchor"></span>History</h2>',
     ['Old_anchor']),
    ('<h2><span id="A"></span><span id="B"></span>Text</h2>',
     ['A', 'B']),
    ('<h2><span id=""></span>History</h2>', []),
])
def test_get_alternate_anchors(html, expected):
    document = parse_html(html.encode('utf-8'))
    heading = document.css_first('h2')

    assert get_alternate_anchors(heading) == expected

@pytest.mark.parametrize('html, expected', [
    ('<h2>History</h2>', 'History'),
    ('<h2>  History  </h2>', 'History'),
    ('<h2>Number <i>theory</i></h2>', 'Number theory'),
    ('<h2>数学</h2>', '数学'),
    ('<h2>לשון הקודש</h2>', 'לשון הקודש'),
    ('<h2></h2>', ''),
])
def test_get_heading_text(html, expected):
    document = parse_html(html.encode('utf-8'))
    heading = document.css_first('h2')

    assert get_heading_text(heading) == expected

def test_get_section():
    document = parse_html(b'''
        <h3 id="Origins">
            <span id="Old_origins"></span>Origins
        </h3>
    ''')
    heading = document.css_first('h3')

    assert get_section(heading, 2, 1) == {
        'index': 2,
        'heading': 'Origins',
        'level': 3,
        'anchor': 'Origins',
        'alternate_anchors': ['Old_origins'],
        'parent_index': 1,
    }

@pytest.mark.parametrize('levels, expected', [
    ([], []),
    ([2], [None]),
    ([2, 2], [None, None]),
    ([2, 3], [None, 0]),
    ([2, 3, 3], [None, 0, 0]),
    ([2, 4], [None, 0]),
    ([2, 3, 4, 2], [None, 0, 1, None]),
    ([2, 3, 4, 3, 4], [None, 0, 1, 0, 3]),
    ([4, 2, 3], [None, None, 1]),
])
def test_get_sections_hierarchy(levels, expected):
    html = ''.join(
        f'<h{level}>Section {index}</h{level}>'
        for index, level in enumerate(levels)
    )
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    sections = get_sections(content)

    assert [section['parent_index'] for section in sections] == expected
    assert [section['level'] for section in sections] == levels
    assert [section['index'] for section in sections] == list(
        range(len(levels))
    )

def test_get_sections_order():
    document = parse_html(b'''
        <h2 id="History">History</h2>
        <h3 id="Origins">Origins</h3>
        <h2 id="Applications">Applications</h2>
    ''')
    content = document.css_first('body')
    sections = get_sections(content)

    assert [section['heading'] for section in sections] == [
        'History', 'Origins', 'Applications',
    ]
    assert [section['anchor'] for section in sections] == [
        'History', 'Origins', 'Applications',
    ]

def test_get_section_lookup():
    document = parse_html(b'''
        <p id="intro">Introduction</p>
        <h2 id="history">History</h2>
        <p id="history_text">Historical information</p>
        <h3 id="origins">Origins</h3>
        <p id="origins_text">
            <a id="link" href="Mathematics">Mathematics</a>
        </p>
        <h2 id="applications">Applications</h2>
        <p id="applications_text">Applications</p>
    ''')
    content = document.css_first('body')
    lookup = get_section_lookup(content)

    expected = {
        '#intro': None,
        '#history': 0,
        '#history_text': 0,
        '#origins': 1,
        '#origins_text': 1,
        '#link': 1,
        '#applications': 2,
        '#applications_text': 2,
    }

    for selector, section_index in expected.items():
        node = document.css_first(selector)
        assert lookup[node.mem_id] == section_index

def test_get_section_lookup_without_headings():
    document = parse_html(b'''
        <p>Introduction <a href="Mathematics">Mathematics</a></p>
    ''')
    content = document.css_first('body')
    lookup = get_section_lookup(content)

    assert lookup
    assert all(value is None for value in lookup.values())

def test_get_section_lookup_wrapped_headings():
    document = parse_html(b'''
        <div class="mw-heading mw-heading2">
            <h2 id="History">History</h2>
        </div>
        <p id="history_text">History</p>
        <div class="mw-heading mw-heading3">
            <h3 id="Origins">Origins</h3>
        </div>
        <p id="origins_text">Origins</p>
    ''')
    content = document.css_first('body')
    lookup = get_section_lookup(content)

    history = document.css_first('#history_text')
    origins = document.css_first('#origins_text')

    assert lookup[history.mem_id] == 0
    assert lookup[origins.mem_id] == 1

def test_exclude_toc_heading():
    document = parse_html(b'''
        <div class="toc">
            <h2 id="mw-toc-heading">Contents</h2>
        </div>
        <p id="intro">Introduction</p>
        <h2 id="History">History</h2>
        <p id="history_text">Historical content</p>
    ''')

    content = document.css_first('body')
    sections = get_sections(content)
    lookup = get_section_lookup(content)

    assert len(sections) == 1
    assert sections[0]['heading'] == 'History'
    assert sections[0]['index'] == 0

    intro = document.css_first('#intro')
    history = document.css_first('#history_text')

    assert lookup[intro.mem_id] is None
    assert lookup[history.mem_id] == 0