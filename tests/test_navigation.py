import pytest

from src.reader import parse_html
from src.sections import get_sections, get_section_lookup
from src.navigation import (
    get_navigation_nodes,
    classify_navigation,
    get_relationship_type,
    get_navigation_groups,
    get_see_also,
    get_navigation_title,
    extract_navigation,
)

@pytest.mark.parametrize('html, expected', [
    ('<p>Ordinary prose</p>', []),
    ('<div class="hatnote"></div>', ['hatnote']),
    ('<div class="navbox"></div>', ['navbox']),
    ('<div class="sidebar"></div>', ['sidebar']),
    ('<div class="vertical-navbox"></div>', ['sidebar']),
    (
        '<div class="navbox authority-control"></div>',
        [],
    ),
    (
        '<div class="authority-control">'
        '<div class="navbox"></div></div>',
        [],
    ),
    (
        '<div class="hatnote"></div>'
        '<div class="navbox"></div>'
        '<div class="sidebar"></div>',
        ['hatnote', 'navbox', 'sidebar'],
    ),
    (
        '<div class="navbox">'
        '<div class="navbox"></div></div>',
        ['navbox', 'navbox'],
    ),
    (
        '<div class="navbox sidebar vertical-navbox"></div>',
        ['sidebar'],
    ),
])
def test_get_navigation_nodes(html, expected):
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')

    nodes = get_navigation_nodes(content)

    assert [
        navigation_type for _, navigation_type in nodes
    ] == expected

@pytest.mark.parametrize('classes, expected', [
    ([], None),
    (['unrelated'], None),
    (['hatnote'], 'hatnote'),
    (['navbox'], 'navbox'),
    (['sidebar'], 'sidebar'),
    (['vertical-navbox'], 'sidebar'),
    (['navbox', 'sidebar'], 'sidebar'),
    (['navbox', 'vertical-navbox'], 'sidebar'),
    (['hatnote', 'navbox'], 'hatnote'),
    (['navbox', 'other'], 'navbox'),
])
def test_classify_navigation(classes, expected):
    assert classify_navigation(classes) == expected

@pytest.mark.parametrize('text, expected', [
    ('Main article: Algebra', 'main_article'),
    ('Main articles: Algebra and Geometry', 'main_article'),
    ('Further information: Mathematics', 'further_information'),
    ('Further reading: Mathematics', 'further_reading'),
    ('See also: Geometry', 'see_also'),
    ('Not to be confused with Arithmetic', 'distinction'),
    ('For other uses, see Algebra', 'disambiguation'),
    ('For the mathematical concept, see Ring', 'disambiguation'),
    ('"Math" redirects here.', 'redirect_disambiguation'),
    ('MAIN ARTICLE: Algebra', 'main_article'),
    ('  Main article: Algebra  ', 'main_article'),
    ('Unrecognized editorial note', None),
    ('', None),
])
def test_get_relationship_type(text, expected):
    html = f'<div class="hatnote">{text}</div>'
    document = parse_html(html.encode('utf-8'))
    node = document.css_first('.hatnote')

    assert get_relationship_type(node) == expected

@pytest.mark.parametrize('html, expected', [
    (
        '<div class="navbox"></div>',
        [],
    ),
    (
        '<table class="navbox"><tr>'
        '<th class="navbox-group">Algebra</th>'
        '<td class="navbox-list">'
        '<a href="Group_theory">Group theory</a>'
        '</td></tr></table>',
        [('Algebra', [], ['Group_theory'])],
    ),
    (
        '<table class="navbox"><tr>'
        '<th class="navbox-group">'
        '<a href="Algebra">Algebra</a></th>'
        '<td class="navbox-list">'
        '<a href="Group_theory">Group theory</a>'
        '<a href="Ring_theory">Ring theory</a>'
        '</td></tr></table>',
        [('Algebra', ['Algebra'], ['Group_theory', 'Ring_theory'])],
    ),
    (
        '<table class="navbox"><tr>'
        '<td class="navbox-list">'
        '<a href="Mathematics">Mathematics</a>'
        '</td></tr></table>',
        [(None, [], ['Mathematics'])],
    ),
    (
        '<table class="sidebar"><tr>'
        '<th class="sidebar-heading">Geometry</th>'
        '<td class="sidebar-content">'
        '<a href="Topology">Topology</a>'
        '</td></tr></table>',
        [('Geometry', [], ['Topology'])],
    ),
    (
        '<table class="navbox"><tr>'
        '<th class="navbox-group">Empty group</th>'
        '</tr></table>',
        [],
    ),
    (
        '<table class="navbox"><tr>'
        '<th class="navbox-group">Applied</th>'
        '<td class="navbox-list"><ul><li>'
        '<a href="Systems_science">Systems science</a>'
        '<ul><li><a href="Control_theory">Control theory</a>'
        '</li></ul></li></ul></td></tr></table>',
        [('Applied', [], ['Systems_science', 'Control_theory'])],
    ),
])
def test_get_navigation_groups(html, expected):
    document = parse_html(html.encode('utf-8'))
    node = document.css_first('.navbox, .sidebar')

    groups = get_navigation_groups(node, 'Mathematics')

    actual = [
        (
            group['label'],
            [link['target_path'] for link in group['label_links']],
            [link['target_path'] for link in group['links']],
        )
        for group in groups
    ]

    assert actual == expected
    assert [group['index'] for group in groups] == list(
        range(len(groups))
    )

