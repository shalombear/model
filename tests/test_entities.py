import pytest

from src.reader import parse_html
from src.sections import get_section_lookup
from src.entities import (
    get_wikidata_id,
    get_coordinates,
    get_authority_identifiers,
    extract_entities,
)

@pytest.mark.parametrize('html, expected', [
    ('<div></div>', None),
    ('<div class="authority-control"></div>', None),
    (
        '<div class="authority-control" '
        'aria-labelledby="https://www.wikidata.org/wiki/Q395">'
        '</div>',
        'Q395',
    ),
    (
        '<div class="authority-control" '
        'aria-labelledby="https&amp;#58;//www.wikidata.org/'
        'wiki/Q937#identifiers"></div>',
        'Q937',
    ),
    (
        '<div class="authority-control" '
        'aria-labelledby="https://www.wikidata.org/wiki/Q0">'
        '</div>',
        None,
    ),
    (
        '<div class="authority-control" '
        'aria-labelledby="https://www.wikidata.org/wiki/P31">'
        '</div>',
        None,
    ),
    (
        '<div class="authority-control" '
        'aria-labelledby="https://www.wikidata.org/wiki/Q123abc">'
        '</div>',
        None,
    ),
    (
        '<div aria-labelledby="https://www.wikidata.org/wiki/Q395">'
        '</div>',
        None,
    ),
])
def test_get_wikidata_id(html, expected):
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')

    assert get_wikidata_id(content) == expected

@pytest.mark.parametrize('html, expected', [
    ('<div></div>', []),
    (
        '<span class="geo">31.77889; 35.22556</span>',
        [(31.77889, 35.22556)],
    ),
    (
        '<span class="geo">-33.8688; 151.2093</span>',
        [(-33.8688, 151.2093)],
    ),
    (
        '<span class="geo">0; 0</span>',
        [(0.0, 0.0)],
    ),
    (
        '<span class="geo">90; 180</span>',
        [(90.0, 180.0)],
    ),
    (
        '<span class="geo">-90; -180</span>',
        [(-90.0, -180.0)],
    ),
    ('<span class="geo">91; 0</span>', []),
    ('<span class="geo">0; 181</span>', []),
    ('<span class="geo">-91; 0</span>', []),
    ('<span class="geo">0; -181</span>', []),
    ('<span class="geo">invalid; 35</span>', []),
    ('<span class="geo">31</span>', []),
    ('<span class="geo">31; 35; 10</span>', []),
    ('<span class="geo">nan; 35</span>', []),
    ('<span class="geo">31; inf</span>', []),
    (
        '<span class="geo">31; 35</span>'
        '<span class="geo">40; -74</span>',
        [(31.0, 35.0), (40.0, -74.0)],
    ),
])
def test_get_coordinates(html, expected):
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    lookup = get_section_lookup(content)

    coordinates = get_coordinates(content, lookup)

    assert [
        (record['latitude'], record['longitude'])
        for record in coordinates
    ] == expected

    assert all(
        record['section_index'] is None
        for record in coordinates
    )

@pytest.mark.parametrize('html, expected', [
    ('<div></div>', []),
    ('<div class="authority-control"></div>', []),
    (
        '<div class="authority-control">'
        '<span class="uid">GND</span></div>',
        [],
    ),
    (
        '<div class="authority-control">'
        '<span class="uid">'
        '<a href="https://d-nb.info/gnd/4037944-9">GND</a>'
        '</span></div>',
        [('GND', 'https://d-nb.info/gnd/4037944-9')],
    ),
    (
        '<div class="authority-control">'
        '<span class="uid">'
        '<a href="https://example.com/1">First</a></span>'
        '<span class="uid">'
        '<a href="https://example.com/2">Second</a></span>'
        '</div>',
        [
            ('First', 'https://example.com/1'),
            ('Second', 'https://example.com/2'),
        ],
    ),
    (
        '<span class="uid">'
        '<a href="https://example.com/1">Identifier</a></span>',
        [],
    ),
    (
        '<div class="authority-control">'
        '<span class="uid"><a href="">Empty</a></span>'
        '</div>',
        [],
    ),
    (
        '<div class="authority-control">'
        '<span class="uid">'
        '<a href="https://example.com/1">日本</a>'
        '</span></div>',
        [('日本', 'https://example.com/1')],
    ),
])
def test_get_authority_identifiers(html, expected):
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')

    identifiers = get_authority_identifiers(content, 'Mathematics')

    assert [
        (record['label'], record['url'])
        for record in identifiers
    ] == expected

    assert all(
        record['database'] is None
        and record['identifier'] is None
        for record in identifiers
    )

def test_extract_entities():
    html = '''
    <span class="geo">31.77889; 35.22556</span>
    <h2>Geography</h2>
    <span class="geo">31.8; 35.2</span>
    <div class="authority-control"
         aria-labelledby="https://www.wikidata.org/wiki/Q1218">
        <span class="uid">
            <a href="https://example.com/123">Identifier</a>
        </span>
    </div>
    '''

    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    lookup = get_section_lookup(content)

    record = extract_entities(content, 'Jerusalem', lookup)

    assert record['path'] == 'Jerusalem'
    assert record['wikidata_id'] == 'Q1218'

    assert record['coordinates'] == [
        {
            'latitude': 31.77889,
            'longitude': 35.22556,
            'section_index': None,
        },
        {
            'latitude': 31.8,
            'longitude': 35.2,
            'section_index': 0,
        },
    ]

    assert record['authority_identifiers'] == [
        {
            'label': 'Identifier',
            'url': 'https://example.com/123',
            'database': None,
            'identifier': None,
        },
    ]
