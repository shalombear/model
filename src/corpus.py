import argparse
import json
from urllib.parse import unquote
from datetime import datetime, timezone
from time import perf_counter

from src.extract import extract_document, projects, zim_path
from src.reader import (
    ZimReader,
    get_entry_properties,
    get_redirect_target,
    get_item_data,
    parse_html,
    get_html_redirect,
    normalize_target,
)
from src.classify import (
    get_namespace,
    get_article_content,
    classify_article,
    is_unavailable,
    is_corpus_eligible,
)
from src.writer import CorpusWriter
from src.sections import get_sections, get_section_lookup
from src.links import extract_links
from src.lists import extract_lists
from src.disambiguation import extract_disambiguation
from src.glossaries import extract_glossaries
from src.navigation import extract_navigation
from src.infoboxes import extract_infoboxes
from src.tables import extract_tables
from src.entities import extract_entities
from src.expressions import extract_expressions
from src.linguistics import extract_linguistics
from src.references import extract_references


CORPUS_DIR = projects / 'data' / 'corpus'
INTERMEDIATE_DIR = CORPUS_DIR / 'intermediate'
SUPPLEMENT_DIR = projects / 'data' / 'zim_supplement'

def extract_native_redirect(entry):
    return {
        'alias_path': entry.path,
        'alias_title': entry.title,
        'target_path': get_redirect_target(entry),
        'fragment': None,
        'canonical_path': None,
        'type': 'native',
        'status': 'unresolved',
    }

def extract_html_redirect(document, source_path, title):
    target = get_html_redirect(document)

    if target is None:
        return None

    target_path, fragment = normalize_target(target, source_path)

    return {
        'alias_path': source_path,
        'alias_title': title,
        'target_path': target_path,
        'fragment': fragment,
        'canonical_path': None,
        'type': 'html',
        'status': 'unresolved' if target_path else 'invalid_target',
    }

def extract_article_properties(document, title):
    namespace = get_namespace(document)
    content = get_article_content(document)
    classifications = classify_article(title, namespace, content)

    return {
        'namespace': namespace,
        'classifications': classifications,
        'status': (
            'unavailable' if is_unavailable(document)
            else 'available'
        ),
        'corpus_eligible': is_corpus_eligible(
            namespace, classifications
        ),
    }

def extract_article_sections(content, source_path):
    sections = get_sections(content)

    for section in sections:
        section['path'] = source_path

    section_lookup = get_section_lookup(content)

    return sections, section_lookup

def extract_article_metadata(
    content, source_path, classifications,
    sections, section_lookup
):
    metadata = {
        'links': extract_links(
            content, source_path, section_lookup
        ),
        'lists': extract_lists(
             content, source_path, classifications,
              sections, section_lookup
        ),
        'glossaries': extract_glossaries(
            content, source_path, section_lookup
        ),
        'navigation': extract_navigation(
            content, source_path, sections, section_lookup
        ),
        'infoboxes': extract_infoboxes(
            content, source_path, section_lookup
        ),
        'tables': extract_tables(
            content, source_path, section_lookup
        ),
        'entities': extract_entities(
            content, source_path, section_lookup
        ),
        'expressions': extract_expressions(
            content, source_path, section_lookup
        ),
        'linguistics': extract_linguistics(
            content, source_path, section_lookup
        ),
    }

    if 'disambiguation' in classifications:
        metadata['disambiguation'] = extract_disambiguation(
            content,
            source_path,
            classifications,
            ['title_suffix'],
            sections,
            section_lookup,
        )

    metadata.update(extract_references(
        content, source_path, section_lookup
    ))

    return metadata

def write_article_metadata(writer, metadata):
    for dataset, records in metadata.items():
        if isinstance(records, dict):
            writer.write(dataset, records)
        else:
            for record in records:
                writer.write(dataset, record)

def extract_corpus_text(document, source_path):
    text = extract_document(document)

    if not text:
        return None

    return {
        'path': source_path,
        'text': text,
    }

def extract_article(document, source_path, properties):
    content = get_article_content(document)

    if content is None:
        properties['status'] = 'missing_content'
        return {}

    sections, section_lookup = extract_article_sections(
        content, source_path
    )

    metadata = extract_article_metadata(
        content,
        source_path,
        properties['classifications'],
        sections,
        section_lookup,
    )

    metadata['sections'] = sections

    if (
        properties['status'] == 'available'
        and properties['corpus_eligible']
    ):
        text = extract_corpus_text(document, source_path)

        if text is not None:
            metadata['text'] = text

    return metadata

def extract_html_entry(html, properties):
    document = parse_html(html)
    source_path = properties['path']
    title = properties['title']

    alias = extract_html_redirect(
        document, source_path, title
    )

    if alias is not None:
        properties['type'] = 'redirect'
        properties['status'] = alias['status']
        return {'aliases': alias}

    properties.update(
        extract_article_properties(document, title)
    )

    return extract_article(
        document, source_path, properties
    )

def extract_entry(entry):
    properties = get_entry_properties(entry)
    properties['source'] = 'zim'

    if entry.is_redirect:
        alias = extract_native_redirect(entry)
        properties['status'] = alias['status']

        return {
            'entries': properties,
            'aliases': alias,
        }

    mime_type, size_bytes, html = get_item_data(entry)

    properties['mime_type'] = mime_type
    properties['size_bytes'] = size_bytes

    if html is None:
        properties['status'] = 'non_html'
        return {'entries': properties}

    metadata = extract_html_entry(html, properties)
    metadata['entries'] = properties

    return metadata

