import pytest

from src.reader import parse_html
from src.sections import get_section_lookup
from src.tables import (
    parse_span,
    get_table_rows,
    get_row_cells,
    get_tables,
    get_table_caption,
    extract_cell,
    extract_row,
    extract_tables,
)

@pytest.mark.parametrize('value, expected', [
    ('1', 1),
    ('2', 2),
    ('10', 10),
    ('0', 1),
    ('', 1),
    ('invalid', 1),
    ('-2', 1),
    (' 3 ', 3),
    ('4px', 4),
    ('2.5', 2),
])
def test_parse_span(value, expected):
    assert parse_span(value) == expected

@pytest.mark.parametrize('html, expected', [
    ('<table></table>', 0),
    (
        '<table><tr><td>Value</td></tr></table>',
        1,
    ),
    (
        '<table>'
        '<tr><th>Heading</th></tr>'
        '<tr><td>Value</td></tr>'
        '</table>',
        2,
    ),
    (
        '<table><tbody>'
        '<tr><td>Value</td></tr>'
        '</tbody></table>',
        1,
    ),
    (
        '<table>'
        '<thead><tr><th>Heading</th></tr></thead>'
        '<tbody><tr><td>Value</td></tr></tbody>'
        '<tfoot><tr><td>Footer</td></tr></tfoot>'
        '</table>',
        3,
    ),
    (
        '<table><tr><td>'
        '<table><tr><td>Nested value</td></tr></table>'
        '</td></tr></table>',
        1,
    ),
    (
        '<table>'
        '<tr><td>First</td></tr>'
        '<tr><td><table>'
        '<tr><td>Nested value</td></tr>'
        '</table></td></tr>'
        '<tr><td>Last</td></tr>'
        '</table>',
        3,
    ),
])
def test_get_table_rows(html, expected):
    document = parse_html(html.encode('utf-8'))
    table = document.css_first('table')

    rows = get_table_rows(table)

    assert len(rows) == expected
    assert all(row.tag == 'tr' for row in rows)

@pytest.mark.parametrize('html, expected', [
    ('', []),
    ('<td>Value</td>', ['td']),
    ('<th>Heading</th>', ['th']),
    (
        '<th>Label</th><td>Value</td>',
        ['th', 'td'],
    ),
    (
        '<td>First</td><td>Second</td><td>Third</td>',
        ['td', 'td', 'td'],
    ),
    (
        '<th colspan="2">Heading</th>',
        ['th'],
    ),
    (
        '<td rowspan="2">Value</td><td>Other</td>',
        ['td', 'td'],
    ),
    (
        '<td><table><tr><td>Nested</td></tr></table></td>'
        '<td>Outer</td>',
        ['td', 'td'],
    ),
])
def test_get_row_cells(html, expected):
    html = f'<table><tr>{html}</tr></table>'
    document = parse_html(html.encode('utf-8'))
    row = document.css_first('tr')

    cells = get_row_cells(row)

    assert [cell.tag for cell in cells] == expected

@pytest.mark.parametrize('html, expected', [
    ('<table></table>', 0),
    ('<table class="wikitable"></table>', 1),
    ('<table class="wikitable sortable"></table>', 1),
    ('<table class="infobox"></table>', 0),
    ('<table class="wikitable infobox"></table>', 0),
    ('<table class="navbox"></table>', 0),
    ('<div class="wikitable"></div>', 0),
    (
        '<table class="wikitable"></table>'
        '<table class="wikitable"></table>',
        2,
    ),
    (
        '<table class="wikitable"></table>'
        '<table class="infobox"></table>'
        '<table></table>',
        1,
    ),
])
def test_get_tables(html, expected):
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')

    assert len(get_tables(content)) == expected

@pytest.mark.parametrize('html, expected', [
    (
        '<table></table>',
        None,
    ),
    (
        '<table><caption>Elements</caption></table>',
        'Elements',
    ),
    (
        '<table><caption></caption></table>',
        None,
    ),
    (
        '<table><caption>  Elements  </caption></table>',
        'Elements',
    ),
    (
        '<table><caption><b>Chemical</b> elements</caption></table>',
        'Chemical elements',
    ),
    (
        '<table><caption>H<sub>2</sub>O properties</caption></table>',
        'H_{2}O properties',
    ),
    (
        '<table><caption>Elements'
        '<sup class="reference">[1]</sup></caption></table>',
        'Elements',
    ),
    (
        '<table><tr><td><table>'
        '<caption>Nested caption</caption>'
        '</table></td></tr></table>',
        None,
    ),
    (
        '<table><caption>Outer caption</caption>'
        '<tr><td><table><caption>Nested caption</caption>'
        '</table></td></tr></table>',
        'Outer caption',
    ),
    (
        '<table><caption>数学</caption></table>',
        '数学',
    ),
])
def test_get_table_caption(html, expected):
    document = parse_html(html.encode('utf-8'))
    table = document.css_first('table')

    assert get_table_caption(table) == expected

