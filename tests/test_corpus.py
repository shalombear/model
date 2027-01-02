import json
from unittest.mock import Mock
from pathlib import Path

import pytest

from src.reader import parse_html
from src.corpus import (
    extract_native_redirect,
    extract_html_redirect,
    extract_article_properties,
    extract_article_sections,
    extract_article_metadata,
    write_article_metadata,
    extract_corpus_text,
    extract_article,
    extract_html_entry,
    extract_entry,
    extract_supplemental_entry,
    prepare_supplemental_html,
    get_supplemental_path,
    extract_supplemental_file,
    iter_supplemental_files,
    process_supplemental_files,
    process_archive,
    generate_corpus,
    write_manifest,
    create_manifest,
    get_dataset_statistics,
    finalize_manifest,
)

def test_extract_native_redirect():
    entry = Mock()
    entry.path = 'Homo_sapiens'
    entry.title = 'Homo sapiens'
    entry.get_redirect_entry.return_value.path = 'Human'

    assert extract_native_redirect(entry) == {
        'alias_path': 'Homo_sapiens',
        'alias_title': 'Homo sapiens',
        'target_path': 'Human',
        'fragment': None,
        'canonical_path': None,
        'type': 'native',
        'status': 'unresolved',
    }

@pytest.mark.parametrize(
    'target, expected_path, fragment, status', [
        ('./Mathematics', 'Mathematics', None, 'unresolved'),
        ('./Physics#History', 'Physics', 'History', 'unresolved'),
        ('./Number%20theory', 'Number theory', None, 'unresolved'),
        ('/wiki/Mathematics', 'Mathematics', None, 'unresolved'),
        ('https://example.com', None, None, 'invalid_target'),
    ]
)
def test_extract_html_redirect(
    target, expected_path, fragment, status
):
    html = f'<meta http-equiv="refresh" content="0;URL={target}">'
    document = parse_html(html.encode('utf-8'))

    assert extract_html_redirect(
        document, 'Example', 'Example'
    ) == {
        'alias_path': 'Example',
        'alias_title': 'Example',
        'target_path': expected_path,
        'fragment': fragment,
        'canonical_path': None,
        'type': 'html',
        'status': status,
    }

def test_no_html_redirect():
    document = parse_html(b'<p>Ordinary article</p>')

    assert extract_html_redirect(
        document, 'Example', 'Example'
    ) is None

@pytest.mark.parametrize('title, classification, eligible', [
    ('Mathematics', None, True),
    ('List of mathematicians', 'list', False),
    ('Mercury (disambiguation)', 'disambiguation', False),
])
def test_extract_article_properties(
    title, classification, eligible
):
    document = parse_html(
        b'<html><body class="ns-0">'
        b'<div id="mw-content-text">'
        b'<div class="mw-parser-output">'
        b'<p>Example</p>'
        b'</div></div></body></html>'
    )

    properties = extract_article_properties(document, title)

    assert properties['namespace'] == 0
    assert properties['status'] == 'available'
    assert properties['corpus_eligible'] == eligible

    if classification is not None:
        assert classification in properties['classifications']

def test_extract_article_sections():
    document = parse_html(
        b'<div id="mw-content-text">'
        b'<p>Introduction</p>'
        b'<h2 id="History">History</h2>'
        b'<p>Historical development</p>'
        b'<h3 id="Origins">Origins</h3>'
        b'<p>Early development</p>'
        b'</div>'
    )

    content = document.css_first('#mw-content-text')

    sections, section_lookup = extract_article_sections(
        content, 'Mathematics'
    )

    assert len(sections) == 2
    assert all(
        section['path'] == 'Mathematics'
        for section in sections
    )
    assert section_lookup

def test_extract_article_sections_without_headings():
    document = parse_html(
        b'<div id="mw-content-text"><p>Introduction</p></div>'
    )

    content = document.css_first('#mw-content-text')

    sections, section_lookup = extract_article_sections(
        content, 'Mathematics'
    )

    assert sections == []

def test_extract_article_metadata():
    document = parse_html(
        b'<div id="mw-content-text">'
        b'<p>See <a href="./Physics">Physics</a>.</p>'
        b'</div>'
    )

    content = document.css_first('#mw-content-text')

    metadata = extract_article_metadata(
        content, 'Mathematics', [], [], {}
    )

    assert set(metadata) == {
        'links',
        'lists',
        'glossaries',
        'navigation',
        'infoboxes',
        'tables',
        'entities',
        'expressions',
        'linguistics',
        'citations',
        'references',
        'external_links',
    }

    assert len(metadata['links']) == 1
    assert metadata['links'][0]['target_path'] == 'Physics'
    assert 'disambiguation' not in metadata

