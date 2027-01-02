HEADING_SELECTOR = 'h1, h2, h3, h4, h5, h6'

def get_headings(content):
    return [
        node for node in content.css(HEADING_SELECTOR)
        if node.attributes.get('id') != 'mw-toc-heading'
    ]

def get_heading_level(heading):
    level = int(heading.tag[1:])
    return level

def get_heading_anchor(heading):
    anchor = heading.attributes.get('id')
    return anchor or None

def get_alternate_anchors(heading):
    anchors = [
        node.attributes['id']
        for node in heading.css('span[id]')
        if node.attributes['id']
    ]
    return anchors

def get_heading_text(heading):
    text = heading.text().strip()
    return text

def get_section(heading, index, parent_index):
    section = {
        'index': index,
        'heading': get_heading_text(heading),
        'level': get_heading_level(heading),
        'anchor': get_heading_anchor(heading),
        'alternate_anchors': get_alternate_anchors(heading),
        'parent_index': parent_index,
    }
    return section

def get_sections(content):
    sections = []
    stack = []

    for index, heading in enumerate(get_headings(content)):
        level = get_heading_level(heading)

        while stack and stack[-1]['level'] >= level:
            stack.pop()

        parent_index = stack[-1]['index'] if stack else None
        section = get_section(heading, index, parent_index)

        sections.append(section)
        stack.append(section)

    return sections

def get_section_lookup(content):
    lookup = {}
    headings = {
        heading.mem_id: index
        for index, heading in enumerate(get_headings(content))
    }
    section_index = None

    for node in content.traverse():
        if node.mem_id in headings:
            section_index = headings[node.mem_id]

        lookup[node.mem_id] = section_index

    return lookup