@pytest.mark.parametrize(
    'html, text, rowspan, colspan, scope, sort_value',
    [
        ('<td>Hydrogen</td>', 'Hydrogen', 1, 1, None, None),
        ('<td></td>', None, 1, 1, None, None),
        (
            '<th scope="col">Element</th>',
            'Element', 1, 1, 'col', None,
        ),
        (
            '<td rowspan="3">Group</td>',
            'Group', 3, 1, None, None,
        ),
        (
            '<td colspan="2">Elements</td>',
            'Elements', 1, 2, None, None,
        ),
        (
            '<td rowspan="2" colspan="3">Group</td>',
            'Group', 2, 3, None, None,
        ),
        (
            '<td data-sort-value="1000">1,000</td>',
            '1,000', 1, 1, None, '1000',
        ),
        (
            '<td>H<sub>2</sub>O</td>',
            'H_{2}O', 1, 1, None, None,
        ),
        (
            '<td>100 km<sup>2</sup></td>',
            '100 km^{2}', 1, 1, None, None,
        ),
        (
            '<td>Hydrogen<sup class="reference">'
            '<a href="#cite_note-1">[1]</a></sup></td>',
            'Hydrogen', 1, 1, None, None,
        ),
        (
            '<td>שלום</td>',
            'שלום', 1, 1, None, None,
        ),
    ],
)
def test_extract_cell(
    html, text, rowspan, colspan, scope, sort_value
):
    document = parse_html(
        f'<table><tr>{html}</tr></table>'.encode('utf-8')
    )
    cell = document.css_first('td, th')

    record = extract_cell(cell, 'Hydrogen', 2)

    assert record['column_index'] == 2
    assert record['type'] == cell.tag
    assert record['text'] == text
    assert record['rowspan'] == rowspan
    assert record['colspan'] == colspan
    assert record['scope'] == scope
    assert record['sort_value'] == sort_value
    assert record['attributes'] == dict(cell.attributes)

@pytest.mark.parametrize('html, occupied, expected', [
    (
        '<td>A</td><td>B</td>',
        {},
        [0, 1],
    ),
    (
        '<th>Label</th><td>Value</td>',
        {},
        [0, 1],
    ),
    (
        '<td colspan="2">A</td><td>B</td>',
        {},
        [0, 2],
    ),
    (
        '<td>A</td><td>B</td>',
        {0: 2},
        [1, 2],
    ),
    (
        '<td>A</td><td>B</td>',
        {1: 2},
        [0, 2],
    ),
    (
        '<td>A</td><td>B</td>',
        {0: 2, 1: 2},
        [2, 3],
    ),
    (
        '<td colspan="2">A</td><td>B</td>',
        {0: 2},
        [1, 3],
    ),
    (
        '<td rowspan="2">A</td><td>B</td>',
        {},
        [0, 1],
    ),
    (
        '',
        {},
        [],
    ),
])
def test_extract_row(html, occupied, expected):
    document = parse_html(
        f'<table><tr class="example">{html}</tr></table>'
        .encode('utf-8')
    )
    row = document.css_first('tr')

    occupied = occupied.copy()

    record = extract_row(row, 'Mathematics', 3, occupied)

    assert record['index'] == 3
    assert record['classes'] == ['example']
    assert [
        cell['column_index'] for cell in record['cells']
    ] == expected

    for cell in record['cells']:
        if cell['rowspan'] > 1:
            for offset in range(cell['colspan']):
                column = cell['column_index'] + offset
                assert occupied[column] == cell['rowspan']

def test_extract_tables():
    html = '''
    <table class="wikitable sortable">
        <caption>Chemical elements</caption>
        <tr>
            <th scope="col">Group</th>
            <th scope="col">Element</th>
            <th scope="col">Atomic number</th>
        </tr>
        <tr>
            <td rowspan="2">Group 1</td>
            <td><a href="Hydrogen">Hydrogen</a></td>
            <td data-sort-value="1">1</td>
        </tr>
        <tr>
            <td>
                <a href="Lithium">Lithium</a>
                <sup class="reference">
                    <a href="#cite_note-1">[1]</a>
                </sup>
            </td>
            <td data-sort-value="3">3</td>
        </tr>
    </table>
    <h2>Properties</h2>
    <table class="wikitable">
        <tr><th colspan="2">Properties</th></tr>
        <tr><td>Formula</td><td>H<sub>2</sub></td></tr>
    </table>
    <table class="infobox">
        <tr><td>Excluded infobox</td></tr>
    </table>
    <table>
        <tr><td>Unmarked table</td></tr>
    </table>
    '''

    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    lookup = get_section_lookup(content)

    records = extract_tables(content, 'Chemical_element', lookup)

    assert len(records) == 2
    assert [record['index'] for record in records] == [0, 1]
    assert [record['section_index'] for record in records] == [
        None, 0,
    ]
    assert all(
        record['path'] == 'Chemical_element'
        for record in records
    )

    first, second = records

    assert first['caption'] == 'Chemical elements'
    assert first['classes'] == ['wikitable', 'sortable']
    assert len(first['rows']) == 3

    header, hydrogen, lithium = first['rows']

    assert header['cells'][0]['scope'] == 'col'
    assert hydrogen['cells'][0]['rowspan'] == 2

    assert [
        cell['column_index'] for cell in hydrogen['cells']
    ] == [0, 1, 2]

    assert [
        cell['column_index'] for cell in lithium['cells']
    ] == [1, 2]

    assert hydrogen['cells'][1]['links'][0]['target_path'] == (
        'Hydrogen'
    )
    assert lithium['cells'][0]['text'] == 'Lithium'
    assert lithium['cells'][0]['reference_ids'] == ['cite_note-1']
    assert len(lithium['cells'][0]['links']) == 1
    assert lithium['cells'][1]['sort_value'] == '3'

    assert second['caption'] is None
    assert second['rows'][0]['cells'][0]['colspan'] == 2
    assert second['rows'][1]['cells'][1]['text'] == 'H_{2}'
