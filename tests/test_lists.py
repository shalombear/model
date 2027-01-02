import pytest

from src.reader import parse_html
from src.sections import get_sections, get_section_lookup
from src.lists import (
    is_excluded_list,
    get_excluded_sections,
    get_root_lists,
    get_list_items,
    get_nested_lists,
    collect_item_text,
    get_item_text,
    get_item_links,
    get_item_references,
    extract_list_items,
    extract_lists,
)

@pytest.mark.parametrize('html, expected', [
    ('<ul><li>A</li></ul>', False),
    ('<ol><li>A</li></ol>', False),
    ('<ul class="references"><li>A</li></ul>', True),
    ('<div class="navbox"><ul><li>A</li></ul></div>', True),
    ('<div class="sidebar"><ul><li>A</li></ul></div>', True),
    ('<div class="infobox"><ul><li>A</li></ul></div>', True),
    ('<div class="reflist"><ul><li>A</li></ul></div>', True),
    ('<div class="hatnote"><ul><li>A</li></ul></div>', True),
    (
        '<div class="authority-control">'
        '<ul><li>A</li></ul></div>',
        True,
    ),
    ('<div class="glossary"><ul><li>A</li></ul></div>', True),
    (
        '<table><tr><td><ul><li>A</li></ul></td></tr></table>',
        True,
    ),
    ('<div class="toc"><ul><li>A</li></ul></div>', True),
    ('<ul class="toc"><li>A</li></ul>', True),
])
def test_is_excluded_list(html, expected):
    document = parse_html(html.encode('utf-8'))
    node = document.css_first('ul, ol')

    assert is_excluded_list(node) == expected

@pytest.mark.parametrize('headings, expected', [
    ([], set()),
    ([(2, 'History')], set()),
    ([(2, 'See also')], {0}),
    ([(2, 'REFERENCES')], {0}),
    ([(2, 'External links'), (3, 'Resources')], {0, 1}),
    (
        [(2, 'References'), (3, 'Books'), (2, 'History')],
        {0, 1},
    ),
    (
        [(2, 'History'), (3, 'Sources'), (4, 'Books')],
        {1, 2},
    ),
    (
        [(2, 'Notes'), (2, 'Bibliography'), (2, 'Further reading')],
        {0, 1, 2},
    ),
])
def test_get_excluded_sections(headings, expected):
    html = ''.join(
        f'<h{level}>{heading}</h{level}>'
        for level, heading in headings
    )
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    sections = get_sections(content)

    assert get_excluded_sections(sections) == expected

def test_get_root_lists():
    html = '''
    <ul id="first">
        <li>A
            <ul id="nested"><li>B</li></ul>
        </li>
    </ul>
    <ol id="second"><li>C</li></ol>
    <div class="navbox">
        <ul id="navigation"><li>D</li></ul>
    </div>
    <h2>See also</h2>
    <ul id="excluded"><li>E</li></ul>
    <h2>History</h2>
    <ul id="third"><li>F</li></ul>
    '''
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    sections = get_sections(content)
    lookup = get_section_lookup(content)
    excluded = get_excluded_sections(sections)

    lists = get_root_lists(content, lookup, excluded)

    assert [node.attributes['id'] for node in lists] == [
        'first', 'second', 'third',
    ]

@pytest.mark.parametrize('html, expected', [
    ('<ul></ul>', []),
    ('<ul><li id="a">A</li></ul>', ['a']),
    (
        '<ol><li id="a">A</li><li id="b">B</li></ol>',
        ['a', 'b'],
    ),
    (
        '<ul><li id="a">A<ul><li id="b">B</li></ul></li>'
        '<li id="c">C</li></ul>',
        ['a', 'c'],
    ),
])
def test_get_list_items(html, expected):
    document = parse_html(html.encode('utf-8'))
    node = document.css_first('ul, ol')
    items = get_list_items(node)

    assert [item.attributes['id'] for item in items] == expected

@pytest.mark.parametrize('html, expected', [
    ('<ul><li>A</li></ul>', []),
    (
        '<ul><li>A<ul id="nested"><li>B</li></ul></li></ul>',
        ['nested'],
    ),
    (
        '<ul><li>A<div><ol id="wrapped"><li>B</li></ol>'
        '</div></li></ul>',
        ['wrapped'],
    ),
    (
        '<ul><li>A<ul id="first"><li>B'
        '<ul id="second"><li>C</li></ul>'
        '</li></ul></li></ul>',
        ['first'],
    ),
    (
        '<ul><li>A<div class="navbox">'
        '<ul id="excluded"><li>B</li></ul>'
        '</div></li></ul>',
        [],
    ),
])
def test_get_nested_lists(html, expected):
    document = parse_html(html.encode('utf-8'))
    item = document.css_first('li')
    lists = get_nested_lists(item)

    assert [node.attributes['id'] for node in lists] == expected

@pytest.mark.parametrize('html, expected', [
    ('<li>Mathematics</li>', 'Mathematics'),
    ('<li>Number <i>theory</i></li>', 'Number theory'),
    ('<li>A<ul><li>B</li></ul></li>', 'A'),
    ('<li>H<sub>2</sub>O</li>', 'H_{2}O'),
    ('<li>x<sup>2</sup></li>', 'x^{2}'),
    ('<li>First<br>Second</li>', 'First\nSecond'),
    ('<li>A<sup class="reference">[1]</sup></li>', 'A'),
    ('<li>A<style>CSS</style></li>', 'A'),
    ('<li>A<script>JavaScript</script></li>', 'A'),
    ('<li>שלום π 数学</li>', 'שלום π 数学'),
])
def test_collect_item_text(html, expected):
    document = parse_html(html.encode('utf-8'))
    item = document.css_first('li')
    parts = []

    collect_item_text(item, parts)

    assert ''.join(parts) == expected