def test_extract_disambiguation_metadata():
    document = parse_html(
        b'<div id="mw-content-text">'
        b'<ul><li><a href="./Mercury">Mercury</a></li></ul>'
        b'</div>'
    )

    content = document.css_first('#mw-content-text')

    metadata = extract_article_metadata(
        content, 'Mercury_(disambiguation)',
        ['disambiguation'], [], {}
    )

    assert 'disambiguation' in metadata
    assert isinstance(metadata['disambiguation'], dict)

def test_write_article_metadata():
    writer = Mock()

    metadata = {
        'entries': {'path': 'Mathematics'},
        'links': [
            {'target_path': 'Physics'},
            {'target_path': 'Logic'},
        ],
        'sections': [],
    }

    write_article_metadata(writer, metadata)

    assert writer.write.call_count == 3

    writer.write.assert_any_call(
        'entries', {'path': 'Mathematics'}
    )
    writer.write.assert_any_call(
        'links', {'target_path': 'Physics'}
    )
    writer.write.assert_any_call(
        'links', {'target_path': 'Logic'}
    )

def test_write_empty_article_metadata():
    writer = Mock()

    write_article_metadata(writer, {})

    writer.write.assert_not_called()

def test_extract_corpus_text():
    document = parse_html(
        b'<html><body class="ns-0">'
        b'<div id="mw-content-text">'
        b'<div class="mw-parser-output">'
        b'<p>Mathematics is a field of study.</p>'
        b'</div></div></body></html>'
    )

    record = extract_corpus_text(document, 'Mathematics')

    assert record['path'] == 'Mathematics'
    assert record['text'] == 'Mathematics is a field of study.'

def test_extract_empty_corpus_text():
    document = parse_html(
        b'<div id="mw-content-text">'
        b'<div class="mw-parser-output"></div>'
        b'</div>'
    )

    assert extract_corpus_text(document, 'Example') is None

@pytest.mark.parametrize('status, eligible, expected_text', [
    ('available', True, True),
    ('available', False, False),
    ('unavailable', True, False),
    ('unavailable', False, False),
])
def test_extract_article(status, eligible, expected_text):
    document = parse_html(
        b'<html><body class="ns-0">'
        b'<div id="mw-content-text">'
        b'<div class="mw-parser-output">'
        b'<p>Mathematics is a field of study.</p>'
        b'</div></div></body></html>'
    )

    properties = {
        'status': status,
        'corpus_eligible': eligible,
        'classifications': [],
    }

    metadata = extract_article(
        document, 'Mathematics', properties
    )

    assert 'sections' in metadata
    assert 'links' in metadata
    assert ('text' in metadata) == expected_text

def test_extract_article_missing_content():
    document = parse_html(b'<html><body></body></html>')

    properties = {
        'status': 'available',
        'corpus_eligible': True,
        'classifications': [],
    }

    assert extract_article(
        document, 'Example', properties
    ) == {}

    assert properties['status'] == 'missing_content'

def test_extract_html_entry():
    html = (
        b'<html><body class="ns-0">'
        b'<div id="mw-content-text">'
        b'<div class="mw-parser-output">'
        b'<p>Mathematics is a field of study.</p>'
        b'</div></div></body></html>'
    )

    properties = {
        'path': 'Mathematics',
        'title': 'Mathematics',
        'type': 'item',
    }

    metadata = extract_html_entry(html, properties)

    assert properties['status'] == 'available'
    assert properties['corpus_eligible'] is True
    assert 'text' in metadata
    assert 'aliases' not in metadata

def test_extract_html_entry_redirect():
    html = (
        b'<meta http-equiv="refresh" '
        b'content="0;URL=./Mathematics">'
    )

    properties = {
        'path': 'Math',
        'title': 'Math',
        'type': 'item',
    }

    metadata = extract_html_entry(html, properties)

    assert properties['type'] == 'redirect'
    assert properties['status'] == 'unresolved'
    assert set(metadata) == {'aliases'}
    assert metadata['aliases']['target_path'] == 'Mathematics'

def test_extract_entry_redirect():
    entry = Mock()
    entry.path = 'Math'
    entry.title = 'Math'
    entry.is_redirect = True
    entry.get_redirect_entry.return_value.path = 'Mathematics'

    metadata = extract_entry(entry)

    assert set(metadata) == {'entries', 'aliases'}
    assert metadata['entries']['source'] == 'zim'
    assert metadata['entries']['status'] == 'unresolved'
    assert metadata['aliases']['target_path'] == 'Mathematics'

