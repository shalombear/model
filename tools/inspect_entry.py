import argparse

from libzim.reader import Archive
from selectolax.lexbor import LexborHTMLParser

from src.extract import zim_path, extract_text

def parse_args():
    parser = argparse.ArgumentParser()

    parser.add_argument('path')
    parser.add_argument('--html', action='store_true')
    parser.add_argument('--selector')
    parser.add_argument('--text', action='store_true')

    args = parser.parse_args()
    return args

def inspect_properties(entry):
    print('Path:', entry.path)
    print('Title:', entry.title)
    print('Redirect:', entry.is_redirect)

    if entry.is_redirect:
        print('Target:', entry.get_redirect_entry().path)
    else:
        item = entry.get_item()
        print('MIME type:', item.mimetype)
        print('Size (bytes):', item.size)

def inspect_html(entry, selector=None):
    if entry.is_redirect:
        return

    item = entry.get_item()

    if item.mimetype != 'text/html':
        return

    html = bytes(item.content)

    if selector is None:
        print(html.decode('utf-8', errors='replace'))
    else:
        document = LexborHTMLParser(html)

        for node in document.css(selector):
            print(node.html)

def inspect_text(entry):
    text = extract_text(entry)
    print(text)

def main():
    args = parse_args()
    zim = Archive(zim_path)
    entry = zim.get_entry_by_path(args.path)

    inspect_properties(entry)

    if args.html or args.selector:
        inspect_html(entry, args.selector)

    if args.text:
        inspect_text(entry)


if __name__ == '__main__':
    main()