@pytest.mark.parametrize('html, expected', [
    ('<li>Mathematics</li>', 'Mathematics'),
    ('<li>  Mathematics  </li>', 'Mathematics'),
    ('<li></li>', ''),
    ('<li>A <b>bold</b> statement</li>', 'A bold statement'),
    ('<li>A<ul><li>B</li></ul></li>', 'A'),
    ('<li>C<sub>6</sub>H<sub>6</sub></li>', 'C_{6}H_{6}'),
])
def test_get_item_text(html, expected):
    document = parse_html(html.encode('utf-8'))
    item = document.css_first('li')

    assert get_item_text(item) == expected

@pytest.mark.parametrize('html, expected', [
    ('<li>Unlinked item</li>', []),
    (
        '<li><a href="Mathematics">Math</a></li>',
        ['Mathematics'],
    ),
    (
        '<li><a href="Mathematics">Math</a> and '
        '<a href="Physics">Physics</a></li>',
        ['Mathematics', 'Physics'],
    ),
    (
        '<li><a href="Mathematics">Math</a>'
        '<ul><li><a href="Algebra">Algebra</a></li></ul></li>',
        ['Mathematics'],
    ),
    (
        '<li><a href="Mathematics">Math</a>'
        '<sup class="reference">'
        '<a href="#cite_note-1">1</a></sup></li>',
        ['Mathematics'],
    ),
    (
        '<li><a href="Mathematics">A</a>'
        '<a href="Mathematics">B</a></li>',
        ['Mathematics', 'Mathematics'],
    ),
    ('<li><a href="">Empty</a></li>', []),
    (
        '<li><a href="https://example.com">External</a></li>',
        ['https://example.com'],
    ),
])
def test_get_item_links(html, expected):
    document = parse_html(html.encode('utf-8'))
    item = document.css_first('li')
    links = get_item_links(item, 'Physics')

    assert [link['href'] for link in links] == expected

@pytest.mark.parametrize('html, expected', [
    ('<li>No references</li>', []),
    (
        '<li>A<sup class="reference">'
        '<a href="#cite_note-1">1</a></sup></li>',
        ['cite_note-1'],
    ),
    (
        '<li>A<sup class="reference">'
        '<a href="#cite_note-1">1</a>'
        '<a href="#cite_note-2">2</a></sup></li>',
        ['cite_note-1', 'cite_note-2'],
    ),
    (
        '<li>A<ul><li>B<sup class="reference">'
        '<a href="#cite_note-1">1</a>'
        '</sup></li></ul></li>',
        [],
    ),
    (
        '<li><sup class="reference">'
        '<a href="#Other">1</a></sup></li>',
        [],
    ),
])
def test_get_item_references(html, expected):
    document = parse_html(html.encode('utf-8'))
    item = document.css_first('li')

    assert get_item_references(item) == expected

def test_extract_list_items():
    html = '''
    <h2>Topics</h2>
    <ol start="5" reversed>
        <li value="8"><a href="Mathematics">Mathematics</a>
            <ul>
                <li><a href="Algebra">Algebra</a></li>
                <li>Unlinked topic</li>
            </ul>
        </li>
        <li><a href="Physics">Physics</a></li>
    </ol>
    '''
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    lookup = get_section_lookup(content)
    node = content.css_first('ol')
    items = []

    extract_list_items(node, 'Science', lookup, items)

    assert len(items) == 4
    assert [item['index'] for item in items] == [0, 1, 2, 3]
    assert [item['parent_index'] for item in items] == [
        None, 0, 0, None,
    ]
    assert [item['list_index'] for item in items] == [
        0, 1, 1, 0,
    ]
    assert [item['list_type'] for item in items] == [
        'ol', 'ul', 'ul', 'ol',
    ]
    assert [item['primary_target'] for item in items] == [
        'Mathematics', 'Algebra', None, 'Physics',
    ]
    assert [item['text'] for item in items] == [
        'Mathematics', 'Algebra', 'Unlinked topic', 'Physics',
    ]
    assert all(item['section_index'] == 0 for item in items)

    assert items[0]['list_start'] == '5'
    assert items[0]['list_reversed'] is True
    assert items[0]['item_value'] == '8'
    assert items[1]['list_start'] is None
    assert items[1]['list_reversed'] is False
    assert items[3]['item_value'] is None

def test_extract_lists():
    html = '''
    <h2>Mathematics</h2>
    <ul>
        <li><a href="Algebra">Algebra</a></li>
        <li><a href="Geometry">Geometry</a></li>
    </ul>
    <h2>Physics</h2>
    <ol>
        <li><a href="Mechanics">Mechanics</a></li>
    </ol>
    <div class="navbox">
        <ul><li>Navigation</li></ul>
    </div>
    <h2>See also</h2>
    <ul><li>Excluded topic</li></ul>
    <h3>Related subjects</h3>
    <ul><li>Excluded subsection</li></ul>
    '''
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    sections = get_sections(content)
    lookup = get_section_lookup(content)

    record = extract_lists(
        content,
        'List_of_science_topics',
        ['list'],
        sections,
        lookup,
    )

    assert record['path'] == 'List_of_science_topics'
    assert record['classifications'] == ['list']

    items = record['items']

    assert len(items) == 3
    assert [item['text'] for item in items] == [
        'Algebra', 'Geometry', 'Mechanics',
    ]
    assert [item['section_index'] for item in items] == [
        0, 0, 1,
    ]
    assert [item['list_index'] for item in items] == [
        0, 0, 2,
    ]
    assert [item['primary_target'] for item in items] == [
        'Algebra', 'Geometry', 'Mechanics',
    ]
