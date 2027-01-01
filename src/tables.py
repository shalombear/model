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