def test_extract_entry_non_html():
    entry = Mock()
    entry.path = 'Example.png'
    entry.title = 'Example'
    entry.is_redirect = False
    entry.get_item.return_value.mimetype = 'image/png'
    entry.get_item.return_value.size = 1024

    metadata = extract_entry(entry)

    assert set(metadata) == {'entries'}
    assert metadata['entries']['status'] == 'non_html'
    assert metadata['entries']['mime_type'] == 'image/png'

def test_extract_entry_html():
    entry = Mock()
    entry.path = 'Mathematics'
    entry.title = 'Mathematics'
    entry.is_redirect = False

    html = (
        b'<html><body class="ns-0">'
        b'<div id="mw-content-text">'
        b'<div class="mw-parser-output">'
        b'<p>Mathematics is a field of study.</p>'
        b'</div></div></body></html>'
    )

    item = entry.get_item.return_value
    item.mimetype = 'text/html'
    item.size = len(html)
    item.content = html

    metadata = extract_entry(entry)

    assert metadata['entries']['source'] == 'zim'
    assert metadata['entries']['status'] == 'available'
    assert metadata['entries']['size_bytes'] == len(html)
    assert 'text' in metadata
    assert 'aliases' not in metadata

def test_extract_supplemental_entry():
    html = (
        b'<html><body class="ns-0">'
        b'<div id="mw-content-text">'
        b'<div class="mw-parser-output">'
        b'<p>Example article.</p>'
        b'</div></div></body></html>'
    )

    metadata = extract_supplemental_entry(
        'Example', 'Example', html
    )

    assert metadata['entries']['path'] == 'Example'
    assert metadata['entries']['title'] == 'Example'
    assert metadata['entries']['source'] == 'supplemental'
    assert metadata['entries']['zim_id'] is None
    assert metadata['entries']['type'] == 'item'
    assert metadata['entries']['mime_type'] == 'text/html'
    assert metadata['entries']['size_bytes'] == len(html)
    assert metadata['entries']['status'] == 'available'
    assert metadata['text']['text'] == 'Example article.'

def test_prepare_supplemental_html():
    fragment = (
        b'<div class="mw-parser-output">'
        b'<p>Example article.</p>'
        b'</div>'
    )

    html = prepare_supplemental_html(fragment)
    document = parse_html(html)

    assert document.css_first('body.ns-0') is not None

    content = document.css_first(
        '#mw-content-text .mw-parser-output'
    )

    assert content is not None
    assert content.text().strip() == 'Example article.'

@pytest.mark.parametrize('filename, expected', [
    ('Mathematics.html', 'Mathematics'),
    ('Number_theory.html', 'Number_theory'),
    ('Mercury_%28planet%29.html', 'Mercury_(planet)'),
    ('Caf%C3%A9.html', 'Café'),
    ('Example.name.html', 'Example.name'),
])
def test_get_supplemental_path(filename, expected):
    assert get_supplemental_path(Path(filename)) == expected

def test_extract_supplemental_file(tmp_path):
    file = tmp_path / 'Number_theory.html'

    file.write_bytes(
        b'<div class="mw-parser-output">'
        b'<p>Number theory studies integers.</p>'
        b'</div>'
    )

    metadata = extract_supplemental_file(file)

    assert metadata['entries']['path'] == 'Number_theory'
    assert metadata['entries']['title'] == 'Number theory'
    assert metadata['entries']['source'] == 'supplemental'
    assert metadata['entries']['status'] == 'available'
    assert metadata['text']['text'] == 'Number theory studies integers.'

def test_iter_supplemental_files(tmp_path):
    filenames = [
        'Physics.html',
        'Mathematics.html',
        'Logic.html',
        'README.txt',
    ]

    for filename in filenames:
        (tmp_path / filename).touch()

    files = list(iter_supplemental_files(tmp_path))

    assert [file.name for file in files] == [
        'Logic.html',
        'Mathematics.html',
        'Physics.html',
    ]

def test_iter_supplemental_files_empty(tmp_path):
    assert list(iter_supplemental_files(tmp_path)) == []

def test_process_supplemental_files(tmp_path):
    fragment = (
        b'<div class="mw-parser-output">'
        b'<p>Example article.</p>'
        b'</div>'
    )

    (tmp_path / 'Example.html').write_bytes(fragment)

    writer = Mock()
    reader = Mock()
    reader.zim.has_entry_by_path.return_value = False

    process_supplemental_files(writer, tmp_path, reader)

    reader.zim.has_entry_by_path.assert_called_once_with('Example')

    writer.write.assert_any_call(
        'text', {
            'path': 'Example',
            'text': 'Example article.',
        }
    )

