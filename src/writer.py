import hashlib
import json

from pathlib import Path

class DatasetWriter:
    def __init__(self, output_dir, dataset, max_shard_bytes):
        if max_shard_bytes <= 0:
            raise ValueError('Shard size must be positive')

        self.dataset = dataset
        self.directory = Path(output_dir) / dataset
        self.max_shard_bytes = max_shard_bytes

        self.shard_index = 0
        self.record_count = 0
        self.byte_count = 0

        self.file = None
        self.checksum = None
        self.shards = []

    def open_shard(self):
        self.directory.mkdir(parents=True, exist_ok=True)

        self.shard_index += 1
        filename = f'{self.shard_index:06d}.jsonl'

        self.file = (self.directory / filename).open('xb')
        self.checksum = hashlib.sha256()

        self.record_count = 0
        self.byte_count = 0

    def close_shard(self):
        if self.file is None:
            return

        self.file.close()

        self.shards.append({
            'dataset': self.dataset,
            'filename': Path(self.file.name).name,
            'shard_index': self.shard_index,
            'record_count': self.record_count,
            'size_bytes': self.byte_count,
            'sha256': self.checksum.hexdigest(),
        })

        self.file = None
        self.checksum = None

    def write(self, record):
        data = (
            json.dumps(
                record,
                ensure_ascii=False,
                allow_nan=False,
                separators=(',', ':'),
            ) + '\n'
        ).encode('utf-8')

        if (
            self.file is not None
            and self.byte_count + len(data) > self.max_shard_bytes
        ):
            self.close_shard()

        if self.file is None:
            self.open_shard()

        self.file.write(data)
        self.checksum.update(data)

        self.record_count += 1
        self.byte_count += len(data)

    def close(self):
        self.close_shard()
        return self.shards

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

class CorpusWriter:
    def __init__(self, output_dir, max_shard_bytes):
        self.output_dir = Path(output_dir)
        self.max_shard_bytes = max_shard_bytes
        self.writers = {}

    def get_writer(self, dataset):
        if dataset not in self.writers:
            self.writers[dataset] = DatasetWriter(
                self.output_dir,
                dataset,
                self.max_shard_bytes,
            )

        return self.writers[dataset]

    def write(self, dataset, record):
        self.get_writer(dataset).write(record)

    def close(self):
        shards = []

        for writer in self.writers.values():
            shards.extend(writer.close())

        return shards

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()