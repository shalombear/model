import pytest

from src.reader import parse_html
from src.sections import get_sections, get_section_lookup
from src.disambiguation import (
    get_candidate,
    get_candidates,
    get_related_terms,
    extract_disambiguation,
)

@pytest.mark.parametrize('links, text, target, label', [
    (
        [{
            'type': 'internal',
            'target_path': 'Mercury_(planet)',
            'fragment': None,
            'text': 'Mercury',
        }],
        'Mercury, the planet',
        'Mercury_(planet)',
        'Mercury',
    ),
    (
        [],
        'An unlinked meaning',
        None,
        'An unlinked meaning',
    ),
    (
        [{
            'type': 'external',
            'target_path': None,
            'fragment': None,
            'text': 'External resource',
        }],
        'An external resource',
        None,
        'An external resource',
    ),
    (
        [{
            'type': 'internal',
            'target_path': 'Mercury_(element)',
            'fragment': 'Properties',
            'text': 'Mercury',
        }],
        'Mercury, a chemical element',
        'Mercury_(element)',
        'Mercury',
    ),
])
def test_get_candidate(links, text, target, label):
    item = {
        'index': 0,
        'section_index': 1,
        'parent_index': None,
        'text': text,
        'links': links,
    }

    candidate = get_candidate(item)

    assert candidate['target_path'] == target
    assert candidate['label'] == label
    assert candidate['description'] == text
    assert candidate['index'] == 0
    assert candidate['section_index'] == 1
    assert candidate['parent_index'] is None

    if target is not None:
        assert candidate['fragment'] == links[0]['fragment']
        assert candidate['secondary_links'] == []
    else:
        assert candidate['fragment'] is None
        assert candidate['secondary_links'] == links

def test_get_candidates():
    items = [
        {
            'index': 0,
            'section_index': 0,
            'parent_index': None,
            'text': 'Mercury, the planet',
            'links': [
                {
                    'type': 'internal',
                    'target_path': 'Mercury_(planet)',
                    'fragment': None,
                    'text': 'Mercury',
                },
                {
                    'type': 'internal',
                    'target_path': 'Solar_System',
                    'fragment': None,
                    'text': 'Solar System',
                },
            ],
        },
        {
            'index': 1,
            'section_index': 0,
            'parent_index': 0,
            'text': 'An additional meaning',
            'links': [],
        },
    ]

    candidates = get_candidates(items)

    assert len(candidates) == 2
    assert candidates[0]['target_path'] == 'Mercury_(planet)'
    assert candidates[0]['secondary_links'] == [
        items[0]['links'][1],
    ]
    assert candidates[1]['target_path'] is None
    assert candidates[1]['parent_index'] == 0
    assert [c['index'] for c in candidates] == [0, 1]
    assert get_candidates([]) == []

def test_get_related_terms():
    html = '''
    <h2>Science</h2>
    <ul>
        <li><a href="Mercury_(planet)">Mercury</a></li>
    </ul>
    <h2>See also</h2>
    <ul>
        <li><a href="Mercurial">Mercurial</a></li>
        <li><a href="https://example.com">External</a></li>
        <li><a href="#Science">Science</a></li>
    </ul>
    <h3>Related names</h3>
    <ul>
        <li><a href="Hermes">Hermes</a></li>
    </ul>
    <h2>References</h2>
    <a href="Astronomy">Astronomy</a>
    '''

    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    sections = get_sections(content)
    lookup = get_section_lookup(content)

    links = get_related_terms(
        content, 'Mercury', sections, lookup
    )

    assert [link['target_path'] for link in links] == [
        'Mercurial', 'Hermes',
    ]
    assert all(link['type'] == 'internal' for link in links)

def test_extract_disambiguation():
    html = '''
    <p>Mercury may refer to:</p>
    <h2>Science</h2>
    <ul>
        <li>
            <a href="Mercury_(planet)">Mercury</a>,
            a planet in the
            <a href="Solar_System">Solar System</a>
        </li>
        <li>
            <a href="Mercury_(element)">Mercury</a>,
            a chemical element
        </li>
    </ul>
    <h2>Other meanings</h2>
    <ul>
        <li>Unlinked meaning</li>
    </ul>
    <h2>See also</h2>
    <ul>
        <li><a href="Mercurial">Mercurial</a></li>
    </ul>
    '''

    document = parse_html(html.encode('utf-8'))
    content = document.css_first('body')
    sections = get_sections(content)
    lookup = get_section_lookup(content)

    evidence = ['redirect_alias']

    record = extract_disambiguation(
        content,
        'Mercury',
        ['disambiguation'],
        evidence,
        sections,
        lookup,
    )

    assert record['path'] == 'Mercury'
    assert record['classification_evidence'] == evidence

    candidates = record['candidates']

    assert len(candidates) == 3
    assert [c['target_path'] for c in candidates] == [
        'Mercury_(planet)',
        'Mercury_(element)',
        None,
    ]
    assert [c['section_index'] for c in candidates] == [
        0, 0, 1,
    ]
    assert candidates[0]['secondary_links'][0]['target_path'] == (
        'Solar_System'
    )
    assert candidates[2]['label'] == 'Unlinked meaning'

    assert [
        link['target_path']
        for link in record['related_terms']
    ] == ['Mercurial']