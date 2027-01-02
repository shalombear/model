import pytest
from selectolax.lexbor import LexborHTMLParser

from src.extract import extract_html, extract_document
from src.tables import serialize, serialize_table
from src.reader import parse_html

@pytest.mark.parametrize('html, expected', [
    (
        '<div>Ordinary text</div>',
        'Ordinary text',
    ),
    (
        '<div>Text<sup class="reference">[1]</sup></div>',
        'Text',
    ),
    (
        '<div>H<sub>2</sub>O</div>',
        'H_{2}O',
    ),
    (
        '<div>x<sup>2</sup></div>',
        'x^{2}',
    ),
    (
        '<div><math alttext="x^2">Expression</math></div>',
        'x^2',
    ),
    ('<div>A<style>CSS</style>B</div>', 'AB'),
    ('<div>A<script>JavaScript</script>B</div>', 'AB'),
    ('<div>A<link rel="stylesheet" href="style.css">B</div>', 'AB'),
    ('<div>A<noscript>Fallback content</noscript>B</div>', 'AB'),
])
def test_serialize(html, expected):
    document = parse_html(html.encode('utf-8'))
    node = document.css_first('div')

    original = node.html

    assert serialize(node) == expected
    assert node.html == original

def test_serialize_inline_text():
    document = LexborHTMLParser(
        '<p>This is <b>bold</b> and <i>italic</i> text.</p>'
    )
    node = document.css_first('p')

    assert serialize(node) == 'This is bold and italic text.'

def test_serialize_paragraphs():
    document = LexborHTMLParser(
        '<div><p>First paragraph.</p><p>Second paragraph.</p></div>'
    )
    node = document.css_first('div')

    assert serialize(node) == 'First paragraph.\n\nSecond paragraph.\n\n'

def test_serialize_nested_list():
    document = LexborHTMLParser(
        '<ul><li>Parent<ul><li>Child</li></ul></li></ul>'
    )
    node = document.css_first('ul')

    assert serialize(node) == 'Parent\nChild\n\n'

def test_serialize_table():
    document = LexborHTMLParser(
        '<table>'
        '<tr><th>Element</th><th>Symbol</th></tr>'
        '<tr><td>Hydrogen</td><td>H</td></tr>'
        '</table>'
    )
    table = document.css_first('table')

    assert serialize_table(table) == 'Element\tSymbol\nHydrogen\tH'

def test_serialize_infobox():
    document = LexborHTMLParser(
        '<table class="infobox">'
        '<tr><th colspan="2">Hydrogen</th></tr>'
        '<tr><th>Symbol</th><td>H</td></tr>'
        '</table>'
    )
    table = document.css_first('table')

    assert serialize_table(table) == 'Hydrogen\nSymbol: H'

def test_serialize_table_caption():
    document = LexborHTMLParser(
        '<table>'
        '<caption>Chemical elements</caption>'
        '<tr><td>Hydrogen</td><td>H</td></tr>'
        '</table>'
    )
    table = document.css_first('table')

    assert serialize_table(table) == 'Chemical elements\nHydrogen\tH'


def test_serialize_table_colspan():
    document = LexborHTMLParser(
        '<table>'
        '<tr><th colspan="2">Elements</th></tr>'
        '<tr><td>Hydrogen</td><td>Helium</td></tr>'
        '</table>'
    )
    table = document.css_first('table')

    assert serialize_table(table) == 'Elements\t\nHydrogen\tHelium'


def test_serialize_table_rowspan():
    document = LexborHTMLParser(
        '<table>'
        '<tr><td rowspan="2">Group</td><td>Hydrogen</td></tr>'
        '<tr><td>Lithium</td></tr>'
        '</table>'
    )
    table = document.css_first('table')

    assert serialize_table(table) == 'Group\tHydrogen\n\tLithium'


def test_serialize_nested_table():
    document = LexborHTMLParser(
        '<table>'
        '<tr><td>'
        '<table><tr><td>Nested content</td></tr></table>'
        '</td><td>Outer content</td></tr>'
        '</table>'
    )
    table = document.css_first('table')

    assert serialize_table(table) == 'Nested content\tOuter content'

def test_extract_non_main_namespace():
    html = (
        '<body class="ns-100">'
        '<div id="mw-content-text"><div class="mw-parser-output">'
        '<p>Portal content.</p>'
        '</div></div></body>'
    )

    assert extract_html(html) is None

def test_extract_math():
    html = (
        '<body class="ns-0">'
        '<div id="mw-content-text"><div class="mw-parser-output">'
        '<p><math alttext="x^2"><mi>x</mi></math></p>'
        '<p>H<sub>2</sub>O and m<sup>2</sup></p>'
        '</div></div></body>'
    )

    assert extract_html(html) == 'x^2\n\nH_{2}O and m^{2}'


def test_extract_preformatted():
    code = 'def example():\n    return 42'

    html = (
        '<body class="ns-0">'
        '<div id="mw-content-text"><div class="mw-parser-output">'
        f'<pre>{code}</pre>'
        '</div></div></body>'
    )

    assert extract_html(html) == '\n\n' + code + '\n\n'


def test_extract_unicode():
    expected = 'עִבְרִית, Ἑλληνική, 中文, [ivˈʁit]'

    html = (
        '<body class="ns-0">'
        '<div id="mw-content-text"><div class="mw-parser-output">'
        f'<p>{expected}</p>'
        '</div></div></body>'
    )

    assert extract_html(html) == expected


def test_extract_filtering():
    html = (
        '<body class="ns-0">'
        '<div id="mw-content-text"><div class="mw-parser-output">'
        '<div class="hatnote">Disambiguation</div>'
        '<p>Article content.<sup class="reference">[1]</sup></p>'
        '<div class="navbox">Navigation</div>'
        '<div class="reflist">References</div>'
        '<script>javascript();</script>'
        '</div></div></body>'
    )

    assert extract_html(html) == 'Article content.'

def test_extract_overlapping_drops():
    html = (
        '<body class="ns-0">'
        '<div id="mw-content-text"><div class="mw-parser-output">'
        '<div class="navbox authority-control">'
        '<span class="reference metadata">Excluded</span>'
        '<div class="sidebar">Nested exclusion</div>'
        '</div>'
        '<p>Retained content.</p>'
        '</div></div></body>'
    )

    assert extract_html(html) == 'Retained content.'

def test_extract_document():
    html = (
        '<body class="ns-0">'
        '<div id="mw-content-text"><div class="mw-parser-output">'
        '<p>Article content.</p>'
        '</div></div></body>'
    )

    document = parse_html(html.encode('utf-8'))

    assert extract_document(document) == 'Article content.'

@pytest.mark.parametrize('attribute', [
    'id="toc"',
    'class="toc"',
])
def test_extract_toc_removal(attribute):
    html = (
        '<body class="ns-0">'
        '<div id="mw-content-text"><div class="mw-parser-output">'
        '<p>Introduction.</p>'
        f'<div {attribute}>'
        '<h2>Contents</h2>'
        '<ul><li>History</li></ul>'
        '</div>'
        '<p>Article content.</p>'
        '</div></div></body>'
    )

    assert extract_html(html) == 'Introduction.\n\nArticle content.'