def test_process_supplemental_files_existing_entry(tmp_path):
    (tmp_path / 'Example.html').touch()

    writer = Mock()
    reader = Mock()
    reader.zim.has_entry_by_path.return_value = True

    process_supplemental_files(writer, tmp_path, reader)

    writer.write.assert_not_called()

def test_process_supplemental_files_empty(tmp_path):
    writer = Mock()
    reader = Mock()

    process_supplemental_files(writer, tmp_path, reader)

    writer.write.assert_not_called()
    reader.zim.has_entry_by_path.assert_not_called()

def test_process_supplemental_files_error(tmp_path):
    (tmp_path / 'Example.html').touch()

    writer = Mock()
    reader = Mock()
    reader.zim.has_entry_by_path.side_effect = RuntimeError(
        'Lookup failed'
    )

    process_supplemental_files(writer, tmp_path, reader)

    writer.write.assert_called_once_with('errors', {
        'path': 'Example.html',
        'stage': 'supplemental',
        'error_type': 'RuntimeError',
        'message': 'Lookup failed',
    })

def test_process_archive():
    entry = Mock()
    entry.path = 'Math'
    entry.title = 'Math'
    entry.is_redirect = True
    entry.get_redirect_entry.return_value.path = 'Mathematics'

    writer = Mock()
    reader = Mock()
    reader.iter_batches.return_value = [[entry]]

    process_archive(writer, reader, 100)

    reader.iter_batches.assert_called_once_with(100)

    assert writer.write.call_count == 2

    datasets = [
        call.args[0] for call in writer.write.call_args_list
    ]

    assert set(datasets) == {'entries', 'aliases'}

def test_process_archive_empty():
    writer = Mock()
    reader = Mock()
    reader.iter_batches.return_value = []

    process_archive(writer, reader, 100)

    writer.write.assert_not_called()

def test_process_archive_error():
    invalid = Mock()
    invalid.path = 'Invalid'
    invalid.is_redirect = True
    invalid.get_redirect_entry.side_effect = RuntimeError(
        'Redirect resolution failed'
    )

    valid = Mock()
    valid.path = 'Math'
    valid.title = 'Math'
    valid.is_redirect = True
    valid.get_redirect_entry.return_value.path = 'Mathematics'

    writer = Mock()
    reader = Mock()
    reader.iter_batches.return_value = [[invalid, valid]]

    process_archive(writer, reader, 100)

    writer.write.assert_any_call('errors', {
        'path': 'Invalid',
        'stage': 'archive',
        'error_type': 'RuntimeError',
        'message': 'Redirect resolution failed',
    })

    datasets = [
        call.args[0] for call in writer.write.call_args_list
    ]

    assert datasets == ['errors', 'entries', 'aliases']

def test_write_manifest(tmp_path):
    manifest = {
        'schema_version': 1,
        'status': 'completed',
        'output_files': [],
    }

    write_manifest(tmp_path, manifest)

    path = tmp_path / 'manifest.json'

    assert path.is_file()
    assert json.loads(path.read_text(encoding='utf-8')) == manifest

def test_write_manifest_creates_directory(tmp_path):
    output_dir = tmp_path / 'intermediate'

    write_manifest(output_dir, {'status': 'completed'})

    assert (output_dir / 'manifest.json').is_file()

def test_write_manifest_existing_file(tmp_path):
    manifest = {'status': 'completed'}

    write_manifest(tmp_path, manifest)

    with pytest.raises(FileExistsError):
        write_manifest(tmp_path, manifest)

def test_create_manifest(tmp_path):
    archive = tmp_path / 'example.zim'
    archive.write_bytes(b'example archive')

    supplement_dir = tmp_path / 'supplemental'

    manifest = create_manifest(
        archive, supplement_dir, 100, 1024**2
    )

    assert manifest['schema_version'] == 1
    assert manifest['status'] == 'in_progress'
    assert manifest['source_archive'] == str(archive)
    assert manifest['source_archive_size_bytes'] == archive.stat().st_size
    assert manifest['source_archive_mtime_ns'] == archive.stat().st_mtime_ns
    assert manifest['supplemental_directory'] == str(supplement_dir)
    assert manifest['configuration'] == {
        'batch_size': 100,
        'max_shard_bytes': 1024**2,
        'compression': None,
    }
    assert manifest['output_files'] == []
    assert manifest['started_at'].endswith('+00:00')

