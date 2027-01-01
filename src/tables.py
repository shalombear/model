import re

def parse_span(value):
    match = re.match(r'\s*([0-9]+)', value)
    span = int(match.group(1)) if match else 1

    return max(1, span)

def get_table_rows(node):
    rows = []

    for row in node.css('tr'):
        parent = row.parent

        while parent is not None and parent.tag != 'table':
            parent = parent.parent

        if parent == node:
            rows.append(row)

    return rows

def get_row_cells(row):
    cells = [
        child for child in row.iter()
        if child.tag in ('th', 'td')
    ]

    return cells

def serialize_table(table):
    rows = []
    is_infobox = 'infobox' in table.attributes.get('class', '').split()

    for child in table.iter():
        if child.tag == 'caption':
            caption = serialize(child).strip()
            if caption:
                rows.append(caption)

    occupied = {}
    for row in get_table_rows(table):

        cells = []
        column = 0
        for cell in get_row_cells(row):

            while occupied.get(column, 0) > 0:
                cells.append('')
                column += 1

            value = serialize(cell).strip()
            value = re.sub(r'\s*\n\s*', '; ', value)
            cells.append(value)
            colspan = parse_span(cell.attributes.get('colspan', '1'))
            cells.extend([''] * (colspan - 1))

            rowspan = parse_span(cell.attributes.get('rowspan', '1'))
            if rowspan > 1:
                for offset in range(colspan):
                    occupied[column + offset] = rowspan

            column += colspan

        if occupied:
            last_column = max(occupied)

            if column <= last_column:
                cells.extend([''] * (last_column - column + 1))

        if cells:
            if is_infobox:
                values = [cell for cell in cells if cell]

                if values:
                    rows.append(': '.join(values))
            else:
                rows.append('\t'.join(cells))

        occupied = {
            column: remaining - 1
            for column, remaining in occupied.items()
            if remaining > 1
        }

    text = '\n'.join(rows)

    return text

def serialize(node):
    parts = []

    for child in node.iter(include_text=True):
        if child.is_text_node:
            parts.append(child.text())
            continue

        tag = child.tag
        classes = child.attributes.get('class', '').split()

        if 'reference' in classes:
            continue

        if tag in ('sub', 'sup'):
            value = child.text().strip()

            if value:
                marker = '_' if tag == 'sub' else '^'
                parts.append(f'{marker}{{{value}}}')
            continue

        if tag == 'math':
            latex = child.attributes.get('alttext')

            if latex:
                parts.append(latex)
                continue

        if tag == 'table':
            parts.append('\n\n')
            parts.append(serialize_table(child))
            parts.append('\n\n')
            continue
        if tag == 'br':
            parts.append(' ')
            continue

        if tag in {'ul', 'ol'}:
            parts.append('\n')

        parts.append(serialize(child))
        style = child.attributes.get('style', '')
        style = style.replace(' ', '').lower()

        if tag == 'span' and 'display:block' in style:
            parts.append('\n')
        elif tag in {'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6'}:
            parts.append('\n\n')
        elif tag in {'div', 'li', 'dt', 'dd', 'tr'}:
            parts.append('\n')
        elif tag in {'td', 'th'}:
            parts.append('\t')

    text = ''.join(parts)

    return text
