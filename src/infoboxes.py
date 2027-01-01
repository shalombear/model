from src.links import extract_link
from src.lists import get_item_text, get_item_references
from src.extract import serialize

INFOBOX_SELECTOR = 'table.infobox'
SEMANTIC_SELECTOR = (
    '[datetime], [data-sort-value], [itemprop], '
    '.bday, .dday, .geo, .fn, .org, .adr, .url'
)


def get_infoboxes(content):
    infoboxes = content.css(INFOBOX_SELECTOR)
    return infoboxes

def get_infobox_title(node):
    title = node.css_first('.infobox-title, .infobox-above')

    if title is None:
        return None

    return get_item_text(title) or None

def get_infobox_rows(node):
    rows = []

    for row in node.css('tr'):
        parent = row.parent

        while parent is not None and parent.tag != 'table':
            parent = parent.parent

        if parent == node:
            rows.append(row)

    return rows

def classify_field(cells):
    if not cells:
        return None

    classes = cells[0].attributes.get('class', '').split()

    if 'infobox-header' in classes:
        return 'heading'

    if len(cells) >= 2:
        return 'labelled'

    if cells[0].tag == 'th':
        return 'heading'

    return 'unlabelled'

def extract_field(cells, source_path):
    field_type = classify_field(cells)

    if field_type is None:
        return None

    label = None
    value_cells = cells

    if field_type == 'labelled':
        label = get_item_text(cells[0])
        value_cells = cells[1:]

    elif field_type == 'heading':
        label = get_item_text(cells[0])
        value_cells = []

    links = []
    reference_ids = []

    for cell in cells:
        reference_ids.extend(get_item_references(cell))

        for anchor in cell.css('a[href]'):
            if anchor.attributes['href'].startswith('#cite_note'):
                continue
            link = extract_link(anchor, source_path)

            if link is not None:
                links.append(link)

    classes = list(
        dict.fromkeys(
            name
                for cell in cells
                for name in cell.attributes.get('class', '').split()
        )
    )

    attributes = [
        dict(cell.attributes)
        for cell in cells
    ]

    semantic_attributes = []

    for cell in cells:
        for node in cell.css(SEMANTIC_SELECTOR):
            semantic_attributes.append({
                'tag': node.tag,
                'text': get_item_text(node),
                'attributes': dict(node.attributes),
            })

    field = {
        'type': field_type,
        'label': label,
        'classes': classes,
        'attributes': attributes,
        'semantic_attributes': semantic_attributes,
        'value': '\n'.join(
            serialize(cell).strip() for cell in value_cells
        ) or None,
        'links': links,
        'reference_ids': reference_ids,
    }

    return field

def extract_infobox_fields(node, source_path):
    fields = []
    parent_index = None

    for row in get_infobox_rows(node):
        cells = [
            child for child in row.iter()
            if child.tag in ('th', 'td')
        ]

        if any(
                'infobox-title' in cell.attributes.get('class', '').split()
                or 'infobox-above' in cell.attributes.get('class', '').split()
                        for cell in cells
        ):
            continue

        field = extract_field(cells, source_path)

        if field is None:
            continue

        field['index'] = len(fields)

        if field['type'] == 'heading':
            field['parent_index'] = None
            parent_index = field['index']
        else:
            field['parent_index'] = parent_index

        fields.append(field)

    return fields

def extract_infoboxes(content, source_path, section_lookup):
    records = []

    for node in get_infoboxes(content):
        caption = next(
            (child for child in node.iter()
             if child.tag == 'caption'),
            None,
        )

        records.append({
            'path': source_path,
            'index': len(records),
            'section_index': section_lookup.get(node.mem_id),
            'classes': node.attributes.get('class', '').split(),
            'title': get_infobox_title(node),
            'caption': get_item_text(caption) or None if caption else None,
            'fields': extract_infobox_fields(node, source_path),
        })

    return records









