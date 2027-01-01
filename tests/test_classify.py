import pytest

from src.reader import parse_html
from src.classify import (
    get_namespace,
    get_article_content,
    classify_title,
    classify_namespace,
    classify_structure,
    classify_article,
    get_disambiguation_links,
    is_unavailable,
    is_corpus_eligible,
)

@pytest.mark.parametrize('html, expected', [
    ('<body class="ns-0"></body>', 0),
    ('<body class="ns-100"></body>', 100),
    ('<body class="ns-14"></body>', 14),
    ('<body class="ns--1"></body>', -1),
    ('<body class="other ns-0 skin"></body>', 0),
    ('<body class="ns-1000"></body>', 1000),
    ('<body class="other"></body>', None),
    ('<body></body>', None),
])
def test_get_namespace(html, expected):
    document = parse_html(html.encode('utf-8'))
    assert get_namespace(document) == expected

@pytest.mark.parametrize('html, expected', [
    (
        '<div id="mw-content-text">'
        '<div class="mw-parser-output">Mathematics</div></div>',
        'Mathematics',
    ),
    (
        '<div class="mw-parser-output">Mathematics</div>',
        None,
    ),
    (
        '<div id="mw-content-text">Mathematics</div>',
        None,
    ),
    ('<body></body>', None),
])
def test_get_article_content(html, expected):
    document = parse_html(html.encode('utf-8'))
    content = get_article_content(document)
    text = content.text() if content is not None else None

    assert text == expected

@pytest.mark.parametrize('title, expected', [
    ('List of mathematicians', ['list']),
    ('Lists of mathematics topics', ['list']),
    ('Outline of physics', ['outline']),
    ('Index of physics articles', ['index']),
    ('Glossary of mathematics', ['glossary']),
    ('Timeline of mathematics', ['timeline']),
    ('Timelines of history', ['timeline']),
    ('Mercury (disambiguation)', ['disambiguation']),
    ('LIST OF COUNTRIES', ['list']),
    ('List of terms (disambiguation)', ['list', 'disambiguation']),
    ('Mathematics', []),
    ('Linked list', []),
    ('Mercury', []),
])
def test_classify_title(title, expected):
    assert classify_title(title) == expected

@pytest.mark.parametrize('namespace, expected', [
    (0, []),
    (100, ['portal']),
    (14, []),
    (-1, []),
    (None, []),
])
def test_classify_namespace(namespace, expected):
    assert classify_namespace(namespace) == expected

@pytest.mark.parametrize('html, expected', [
    ('<div><dl class="glossary"></dl></div>', ['glossary']),
    ('<div><dl></dl></div>', []),
    ('<div><ul><li>Item</li></ul></div>', []),
    ('<div><table><tr><td>Item</td></tr></table></div>', []),
    ('<div><p>Article text</p></div>', []),
])
def test_classify_structure(html, expected):
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    assert classify_structure(content) == expected

@pytest.mark.parametrize('title, namespace, html, expected', [
    ('Mathematics', 0, '<p>Text</p>', []),
    ('Portal:Mathematics', 100, '<p>Text</p>', ['portal']),
    ('Glossary of mathematics', 0,
     '<dl class="glossary"></dl>', ['glossary']),
    ('List of terms', 0,
     '<dl class="glossary"></dl>', ['glossary', 'list']),
    ('Mercury (disambiguation)', 0, None, ['disambiguation']),
])
def test_classify_article(title, namespace, html, expected):
    content = None
    if html is not None:
        document = parse_html(html.encode('utf-8'))
        content = document.css_first('body')

    assert classify_article(title, namespace, content) == expected

def test_get_disambiguation_links():
    html = '''
    <div>
        <a href="Mercury" class="mw-disambig">Mercury</a>
        <a href="Java" class="mw-redirect mw-disambig">Java</a>
        <a href="Mathematics">Mathematics</a>
        <a class="mw-disambig">Missing target</a>
    </div>
    '''
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')

    assert get_disambiguation_links(content) == ['Mercury', 'Java']

@pytest.mark.parametrize('html, expected', [
    (
        '<link href="download_error_placeholder.css" '
        'rel="stylesheet">',
        True,
    ),
    (
        '<link href="../assets/download_error_placeholder.css" '
        'rel="stylesheet">',
        True,
    ),
    ('<link href="article.css" rel="stylesheet">', False),
    ('<body>Article text</body>', False),
])
def test_is_unavailable(html, expected):
    document = parse_html(html.encode('utf-8'))
    assert is_unavailable(document) == expected
@pytest.mark.parametrize('namespace, classifications, expected', [
    (0, [], True),
    (0, ['list'], False),
    (0, ['disambiguation'], False),
    (0, ['glossary'], True),
    (0, ['outline'], True),
    (0, ['index'], True),
    (0, ['timeline'], True),
    (0, ['glossary', 'list'], False),
    (100, ['portal'], False),
    (14, [], False),
    (None, [], False),
])
def test_is_corpus_eligible(namespace, classifications, expected):
    assert is_corpus_eligible(namespace, classifications) == expected