def extract_supplemental_entry(path, title, html):
    properties = {
        'path': path,
        'title': title,
        'zim_id': None,
        'type': 'item',
        'mime_type': 'text/html',
        'size_bytes': len(html),
        'source': 'supplemental',
    }

    metadata = extract_html_entry(html, properties)
    metadata['entries'] = properties

    return metadata

def prepare_supplemental_html(html):
    return (
        b'<html><body class="ns-0">'
        b'<div id="mw-content-text">'
        + html +
        b'</div></body></html>'
    )

def get_supplemental_path(file):
    return unquote(file.stem, errors='strict')

def extract_supplemental_file(file):
    path = get_supplemental_path(file)
    title = path.replace('_', ' ')
    html = prepare_supplemental_html(file.read_bytes())

    return extract_supplemental_entry(path, title, html)

def iter_supplemental_files(directory):
    yield from sorted(directory.glob('*.html'))

def write_extraction_error(writer, path, stage, exception):
    writer.write('errors', {
        'path': path,
        'stage': stage,
        'error_type': type(exception).__name__,
        'message': str(exception),
    })

def process_archive(writer, reader, batch_size):
    for batch in reader.iter_batches(batch_size):
        for entry in batch:
            try:
                metadata = extract_entry(entry)
            except Exception as exception:
                write_extraction_error(
                    writer, entry.path, 'archive', exception
                )
                continue

            write_article_metadata(writer, metadata)

def process_supplemental_files(writer, directory, reader):
    for file in iter_supplemental_files(directory):
        try:
            path = get_supplemental_path(file)
            if reader.zim.has_entry_by_path(path):
                continue

            metadata = extract_supplemental_file(file)
        except Exception as exception:
            write_extraction_error(
                writer, file.name, 'supplemental', exception
            )
            continue

        write_article_metadata(writer, metadata)

def generate_corpus(
    archive_path,
    output_dir,
    supplement_dir,
    batch_size,
    max_shard_bytes,
):

    if batch_size <= 0:
        raise ValueError('Batch size must be positive')

    if max_shard_bytes <= 0:
        raise ValueError('Shard size must be positive')

    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(
            f'Output directory is not empty: {output_dir}'
        )

    start = perf_counter()

    manifest = create_manifest(
        archive_path,
        supplement_dir,
        batch_size,
        max_shard_bytes,
    )

    reader = ZimReader(archive_path)

    with CorpusWriter(output_dir, max_shard_bytes) as writer:
        process_archive(writer, reader, batch_size)
        process_supplemental_files(writer, supplement_dir, reader)

    shards = writer.close()

    finalize_manifest(manifest, shards)
    manifest['elapsed_seconds'] = perf_counter() - start

    write_manifest(output_dir, manifest)

    return manifest

def write_manifest(output_dir, manifest):
    output_dir.mkdir(parents=True, exist_ok=True)

    path = output_dir / 'manifest.json'

    with path.open('x', encoding='utf-8') as file:
        json.dump(
            manifest,
            file,
            ensure_ascii=False,
            allow_nan=False,
            indent=2,
        )
        file.write('\n')

def create_manifest(archive_path, supplement_dir,
                    batch_size, max_shard_bytes):
    return {
        'schema_version': 1,
        'started_at': datetime.now(timezone.utc).isoformat(),
        'status': 'in_progress',
        'source_archive': str(archive_path),
        'source_archive_size_bytes': archive_path.stat().st_size,
        'source_archive_mtime_ns': archive_path.stat().st_mtime_ns,
        'supplemental_directory': str(supplement_dir),
        'configuration': {
            'batch_size': batch_size,
            'max_shard_bytes': max_shard_bytes,
            'compression': None,
        },
        'output_files': [],
    }

def get_dataset_statistics(shards):
    statistics = {}

    for shard in shards:
        dataset = shard['dataset']

        counts = statistics.setdefault(dataset, {
            'shard_count': 0,
            'record_count': 0,
            'size_bytes': 0,
        })

        counts['shard_count'] += 1
        counts['record_count'] += shard['record_count']
        counts['size_bytes'] += shard['size_bytes']

    return statistics

def finalize_manifest(manifest, shards):
    manifest['output_files'] = shards
    manifest['dataset_statistics'] = get_dataset_statistics(shards)
    error_count = manifest['dataset_statistics'].get(
        'errors', {}
    ).get('record_count', 0)

    manifest['status'] = (
        'completed_with_errors' if error_count else 'completed'
    )
    manifest['completed_at'] = datetime.now(timezone.utc).isoformat()

    return manifest

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument('--batch-size', type=int, required=True)
    parser.add_argument('--shard-size-mib', type=int, required=True)

    args = parser.parse_args()

    generate_corpus(
        archive_path=zim_path,
        output_dir=INTERMEDIATE_DIR,
        supplement_dir=SUPPLEMENT_DIR,
        batch_size=args.batch_size,
        max_shard_bytes=args.shard_size_mib * 1024**2,
    )


if __name__ == '__main__':
    main()
