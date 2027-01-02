import re
from urllib.parse import unquote
from itertools import islice

from libzim.reader import Archive
from selectolax.lexbor import LexborHTMLParser

class ZimReader:
    def __init__(self, zim_path):
        self.zim = Archive(zim_path)

    def iter_entries(self):
        yield from self.zim.iter_efficient()

    def iter_batches(self, batch_size):
        entries = self.iter_entries()
        while batch := list(islice(entries, batch_size)):
            yield batch

    def get_entry(self, path):
        entry = self.zim.get_entry_by_path(path)
        return entry


def get_entry_properties(entry):
    properties = {
        'path': entry.path,
        'zim_id': entry._index,
        'title': entry.title,
        'type': 'redirect' if entry.is_redirect else 'item',
        'mime_type': None,
        'size_bytes': None,
    }
    return properties

def get_redirect_target(entry):
    target = entry.get_redirect_entry()
    return target.path

def get_item_data(entry):
    item = entry.get_item()
    mime_type = item.mimetype
    size_bytes = item.size
    content = bytes(item.content) if mime_type == 'text/html' else None
    return mime_type, size_bytes, content

def parse_html(content):
    document = LexborHTMLParser(content)
    return document

def unique_nodes(nodes):
    seen = set()

    for node in nodes:
        node_id = node.mem_id

        if node_id not in seen:
            seen.add(node_id)
            yield node

def get_html_redirect(document):
    meta = document.css_first('meta[http-equiv="refresh" i]')
    if meta is None:
        return None

    content = meta.attributes.get('content', '')
    match = re.match(r'^\s*[\d.]+\s*;\s*url\s*=\s*(.+)$',
                     content, re.IGNORECASE)
    if match is None:
        return None

    target = match.group(1).strip()
    if len(target) >= 2 and target[0] in ("'", '"'):
        if target[-1] == target[0]:
            target = target[1:-1]

    if target.startswith(("'./", '"./')) and '#' in target:
        target = target[1:]

    return target

def split_target(target):
    path, _, fragment = target.partition('#')
    return path, fragment or None

def normalize_path(path, source_path):
    if path.lower().startswith(('http:', 'https:', 'geo:', '//')):
        return None
    if not path:
        return source_path
    if path.startswith('/'):
        if path.startswith('/wiki/'):
            path = path.removeprefix('/wiki')
        segments = []
    else:
        segments = source_path.split('/')[:-1]

    for segment in path.split('/'):
        if segment in ('', '.'):
            continue
        if segment == '..':
            if segments:
                segments.pop()
        else:
            segments.append(segment)

    normalized = unquote('/'.join(segments), errors='strict')

    return normalized or None

def normalize_target(target, source_path):
    path, fragment = split_target(target)
    path = normalize_path(path, source_path)
    if fragment is not None:
        fragment = unquote(fragment, errors='strict')
    return path, fragment
