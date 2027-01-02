import pytest

from src.reader import parse_html
from src.sections import get_section_lookup
from src.links import (
    classify_link,
    get_link_target,
    get_link_context,
    extract_link,
    extract_links,
)

@pytest.mark.parametrize('href, classes, expected', [
    ('Mathematics', '', 'internal'),
    ('./Mathematics', '', 'internal'),
    ('Portal:Mathematics', '', 'internal'),
    ('Portal%3AMathematics', '', 'internal'),
    ('Mathematics#History', '', 'internal'),
    ('#History', '', 'local_fragment'),
    ('https://example.com', '', 'external'),
    ('http://example.com', '', 'external'),
    ('//example.com', '', 'external'),
    ('mailto:test@example.com', '', 'external'),
    ('geo:40,-74', '', 'external'),
    ('https://en.wiktionary.org/wiki/math',
     'extiw external', 'interwiki'),
    ('Mathematics', 'mw-redirect', 'internal'),
    ('Mercury', 'mw-disambig', 'internal'),
    ('/wiki/Mathematics', '', 'internal'),
    ('/w/index.php?title=Missing&redlink=1', 'new', 'redlink'),
    ('/w/index.php?title=Mathematics&action=edit', '', 'wiki_action'),
])
def test_classify_link(href, classes, expected):
    html = f'<a href="{href}" class="{classes}">Link</a>'
    document = parse_html(html.encode('utf-8'))
    node = document.css_first('a')

    assert classify_link(node) == expected

@pytest.mark.parametrize('href, link_type, expected', [
    ('Mathematics', 'internal', ('Mathematics', None)),
    ('./Mathematics', 'internal', ('Mathematics', None)),
    ('Portal:Mathematics', 'internal',
     ('Portal:Mathematics', None)),
    ('Mathematics#History', 'internal',
     ('Mathematics', 'History')),
    ('#History', 'local_fragment', ('Physics', 'History')),
    ('Mathematics#Number%20theory', 'internal',
     ('Mathematics', 'Number theory')),
    ('%E6%95%B0%E5%AD%A6', 'internal', ('数学', None)),
    ('https://example.com', 'external', (None, None)),
    ('https://example.com#History', 'external',
     (None, 'History')),
    ('https://en.wiktionary.org/wiki/math#English',
     'interwiki', (None, 'English')),
    ('/wiki/Mathematics', 'internal',
     ('Mathematics', None)),
    ('/w/index.php?title=Number+theory&redlink=1', 'redlink',
     ('Number_theory', None)),
    ('/w/index.php?title=Caf%C3%A9&redlink=1', 'redlink',
     ('Café', None)),
    ('/w/index.php?redlink=1', 'redlink',
     (None, None)),
    ('/w/index.php?title=Mathematics&action=edit', 'wiki_action',
     (None, None)),
])
def test_get_link_target(href, link_type, expected):
    assert get_link_target(href, link_type, 'Physics') == expected


@pytest.mark.parametrize(
    'html, expected', [
        ('<p><a href="A">A</a></p>', 'prose'),
        ('<ul><li><a href="A">A</a></li></ul>', 'list'),
        (
                '<table><tr><td><a href="A">A</a></td></tr></table>',
                'table',
        ),
        (
                '<dl class="glossary"><dt><a href="A">A</a></dt></dl>',
                'glossary',
        ),
        ('<div class="hatnote"><a href="A">A</a></div>', 'navigation'),
        ('<div class="navbox"><a href="A">A</a></div>', 'navigation'),
        ('<div class="sidebar"><a href="A">A</a></div>', 'navigation'),
        (
                '<table class="infobox"><tr><td>'
                '<a href="A">A</a></td></tr></table>',
                'infobox',
        ),
        (
                '<div class="navbox authority-control">'
                '<a href="A">A</a></div>',
                'authority_control',
        ),
        (
                '<sup class="reference"><a href="#note">1</a></sup>',
                'reference',
        ),
        ('<cite><a href="A">A</a></cite>', 'citation'),
        (
                '<div class="infobox"><ul><li>'
                '<a href="A">A</a></li></ul></div>',
                'infobox',
        ),
        (
                '<div class="references"><cite>'
                '<a href="A">A</a></cite></div>',
                'citation',
        ),
        (
                '<cite><span class="reference">'
                '<a href="A">A</a></span></cite>',
                'citation',
        ),
    ]
)
def test_get_link_context(html, expected):
    document = parse_html(html.encode('utf-8'))
    node = document.css_first('a')

    assert get_link_context(node) == expected

@pytest.mark.parametrize('html, expected', [
    (
        '<a href="Mathematics#History" title="Mathematics" '
        'class="mw-redirect">Math</a>',
        {
            'href': 'Mathematics#History',
            'text': 'Math',
            'title': 'Mathematics',
            'type': 'internal',
            'target_path': 'Mathematics',
            'fragment': 'History',
            'canonical_path': None,
            'classes': ['mw-redirect'],
        },
    ),
    (
        '<a href="数学">数学</a>',
        {
            'href': '数学',
            'text': '数学',
            'title': None,
            'type': 'internal',
            'target_path': '数学',
            'fragment': None,
            'canonical_path': None,
            'classes': [],
        },
    ),
    (
        '<a href="Mathematics"></a>',
        {
            'href': 'Mathematics',
            'text': '',
            'title': None,
            'type': 'internal',
            'target_path': 'Mathematics',
            'fragment': None,
            'canonical_path': None,
            'classes': [],
        },
    ),
    ('<a href="">Empty target</a>', None),
    ('<a>No target</a>', None),
    (
        '<span class="mw-editsection">'
        '<a href="/w/index.php?title=Physics&action=edit">edit</a>'
        '</span>',
        None,
    ),
    (
        '<span class="mw-editsection"><span>'
        '<a href="/w/index.php?title=Physics&action=edit">edit</a>'
        '</span></span>',
        None,
    ),
])
def test_extract_link(html, expected):
    document = parse_html(html.encode('utf-8'))
    node = document.css_first('a')

    assert extract_link(node, 'Physics') == expected

def test_extract_links():
    html = '''
    <p><a href="Mathematics">Math</a></p>
    <h2 id="History">History</h2>
    <p>
        <a href="Mathematics">Mathematics</a>
        <a href="#History">History</a>
        <a href="">Empty target</a>
        <a href="https://example.com">External</a>
    </p>
    <h2 id="Applications">Applications</h2>
    <ul>
        <li><a href="Algebra">Algebra</a></li>
    </ul>
    '''
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    lookup = get_section_lookup(content)

    links = extract_links(content, 'Physics', lookup)

    assert len(links) == 5
    assert [link['index'] for link in links] == list(range(5))
    assert [link['section_index'] for link in links] == [
        None, 0, 0, 0, 1,
    ]
    assert [link['target_path'] for link in links] == [
        'Mathematics', 'Mathematics', 'Physics', None, 'Algebra',
    ]
    assert [link['context_type'] for link in links] == [
        'prose', 'prose', 'prose', 'prose', 'list',
    ]
    assert [link['type'] for link in links] == [
        'internal', 'internal', 'local_fragment',
        'external', 'internal',
    ]
    assert all(link['source_path'] == 'Physics' for link in links)
