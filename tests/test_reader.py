import pytest

from src.reader import (
    ZimReader,
    unique_nodes,
    get_entry_properties,
    get_redirect_target,
    get_item_data,
    normalize_path,
    normalize_target,
    split_target,
    get_html_redirect,
    parse_html,
)
from src.extract import zim_path

@pytest.fixture(scope='module')
def reader():
    return ZimReader(zim_path)

def test_get_entry(reader):
    entry = reader.get_entry('Mathematics')

    assert entry.path == 'Mathematics'
    assert entry.title == 'Mathematics'
    assert not entry.is_redirect

def test_get_entry_properties(reader):
    entry = reader.get_entry('Mathematics')
    properties = get_entry_properties(entry)

    assert isinstance(properties['zim_id'], int)
    assert properties['zim_id'] >= 0

    resolved = reader.zim.get_entry_by_id(properties['zim_id'])
    assert resolved.path == entry.path

def test_native_redirect(reader):
    entry = reader.get_entry('Homo_sapiens')

    assert entry.is_redirect
    assert get_redirect_target(entry) == 'Human'

def test_get_item_data(reader):
    entry = reader.get_entry('Mathematics')
    mime_type, size_bytes, content = get_item_data(entry)

    assert mime_type == 'text/html'
    assert size_bytes > 0
    assert isinstance(content, bytes)
    assert len(content) == size_bytes

def test_iter_batches(reader):
    batches = reader.iter_batches(10)
    batch = next(batches)

    assert len(batch) == 10
    assert len({entry.path for entry in batch}) == 10

def test_unique_nodes():
    document = parse_html(
        b'<span class="first second">A</span>'
        b'<span class="second">B</span>'
    )

    nodes = document.css('.first, .second')
    unique = list(unique_nodes(nodes))

    assert len(unique) == 2
    assert [node.text() for node in unique] == ['A', 'B']
    assert len({node.mem_id for node in unique}) == 2
    assert list(unique_nodes([])) == []

@pytest.mark.parametrize('path, source_path, expected', [
    ('Mathematics', 'Physics', 'Mathematics'),
    ('./Mathematics', 'Physics', 'Mathematics'),
    ('/Mathematics', 'Portal/Physics', 'Mathematics'),
    ('../Mathematics', 'Portal/Physics', 'Mathematics'),
    ('Algebra', 'Portal/Physics', 'Portal/Algebra'),
    ('Number%20theory', 'Mathematics', 'Number theory'),
    ('Portal%3AMathematics', 'Physics', 'Portal:Mathematics'),
    ('', 'Mathematics', 'Mathematics'),
    ('https://example.com', 'Mathematics', None),
    ('//example.com', 'Mathematics', None),
    ('/wiki/Mathematics', 'Physics', 'Mathematics'),
    ('/wiki/Number_theory', 'Portal/Physics', 'Number_theory'),
    ('/wiki/Caf%C3%A9', 'Physics', 'Café'),
    ('/wiki/Portal%3AMathematics', 'Physics', 'Portal:Mathematics'),
])
def test_normalize_path(path, source_path, expected):
    assert normalize_path(path, source_path) == expected

@pytest.mark.parametrize('target, expected', [
    ('Mathematics', ('Mathematics', None)),
    ('Mathematics#History', ('Mathematics', 'History')),
    ('#History', ('', 'History')),
    ('Mathematics#', ('Mathematics', None)),
    ('Mathematics#A#B', ('Mathematics', 'A#B')),
    ('Mathematics%23', ('Mathematics%23', None)),
])
def test_split_target(target, expected):
    assert split_target(target) == expected

@pytest.mark.parametrize('target, source_path, expected', [
    ('./Mathematics#History', 'Physics',
     ('Mathematics', 'History')),
    ('#History', 'Mathematics',
     ('Mathematics', 'History')),
    ('Mathematics#Number%20theory', 'Physics',
     ('Mathematics', 'Number theory')),
    ('Mathematics%23#History', 'Physics',
     ('Mathematics#', 'History')),
    ('../Mathematics#History', 'Portal/Physics',
     ('Mathematics', 'History')),
    ('/wiki/Mathematics#History', 'Physics',
     ('Mathematics', 'History')),
    ('/wiki/Mathematics#Number%20theory', 'Physics',
     ('Mathematics', 'Number theory')),
])
def test_normalize_target(target, source_path, expected):
    assert normalize_target(target, source_path) == expected

@pytest.mark.parametrize('html, expected', [
    (
        '<meta http-equiv="refresh" content="0;URL=./Mathematics">',
        './Mathematics',
    ),
    (
        """<meta http-equiv="refresh" content="0;URL='./Physics'">""",
        './Physics',
    ),
    (
        '<meta http-equiv="Refresh" content="0;url=./Algebra#History">',
        './Algebra#History',
    ),
    (
        '<meta http-equiv="refresh" content="0">',
        None,
    ),
    (
        '<html><body>Mathematics</body></html>',
        None,
    ),
])
def test_get_html_redirect(html, expected):
    document = parse_html(html.encode('utf-8'))
    assert get_html_redirect(document) == expected

@pytest.mark.parametrize('target, expected', [
    ("'./Mathematics#History", './Mathematics#History'),
    ('"./Physics#History', './Physics#History'),
    ("./Cantor's_diagonal_argument",
     "./Cantor's_diagonal_argument"),
])
def test_malformed_redirect(target, expected):
    html = f'<meta http-equiv="refresh" content="0;URL={target}">'
    html = html.replace('URL="./', 'URL=&quot;./')
    document = parse_html(html.encode('utf-8'))
    assert get_html_redirect(document) == expected

@pytest.mark.parametrize('target', [
    '%FF',
    'Mathematics#%FF',
])
def test_invalid_unicode(target):
    with pytest.raises(UnicodeDecodeError):
        normalize_target(target, 'Physics')

