import pytest

from src.reader import parse_html
from src.sections import get_section_lookup
from src.infoboxes import (
    get_infoboxes,
    get_infobox_title,
    get_infobox_rows,
    classify_field,
    extract_field,
    extract_infobox_fields,
    extract_infoboxes,
)

@pytest.mark.parametrize('html, expected', [
    ('<table></table>', 0),
    ('<table class="infobox"></table>', 1),
    ('<table class="infobox biography"></table>', 1),
    ('<table class="infobox biota"></table>', 1),
    ('<table class="infobox ib-chembox"></table>', 1),
    ('<div class="infobox"></div>', 0),
    (
        '<table class="infobox"></table>'
        '<table class="infobox"></table>',
        2,
    ),
    (
        '<table class="infobox"></table>'
        '<table class="wikitable"></table>',
        1,
    ),
    (
        '<table class="infobox"><tr><td>'
        '<table class="infobox"></table>'
        '</td></tr></table>',
        2,
    ),
])
def test_get_infoboxes(html, expected):
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')

    assert len(get_infoboxes(content)) == expected

@pytest.mark.parametrize('html, expected', [
    (
        '<tr><th class="infobox-title">Hydrogen</th></tr>',
        'Hydrogen',
    ),
    (
        '<tr><th class="infobox-above">Albert Einstein</th></tr>',
        'Albert Einstein',
    ),
    (
        '<tr><th class="infobox-title">'
        '<a href="Hydrogen">Hydrogen</a></th></tr>',
        'Hydrogen',
    ),
    (
        '<tr><th class="infobox-title">H<sub>2</sub>O</th></tr>',
        'H_{2}O',
    ),
    (
        '<tr><th class="infobox-title">  Geometry  </th></tr>',
        'Geometry',
    ),
    (
        '<tr><th class="infobox-title"></th></tr>',
        None,
    ),
    (
        '<tr><th>Ordinary heading</th></tr>',
        None,
    ),
    (
        '<tr><th class="infobox-title">数学</th></tr>',
        '数学',
    ),
])
def test_get_infobox_title(html, expected):
    html = f'<table class="infobox">{html}</table>'
    document = parse_html(html.encode('utf-8'))
    node = document.css_first('table.infobox')

    assert get_infobox_title(node) == expected

@pytest.mark.parametrize('html, expected', [
    (
        '<table class="infobox"></table>',
        0,
    ),
    (
        '<table class="infobox">'
        '<tr><td>Value</td></tr></table>',
        1,
    ),
    (
        '<table class="infobox">'
        '<tr><th>Label</th><td>Value</td></tr>'
        '<tr><td>Another value</td></tr></table>',
        2,
    ),
    (
        '<table class="infobox"><tbody>'
        '<tr><td>Value</td></tr>'
        '</tbody></table>',
        1,
    ),
    (
        '<table class="infobox">'
        '<thead><tr><th>Heading</th></tr></thead>'
        '<tbody><tr><td>Value</td></tr></tbody>'
        '<tfoot><tr><td>Footer</td></tr></tfoot>'
        '</table>',
        3,
    ),
    (
        '<table class="infobox"><tr><td>'
        '<table><tr><td>Nested value</td></tr></table>'
        '</td></tr></table>',
        1,
    ),
    (
        '<table class="infobox"><tr><td>'
        '<table class="infobox">'
        '<tr><td>Nested infobox</td></tr></table>'
        '</td></tr>'
        '<tr><td>Outer value</td></tr></table>',
        2,
    ),
])
def test_get_infobox_rows(html, expected):
    document = parse_html(html.encode('utf-8'))
    node = document.css_first('table.infobox')

    rows = get_infobox_rows(node)

    assert len(rows) == expected
    assert all(row.tag == 'tr' for row in rows)

@pytest.mark.parametrize('html, expected', [
    ('', None),
    ('<th>Heading</th>', 'heading'),
    ('<td>Value</td>', 'unlabelled'),
    ('<th>Label</th><td>Value</td>', 'labelled'),
    ('<td>Label</td><td>Value</td>', 'labelled'),
    (
        '<td class="infobox-header">Heading</td>',
        'heading',
    ),
    (
        '<th class="infobox-header" colspan="2">Heading</th>',
        'heading',
    ),
    (
        '<td class="infobox-data">Value</td>',
        'unlabelled',
    ),
    (
        '<th class="infobox-label">Label</th>'
        '<td class="infobox-data">Value</td>',
        'labelled',
    ),
    (
        '<th>Label</th><td>First</td><td>Second</td>',
        'labelled',
    ),
])
def test_classify_field(html, expected):
    html = f'<table><tr>{html}</tr></table>'
    document = parse_html(html.encode('utf-8'))
    row = document.css_first('tr')

    cells = [
        child for child in row.iter()
        if child.tag in ('th', 'td')
    ]

    assert classify_field(cells) == expected

