import pytest

from src.reader import parse_html
from src.sections import get_section_lookup
from src.linguistics import (
    get_linguistic_nodes,
    parse_language_tag,
    classify_linguistic_node,
    extract_linguistic_node,
    extract_linguistics,
)

@pytest.mark.parametrize('html, expected', [
    ('<p>Ordinary text</p>', 0),
    ('<span class="IPA">ɛ</span>', 1),
    ('<span lang="he">שלום</span>', 1),
    ('<span class="tr">shalom</span>', 1),
    ('<span class="transliteration">shalom</span>', 1),
    ('<span class="IPA" lang="en-fonipa">ɛ</span>', 1),
    (
        '<span lang="he">שלום</span>'
        '<span lang="grc">λόγος</span>',
        2,
    ),
    (
        '<span lang="en">'
        '<span class="IPA">ɛ</span></span>',
        2,
    ),
    ('<span dir="rtl">שלום</span>', 0),
    ('<span class="unrelated">Text</span>', 0),
    ('<div lang="en">Ordinary article text</div>', 0),
    (
            '<div lang="en">'
            '<p>Ordinary article text</p>'
            '<span lang="he">שלום</span>'
            '<span class="IPA">ɛ</span>'
            '</div>',
            2,
    ),
    ('<blockquote lang="grc">λόγος</blockquote>', 1),
    ('<i lang="la">verbum</i>', 1),
    ('<b lang="he">שלום</b>', 1),
    ('<q lang="en">Word</q>', 1),
])
def test_get_linguistic_nodes(html, expected):
    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')

    assert len(get_linguistic_nodes(content)) == expected

@pytest.mark.parametrize('tag, language, script, notation', [
    (None, None, None, None),
    ('', None, None, None),
    ('en', 'en', None, None),
    ('he', 'he', None, None),
    ('grc', 'grc', None, None),
    ('hbo', 'hbo', None, None),
    ('akk', 'akk', None, None),
    ('he-Latn', 'he', 'Latn', None),
    ('zh-Hant', 'zh', 'Hant', None),
    ('en-US', 'en', None, None),
    ('en-fonipa', 'en', None, 'fonipa'),
    ('und-Latn-fonipa', 'und', 'Latn', 'fonipa'),
    ('fi-fonupa', 'fi', None, 'fonupa'),
    ('en-fonxsamp', 'en', None, 'fonxsamp'),
    ('HE-latn', 'he', 'Latn', None),
    ('zh-Hans-CN', 'zh', 'Hans', None),
])
def test_parse_language_tag(tag, language, script, notation):
    assert parse_language_tag(tag) == {
        'language': language,
        'script': script,
        'notation': notation,
    }

@pytest.mark.parametrize('html, expected', [
    (
        '<span class="IPA">ɛ</span>',
        'pronunciation',
    ),
    (
        '<span lang="en-fonipa">ɛ</span>',
        'pronunciation',
    ),
    (
        '<span lang="fi-fonupa">Text</span>',
        'phonetic_notation',
    ),
    (
        '<span lang="en-fonxsamp">Text</span>',
        'phonetic_notation',
    ),
    (
        '<span class="tr">shalom</span>',
        'transliteration',
    ),
    (
        '<span class="transliteration">shalom</span>',
        'transliteration',
    ),
    (
        '<span lang="he">שלום</span>',
        'language_sample',
    ),
    (
        '<span lang="he-Latn">shalom</span>',
        'language_sample',
    ),
    (
        '<span class="IPA tr" lang="en-fonipa">ɛ</span>',
        'pronunciation',
    ),
    (
        '<span class="tr" lang="en-fonupa">Text</span>',
        'phonetic_notation',
    ),
    (
        '<span>Text</span>',
        'language_sample',
    ),
])
def test_classify_linguistic_node(html, expected):
    document = parse_html(html.encode('utf-8'))
    node = document.css_first('span')
    language = parse_language_tag(node.attributes.get('lang'))

    assert classify_linguistic_node(node, language) == expected

@pytest.mark.parametrize(
    'html, text, language_tag, direction, node_type',
    [
        (
            '<span lang="he" dir="rtl">שלום</span>',
            'שלום', 'he', 'rtl', 'language_sample',
        ),
        (
            '<span lang="grc">λόγος</span>',
            'λόγος', 'grc', None, 'language_sample',
        ),
        (
            '<span class="IPA" lang="en-fonipa">[ɛ]</span>',
            '[ɛ]', 'en-fonipa', None, 'pronunciation',
        ),
        (
            '<span class="IPA">[ʃ]</span>',
            '[ʃ]', None, None, 'pronunciation',
        ),
        (
            '<span class="tr" lang="he-Latn">shalom</span>',
            'shalom', 'he-Latn', None, 'transliteration',
        ),
        (
            '<span lang="zh-Hant">中文</span>',
            '中文', 'zh-Hant', None, 'language_sample',
        ),
        (
            '<span lang="en">  Word  </span>',
            'Word', 'en', None, 'language_sample',
        ),
        (
            '<span lang="en"></span>',
            None, 'en', None, 'language_sample',
        ),
        (
            '<span lang="en"><b>Word</b></span>',
            'Word', 'en', None, 'language_sample',
        ),
        (
            '<span lang="en">Word'
            '<sup class="reference">'
            '<a href="#cite_note-1">[1]</a></sup></span>',
            'Word', 'en', None, 'language_sample',
        ),
    ],
)
def test_extract_linguistic_node(
    html, text, language_tag, direction, node_type
):
    document = parse_html(html.encode('utf-8'))
    node = document.css_first('span')

    original = node.html
    record = extract_linguistic_node(node, 'Language')
    language = parse_language_tag(language_tag)

    assert record['text'] == text
    assert record['language_tag'] == language_tag
    assert record['language'] == language['language']
    assert record['script'] == language['script']
    assert record['notation'] == language['notation']
    assert record['direction'] == direction
    assert record['type'] == node_type
    assert node.html == original

def test_extract_linguistics():
    html = '''
    <span lang="he" dir="rtl">שלום</span>
    <span class="tr" lang="he-Latn">shalom</span>
    <h2>Pronunciation</h2>
    <span class="IPA" lang="he-fonipa">[ʃalom]</span>
    <span lang="he"></span>
    <h2>Etymology</h2>
    <span lang="hbo">
        <a href="Biblical_Hebrew">שלום</a>
        <sup class="reference">
            <a href="#cite_note-1">[1]</a>
        </sup>
    </span>
    <p>Ordinary unmarked text</p>
    '''

    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    lookup = get_section_lookup(content)

    records = extract_linguistics(
        content, 'Shalom', lookup
    )

    assert len(records) == 4

    assert [record['index'] for record in records] == [
        0, 1, 2, 3,
    ]

    assert all(
        record['path'] == 'Shalom'
        for record in records
    )

    assert [record['section_index'] for record in records] == [
        None, None, 0, 1,
    ]

    assert [record['type'] for record in records] == [
        'language_sample',
        'transliteration',
        'pronunciation',
        'language_sample',
    ]

    assert [record['language_tag'] for record in records] == [
        'he', 'he-Latn', 'he-fonipa', 'hbo',
    ]

    assert records[0]['direction'] == 'rtl'
    assert records[1]['script'] == 'Latn'
    assert records[2]['notation'] == 'fonipa'

    assert records[3]['text'] == 'שלום'
    assert records[3]['reference_ids'] == ['cite_note-1']

    assert [
        link['target_path'] for link in records[3]['links']
    ] == ['Biblical_Hebrew']
