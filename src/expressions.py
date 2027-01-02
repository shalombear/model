MATH_SELECTOR = 'math'


def get_expressions(content):
    return content.css(MATH_SELECTOR)


def extract_expression(node):
    latex = node.attributes.get('alttext')

    if not latex:
        annotation = node.css_first(
            'annotation[encoding="application/x-tex"]'
        )
        if annotation is not None:
            latex = annotation.text().strip() or None

    display_type = node.attributes.get('display')
    parent = node.parent

    while display_type is None and parent is not None:
        classes = parent.attributes.get('class', '').split()

        if 'mwe-math-element-block' in classes:
            display_type = 'block'
        elif 'mwe-math-element-inline' in classes:
            display_type = 'inline'

        parent = parent.parent

    record = {
        'latex': latex,
        'mathml': node.html,
        'display_type': display_type,
    }

    return record


def extract_expressions(content, source_path, section_lookup):
    records = []

    for node in get_expressions(content):
        record = extract_expression(node)

        record['path'] = source_path
        record['index'] = len(records)
        record['section_index'] = section_lookup.get(node.mem_id)

        records.append(record)

    return records