@pytest.mark.parametrize('html, field_type, label, value', [
    (
        '<th>Symbol</th><td>H</td>',
        'labelled', 'Symbol', 'H',
    ),
    (
        '<th>Properties</th>',
        'heading', 'Properties', None,
    ),
    (
        '<td>Standalone value</td>',
        'unlabelled', None, 'Standalone value',
    ),
    (
        '<th>Formula</th><td>H<sub>2</sub>O</td>',
        'labelled', 'Formula', 'H_{2}O',
    ),
    (
        '<th>Area</th><td>100 km<sup>2</sup></td>',
        'labelled', 'Area', '100 km^{2}',
    ),
    (
        '<th>Values</th><td>First</td><td>Second</td>',
        'labelled', 'Values', 'First\nSecond',
    ),
    (
        '<th>Elements</th>'
        '<td><ul><li>Hydrogen</li><li>Helium</li></ul></td>',
        'labelled', 'Elements', 'Hydrogen\nHelium',
    ),
    (
        '<th>Population</th><td>1000'
        '<sup class="reference">'
        '<a href="#cite_note-1">[1]</a></sup></td>',
        'labelled', 'Population', '1000',
    ),
    (
        '<th>Name</th><td>שלום</td>',
        'labelled', 'Name', 'שלום',
    ),
    (
        '<th>Unknown</th><td></td>',
        'labelled', 'Unknown', None,
    ),
])
def test_extract_field(html, field_type, label, value):
    html = f'<table><tr>{html}</tr></table>'
    document = parse_html(html.encode('utf-8'))
    row = document.css_first('tr')

    cells = [
        child for child in row.iter()
        if child.tag in ('th', 'td')
    ]

    field = extract_field(cells, 'Hydrogen')

    assert field['type'] == field_type
    assert field['label'] == label
    assert field['value'] == value

def test_extract_infobox_fields():
    html = '''
    <table class="infobox">
        <tr><th class="infobox-above">Hydrogen</th></tr>
        <tr><th>Symbol</th><td>H</td></tr>
        <tr><th class="infobox-header">Properties</th></tr>
        <tr><th>Atomic number</th><td>1</td></tr>
        <tr><th>Atomic mass</th><td>1.008</td></tr>
        <tr><th class="infobox-header">History</th></tr>
        <tr><th>Discovery</th><td>1766</td></tr>
    </table>
    '''

    document = parse_html(html.encode('utf-8'))
    node = document.css_first('table.infobox')

    fields = extract_infobox_fields(node, 'Hydrogen')

    assert len(fields) == 6

    assert [field['index'] for field in fields] == list(range(6))

    assert [field['type'] for field in fields] == [
        'labelled', 'heading', 'labelled',
        'labelled', 'heading', 'labelled',
    ]

    assert [field['label'] for field in fields] == [
        'Symbol', 'Properties', 'Atomic number',
        'Atomic mass', 'History', 'Discovery',
    ]

    assert [field['parent_index'] for field in fields] == [
        None, None, 1, 1, None, 4,
    ]

def test_extract_infoboxes():
    html = '''
    <table class="infobox biography">
        <caption>Physicist</caption>
        <tr><th class="infobox-above">Albert Einstein</th></tr>
        <tr>
            <th>Born</th>
            <td>
                <span class="bday" itemprop="birthDate">1879-03-14</span>
            </td>
        </tr>
        <tr>
            <th>Field</th>
            <td>
                <a href="Physics">Physics</a>
                <sup class="reference">
                    <a href="#cite_note-1">[1]</a>
                </sup>
            </td>
        </tr>
    </table>
    <h2>Scientific work</h2>
    <table class="infobox">
        <tr><th>Equation</th><td>E = mc<sup>2</sup></td></tr>
    </table>
    <table class="wikitable">
        <tr><td>Ordinary table</td></tr>
    </table>
    '''

    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    lookup = get_section_lookup(content)

    records = extract_infoboxes(
        content, 'Albert_Einstein', lookup
    )

    assert len(records) == 2
    assert [record['index'] for record in records] == [0, 1]
    assert [record['section_index'] for record in records] == [
        None, 0,
    ]
    assert all(
        record['path'] == 'Albert_Einstein'
        for record in records
    )

    first, second = records

    assert first['classes'] == ['infobox', 'biography']
    assert first['title'] == 'Albert Einstein'
    assert first['caption'] == 'Physicist'
    assert len(first['fields']) == 2

    born, field = first['fields']

    assert born['label'] == 'Born'
    assert born['value'] == '1879-03-14'
    assert born['semantic_attributes'] == [
        {
            'tag': 'span',
            'text': '1879-03-14',
            'attributes': {
                'class': 'bday',
                'itemprop': 'birthDate',
            },
        }
    ]

    assert field['label'] == 'Field'
    assert field['value'] == 'Physics'
    assert field['reference_ids'] == ['cite_note-1']
    assert [
        link['target_path'] for link in field['links']
    ] == ['Physics']

    assert second['title'] is None
    assert second['caption'] is None
    assert second['fields'][0]['value'] == 'E = mc^{2}'