@pytest.mark.parametrize('html, expected', [
    (
        '<p><a href="Algebra">Algebra</a></p>',
        [],
    ),
    (
        '<h2>See also</h2>'
        '<ul><li><a href="Algebra">Algebra</a></li></ul>',
        ['Algebra'],
    ),
    (
        '<h2>See also</h2>'
        '<h3>Related disciplines</h3>'
        '<p><a href="Physics">Physics</a></p>',
        ['Physics'],
    ),
    (
        '<h2>See also</h2>'
        '<p><a href="Algebra">Algebra</a></p>'
        '<h2>References</h2>'
        '<p><a href="Geometry">Geometry</a></p>',
        ['Algebra'],
    ),
    (
        '<h2>See also</h2>'
        '<a href="https://example.com">External</a>',
        [],
    ),
    (
        '<h2>See also</h2>'
        '<a href="#Algebra">Local fragment</a>',
        [],
    ),
    (
        '<h2>See also</h2>'
        '<div class="navbox">'
        '<a href="Geometry">Geometry</a></div>'
        '<p><a href="Algebra">Algebra</a></p>',
        ['Algebra'],
    ),
    (
        '<h2>See also</h2>'
        '<sup class="reference">'
        '<a href="Reference_article">Reference</a></sup>',
        [],
    ),
    (
        '<h2>SEE ALSO</h2>'
        '<a href="Topology">Topology</a>',
        ['Topology'],
    ),
    (
        '<h2>See also</h2>'
        '<table><tr><td>'
        '<a href="Algebra">Algebra</a>'
        '</td></tr></table>',
        [],
    ),
])
def test_get_see_also(html, expected):
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')

    sections = get_sections(content)
    lookup = get_section_lookup(content)

    links = get_see_also(
        content, 'Mathematics', sections, lookup
    )

    assert [link['target_path'] for link in links] == expected

@pytest.mark.parametrize('html, expected', [
    (
        '<div class="navbox">'
        '<div class="navbox-title">Mathematics</div></div>',
        'Mathematics',
    ),
    (
        '<div class="sidebar">'
        '<div class="sidebar-title">Algebra</div></div>',
        'Algebra',
    ),
    (
        '<div class="sidebar">'
        '<div class="sidebar-top">Geometry</div></div>',
        'Geometry',
    ),
    (
        '<div class="navbox"><div class="navbox-title">'
        '<a href="Mathematics">Mathematics</a>'
        '</div></div>',
        'Mathematics',
    ),
    (
        '<div class="navbox">'
        '<div class="navbox-title">  Topology  </div></div>',
        'Topology',
    ),
    (
        '<div class="navbox">'
        '<div class="navbox-title"></div></div>',
        None,
    ),
    (
        '<div class="navbox"></div>',
        None,
    ),
    (
        '<div class="navbox">'
        '<div class="navbox-title">数学</div></div>',
        '数学',
    ),
])
def test_get_navigation_title(html, expected):
    document = parse_html(html.encode('utf-8'))
    node = document.css_first('.navbox, .sidebar')

    assert get_navigation_title(node) == expected

def test_extract_navigation():
    html = '''
    <div class="hatnote">
        Main article: <a href="Mathematics">Mathematics</a>
    </div>
    <h2>Algebra</h2>
    <div class="navbox">
        <table>
            <tr>
                <th class="navbox-title">Mathematical disciplines</th>
            </tr>
            <tr>
                <th class="navbox-group">
                    <a href="Algebra">Algebra</a>
                </th>
                <td class="navbox-list">
                    <a href="Group_theory">Group theory</a>
                </td>
            </tr>
            <tr>
                <td class="navbox-abovebelow">
                    <a href="Geometry">Geometry</a>
                </td>
            </tr>
        </table>
    </div>
    <h2>See also</h2>
    <ul>
        <li><a href="Topology">Topology</a></li>
    </ul>
    <div class="navbox authority-control">
        <a href="https://example.com">Authority</a>
    </div>
    '''

    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')

    sections = get_sections(content)
    lookup = get_section_lookup(content)

    records = extract_navigation(
        content, 'Mathematics', sections, lookup
    )

    assert len(records) == 3
    assert [record['index'] for record in records] == [0, 1, 2]
    assert [record['type'] for record in records] == [
        'hatnote', 'navbox', 'see_also',
    ]
    assert all(
        record['path'] == 'Mathematics' for record in records
    )

    hatnote, navbox, see_also = records

    assert hatnote['relationship_type'] == 'main_article'
    assert hatnote['section_index'] is None
    assert hatnote['groups'] == []
    assert hatnote['links'][0]['target_path'] == 'Mathematics'

    assert navbox['title'] == 'Mathematical disciplines'
    assert navbox['section_index'] == 0
    assert navbox['text'] is None
    assert len(navbox['groups']) == 1

    group = navbox['groups'][0]

    assert group['label'] == 'Algebra'
    assert group['label_links'][0]['target_path'] == 'Algebra'
    assert group['links'][0]['target_path'] == 'Group_theory'

    assert [
        link['target_path'] for link in navbox['links']
    ] == ['Geometry']

    assert see_also['relationship_type'] == 'see_also'
    assert see_also['links'][0]['target_path'] == 'Topology'