def test_create_manifest_missing_archive(tmp_path):
    with pytest.raises(FileNotFoundError):
        create_manifest(
            tmp_path / 'missing.zim',
            tmp_path / 'supplemental',
            100,
            1024**2,
        )

def test_get_dataset_statistics():
    shards = [
        {
            'dataset': 'entries',
            'record_count': 100,
            'size_bytes': 1000,
        },
        {
            'dataset': 'entries',
            'record_count': 50,
            'size_bytes': 500,
        },
        {
            'dataset': 'links',
            'record_count': 200,
            'size_bytes': 4000,
        },
    ]

    assert get_dataset_statistics(shards) == {
        'entries': {
            'shard_count': 2,
            'record_count': 150,
            'size_bytes': 1500,
        },
        'links': {
            'shard_count': 1,
            'record_count': 200,
            'size_bytes': 4000,
        },
    }

def test_get_dataset_statistics_empty():
    assert get_dataset_statistics([]) == {}

def test_finalize_manifest():
    manifest = {
        'status': 'in_progress',
        'output_files': [],
    }

    shards = [{
        'dataset': 'entries',
        'record_count': 100,
        'size_bytes': 1000,
    }]

    result = finalize_manifest(manifest, shards)

    assert result is manifest
    assert result['status'] == 'completed'
    assert result['output_files'] == shards
    assert result['dataset_statistics'] == {
        'entries': {
            'shard_count': 1,
            'record_count': 100,
            'size_bytes': 1000,
        },
    }
    assert result['completed_at'].endswith('+00:00')

def test_finalize_manifest_empty():
    manifest = {'status': 'in_progress'}

    result = finalize_manifest(manifest, [])

    assert result['status'] == 'completed'
    assert result['output_files'] == []
    assert result['dataset_statistics'] == {}

@pytest.mark.parametrize('batch_size, max_shard_bytes', [
    (0, 1024),
    (-1, 1024),
    (100, 0),
    (100, -1),
])
def test_generate_corpus_invalid_parameters(
    tmp_path, batch_size, max_shard_bytes
):
    with pytest.raises(ValueError):
        generate_corpus(
            tmp_path / 'example.zim',
            tmp_path / 'intermediate',
            tmp_path / 'supplemental',
            batch_size,
            max_shard_bytes,
        )

def test_generate_corpus_nonempty_output(tmp_path):
    output_dir = tmp_path / 'intermediate'
    output_dir.mkdir()
    (output_dir / 'existing.jsonl').touch()

    with pytest.raises(FileExistsError):
        generate_corpus(
            tmp_path / 'example.zim',
            output_dir,
            tmp_path / 'supplemental',
            100,
            1024,
        )

def test_generate_corpus(tmp_path, monkeypatch):
    archive = tmp_path / 'example.zim'
    archive.touch()

    output_dir = tmp_path / 'intermediate'
    supplement_dir = tmp_path / 'supplemental'
    supplement_dir.mkdir()

    entry = Mock()
    entry.path = 'Math'
    entry.title = 'Math'
    entry._index = 1
    entry.is_redirect = True
    entry.get_redirect_entry.return_value.path = 'Mathematics'

    reader = Mock()
    reader.iter_batches.return_value = [[entry]]

    monkeypatch.setattr(
        'src.corpus.ZimReader',
        Mock(return_value=reader),
    )

    manifest = generate_corpus(
        archive,
        output_dir,
        supplement_dir,
        100,
        1024**2,
    )

    assert manifest['status'] == 'completed'
    assert manifest['elapsed_seconds'] >= 0
    assert manifest['dataset_statistics']['entries']['record_count'] == 1
    assert manifest['dataset_statistics']['aliases']['record_count'] == 1

    saved_manifest = json.loads(
        (output_dir / 'manifest.json').read_text(encoding='utf-8')
    )

    assert saved_manifest == manifest

    for shard in manifest['output_files']:
        path = output_dir / shard['dataset'] / shard['filename']

        assert path.is_file()
        assert path.stat().st_size == shard['size_bytes']

def test_finalize_manifest_with_errors():
    manifest = {'status': 'in_progress'}

    shards = [{
        'dataset': 'errors',
        'record_count': 3,
        'size_bytes': 300,
    }]

    result = finalize_manifest(manifest, shards)

    assert result['status'] == 'completed_with_errors'
    assert result['dataset_statistics']['errors']['record_count'] == 3
    assert result['completed_at'].endswith('+00:00')
