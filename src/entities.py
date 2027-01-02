import re

from src.links import extract_link


WIKIDATA_PATTERN = re.compile(r'wikidata\.org/wiki/(Q[1-9][0-9]*)\b')
AUTHORITY_SELECTOR = '.authority-control'


def get_wikidata_id(content):
    for node in content.css(AUTHORITY_SELECTOR):
        labelledby = node.attributes.get('aria-labelledby', '')
        match = WIKIDATA_PATTERN.search(labelledby)

        if match:
            return match.group(1)

    return None

def get_coordinates(content, section_lookup):
    coordinates = []

    for node in content.css('.geo'):
        values = node.text().strip().split(';')

        if len(values) != 2:
            continue

        try:
            latitude, longitude = map(float, values)
        except ValueError:
            continue

        if not (-90 <= latitude <= 90):
            continue

        if not (-180 <= longitude <= 180):
            continue

        coordinates.append({
            'latitude': latitude,
            'longitude': longitude,
            'section_index': section_lookup.get(node.mem_id),
        })

    return coordinates

def get_authority_identifiers(content, source_path):
    identifiers = []

    for node in content.css('.authority-control .uid'):
        anchor = node.css_first('a[href]')

        if anchor is None:
            continue

        link = extract_link(anchor, source_path)

        if link is None:
            continue

        identifiers.append({
            'label': link['text'],
            'url': link['href'],
            'database': None,
            'identifier': None,
        })

    return identifiers

def extract_entities(content, source_path, section_lookup):
    record = {
        'path': source_path,
        'wikidata_id': get_wikidata_id(content),
        'coordinates': get_coordinates(content, section_lookup),
        'authority_identifiers': get_authority_identifiers(
            content, source_path
        ),
    }

    return record