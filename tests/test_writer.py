import hashlib
import json

import pytest

from src.writer import DatasetWriter, CorpusWriter

def test_writer_init(tmp_path):
    writer = DatasetWriter(tmp_path, 'entries', 1024)

    assert writer.dataset == 'entries'
    assert writer.directory == tmp_path / 'entries'
    assert writer.max_shard_bytes == 1024
    assert writer.shard_index == 0
    assert writer.record_count == 0
    assert writer.byte_count == 0
    assert writer.file is None
    assert writer.checksum is None
    assert writer.shards == []
    assert not writer.directory.exists()

@pytest.mark.parametrize('max_shard_bytes', [0, -1])
def test_invalid_shard_size(tmp_path, max_shard_bytes):
    with pytest.raises(ValueError):
        DatasetWriter(tmp_path, 'entries', max_shard_bytes)

def test_open_shard(tmp_path):
    writer = DatasetWriter(tmp_path, 'entries', 1024)

    writer.open_shard()

    try:
        assert writer.directory.is_dir()
        assert writer.shard_index == 1
        assert writer.record_count == 0
        assert writer.byte_count == 0
        assert writer.file is not None
        assert not writer.file.closed
        assert writer.checksum.hexdigest() == hashlib.sha256().hexdigest()
        assert (writer.directory / '000001.jsonl').is_file()
    finally:
        writer.close()

def test_close_shard(tmp_path):
    writer = DatasetWriter(tmp_path, 'entries', 1024)

    writer.open_shard()
    file = writer.file
    writer.close_shard()

    assert file.closed
    assert writer.file is None
    assert writer.checksum is None

    assert writer.shards == [{
        'dataset': 'entries',
        'filename': '000001.jsonl',
        'shard_index': 1,
        'record_count': 0,
        'size_bytes': 0,
        'sha256': hashlib.sha256().hexdigest(),
    }]

    writer.close_shard()

    assert len(writer.shards) == 1

def test_write(tmp_path):
    records = [
        {'path': 'Mathematics', 'text': 'Mathematics'},
        {'path': 'Hebrew', 'text': 'שלום'},
        {'path': 'Physics', 'text': 'First\nSecond'},
    ]

    writer = DatasetWriter(tmp_path, 'text', 1024)

    with writer:
        for record in records:
            writer.write(record)

    data = (writer.directory / '000001.jsonl').read_bytes()

    assert data.endswith(b'\n')
    assert len(data.splitlines()) == len(records)
    assert [json.loads(line) for line in data.splitlines()] == records
    assert 'שלום'.encode('utf-8') in data

    assert writer.record_count == len(records)
    assert writer.byte_count == len(data)
    assert writer.shards[0]['size_bytes'] == len(data)
    assert writer.shards[0]['sha256'] == hashlib.sha256(data).hexdigest()

def test_shard_rotation(tmp_path):
    writer = DatasetWriter(tmp_path, 'entries', 18)

    records = [{'id': 1}, {'id': 2}, {'id': 3}]

    with writer:
        for record in records:
            writer.write(record)

    assert len(writer.shards) == 2

    assert [
        shard['record_count'] for shard in writer.shards
    ] == [2, 1]

    assert [
        shard['size_bytes'] for shard in writer.shards
    ] == [18, 9]

    assert [
        shard['filename'] for shard in writer.shards
    ] == ['000001.jsonl', '000002.jsonl']

    recovered = []

    for shard in writer.shards:
        data = (writer.directory / shard['filename']).read_bytes()

        assert len(data) == shard['size_bytes']
        assert hashlib.sha256(data).hexdigest() == shard['sha256']

        recovered.extend(
            json.loads(line) for line in data.splitlines()
        )

    assert recovered == records

def test_oversized_record(tmp_path):
    writer = DatasetWriter(tmp_path, 'entries', 16)

    records = [
        {'id': 1},
        {'text': 'x' * 100},
        {'id': 2},
    ]

    with writer:
        for record in records:
            writer.write(record)

    assert len(writer.shards) == 3

    assert [
        shard['record_count'] for shard in writer.shards
    ] == [1, 1, 1]

    assert writer.shards[1]['size_bytes'] > writer.max_shard_bytes

    recovered = []

    for shard in writer.shards:
        data = (writer.directory / shard['filename']).read_bytes()
        recovered.extend(
            json.loads(line) for line in data.splitlines()
        )

    assert recovered == records

