import pytest

from src.reader import parse_html
from src.sections import get_section_lookup
from src.expressions import (
    get_expressions,
    extract_expression,
    extract_expressions,
)

@pytest.mark.parametrize('html, expected', [
    ('<p>Ordinary text</p>', 0),
    ('<math><mi>x</mi></math>', 1),
    (
        '<math><mi>x</mi></math>'
        '<math><mi>y</mi></math>',
        2,
    ),
    (
        '<span class="mwe-math-element">'
        '<math><mi>x</mi></math></span>',
        1,
    ),
    ('<span class="math">x + y</span>', 0),
    ('<p>H<sub>2</sub>O</p>', 0),
    ('<p>x<sup>2</sup></p>', 0),
    ('<math></math>', 1),
])
def test_get_expressions(html, expected):
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')

    expressions = get_expressions(content)

    assert len(expressions) == expected
    assert all(node.tag == 'math' for node in expressions)

@pytest.mark.parametrize('html, latex, display_type', [
    (
        '<math alttext="x^2"><mi>x</mi></math>',
        'x^2', None,
    ),
    (
        '<math><annotation encoding="application/x-tex">'
        'x^2</annotation></math>',
        'x^2', None,
    ),
    (
        '<math alttext="x" display="block"><mi>x</mi></math>',
        'x', 'block',
    ),
    (
        '<math alttext="x" display="inline"><mi>x</mi></math>',
        'x', 'inline',
    ),
    (
        '<span class="mwe-math-element-block">'
        '<math alttext="x"></math></span>',
        'x', 'block',
    ),
    (
        '<span class="mwe-math-element-inline">'
        '<math alttext="x"></math></span>',
        'x', 'inline',
    ),
    (
        '<math><mi>x</mi></math>',
        None, None,
    ),
    (
        '<math alttext="α + β"></math>',
        'α + β', None,
    ),
    (
        '<math alttext="x"><annotation encoding="application/x-tex">'
        'y</annotation></math>',
        'x', None,
    ),
    (
        '<math></math>',
        None, None,
    ),
])
def test_extract_expression(html, latex, display_type):
    document = parse_html(html.encode('utf-8'))
    node = document.css_first('math')

    original = node.html
    record = extract_expression(node)

    assert record['latex'] == latex
    assert record['display_type'] == display_type
    assert record['mathml'] == original
    assert node.html == original

def test_extract_expressions():
    html = '''
    <p><math alttext="x^2" display="inline"></math></p>
    <h2>Algebra</h2>
    <math alttext="x + y" display="block"></math>
    <math alttext="x^2" display="inline"></math>
    <h2>Geometry</h2>
    <math alttext="a^2 + b^2 = c^2"></math>
    '''

    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    lookup = get_section_lookup(content)

    records = extract_expressions(
        content, 'Mathematics', lookup
    )

    assert len(records) == 4
    assert [record['index'] for record in records] == [0, 1, 2, 3]
    assert all(
        record['path'] == 'Mathematics'
        for record in records
    )

    assert [record['section_index'] for record in records] == [
        None, 0, 0, 1,
    ]

    assert [record['latex'] for record in records] == [
        'x^2',
        'x + y',
        'x^2',
        'a^2 + b^2 = c^2',
    ]

    assert [record['display_type'] for record in records] == [
        'inline', 'block', 'inline', None,
    ]

    assert all(record['mathml'] for record in records)