@pytest.mark.parametrize('value', [
    float('nan'),
    float('inf'),
    float('-inf'),
])
def test_invalid_json(tmp_path, value):
    writer = DatasetWriter(tmp_path, 'entries', 1024)

    with pytest.raises(ValueError):
        writer.write({'value': value})

    assert writer.file is None
    assert writer.shards == []
    assert writer.record_count == 0
    assert writer.byte_count == 0
    assert not writer.directory.exists()

def test_empty_writer(tmp_path):
    writer = DatasetWriter(tmp_path, 'entries', 1024)

    with writer:
        pass

    assert writer.close() == []
    assert writer.shard_index == 0
    assert writer.file is None
    assert not writer.directory.exists()

def test_context_manager_exception(tmp_path):
    writer = DatasetWriter(tmp_path, 'entries', 1024)

    with pytest.raises(RuntimeError):
        with writer:
            writer.write({'id': 1})
            raise RuntimeError('Interrupted execution')

    assert writer.file is None
    assert writer.checksum is None
    assert len(writer.shards) == 1
    assert writer.shards[0]['record_count'] == 1

    data = (writer.directory / '000001.jsonl').read_bytes()

    assert json.loads(data) == {'id': 1}
    assert writer.shards[0]['sha256'] == hashlib.sha256(data).hexdigest()

def test_existing_shard(tmp_path):
    writer = DatasetWriter(tmp_path, 'entries', 1024)

    writer.directory.mkdir(parents=True)
    path = writer.directory / '000001.jsonl'
    original = b'{"id":1}\n'
    path.write_bytes(original)

    with pytest.raises(FileExistsError):
        writer.write({'id': 2})

    assert path.read_bytes() == original
    assert writer.file is None

def test_corpus_writer_init(tmp_path):
    writer = CorpusWriter(tmp_path, 1024)

    assert writer.output_dir == tmp_path
    assert writer.max_shard_bytes == 1024
    assert writer.writers == {}
    assert not list(tmp_path.iterdir())

def test_get_writer(tmp_path):
    writer = CorpusWriter(tmp_path, 1024)

    entries = writer.get_writer('entries')
    links = writer.get_writer('links')

    assert isinstance(entries, DatasetWriter)
    assert isinstance(links, DatasetWriter)
    assert entries is not links
    assert writer.get_writer('entries') is entries
    assert writer.get_writer('links') is links

    assert entries.directory == tmp_path / 'entries'
    assert links.directory == tmp_path / 'links'
    assert entries.max_shard_bytes == 1024
    assert links.max_shard_bytes == 1024

    assert set(writer.writers) == {'entries', 'links'}
    assert not list(tmp_path.iterdir())

def test_corpus_writer_write(tmp_path):
    writer = CorpusWriter(tmp_path, 1024)

    with writer:
        writer.write('entries', {'path': 'Mathematics'})
        writer.write('links', {'target_path': 'Physics'})
        writer.write('entries', {'path': 'Physics'})

    entries = tmp_path / 'entries' / '000001.jsonl'
    links = tmp_path / 'links' / '000001.jsonl'

    assert [
        json.loads(line) for line in entries.read_bytes().splitlines()
    ] == [
        {'path': 'Mathematics'},
        {'path': 'Physics'},
    ]

    assert [
        json.loads(line) for line in links.read_bytes().splitlines()
    ] == [
        {'target_path': 'Physics'},
    ]

def test_corpus_writer_close(tmp_path):
    writer = CorpusWriter(tmp_path, 1024)

    writer.write('entries', {'path': 'Mathematics'})
    writer.write('links', {'target_path': 'Physics'})

    shards = writer.close()

    assert len(shards) == 2

    assert {shard['dataset'] for shard in shards} == {
        'entries', 'links',
    }

    assert all(shard['record_count'] == 1 for shard in shards)

    assert all(
        dataset_writer.file is None
        for dataset_writer in writer.writers.values()
    )

    assert writer.close() == shards

def test_corpus_writer_exception(tmp_path):
    writer = CorpusWriter(tmp_path, 1024)

    with pytest.raises(RuntimeError):
        with writer:
            writer.write('entries', {'path': 'Mathematics'})
            writer.write('links', {'target_path': 'Physics'})
            raise RuntimeError('Interrupted execution')

    assert all(
        dataset_writer.file is None
        for dataset_writer in writer.writers.values()
    )

    shards = writer.close()

    assert len(shards) == 2
    assert all(shard['record_count'] == 1 for shard in shards)

    for shard in shards:
        path = tmp_path / shard['dataset'] / shard['filename']
        data = path.read_bytes()

        assert len(data) == shard['size_bytes']
        assert hashlib.sha256(data).hexdigest() == shard['sha256']
