import random
import psutil
from time import perf_counter

from libzim.reader import Archive
from selectolax.lexbor import LexborHTMLParser

from src.extract import extract_text, zim_path

SAMPLE_SIZE = 100000
RANDOM_SEED = 42

if __name__ == '__main__':
    zim = Archive(zim_path)
    rng = random.Random(RANDOM_SEED)

    indices = rng.sample(range(zim.entry_count), SAMPLE_SIZE)
    counts = dict.fromkeys(
        [
            'redirect',
            'non_html',
            'html_redirect',
            'unavailable_article',
            'missing_content',
            'empty_text',
            'success',
            'error',
        ], 0
    )

    process = psutil.Process()
    initial_rss = process.memory_info().rss
    peak_rss = initial_rss
    start = perf_counter()

    for index in indices:
        peak_rss = max(peak_rss, process.memory_info().rss)
        entry = zim.get_entry_by_id(index)

        if entry.is_redirect:
            counts['redirect'] += 1
            continue

        if entry.get_item().mimetype != 'text/html':
            counts['non_html'] += 1
            continue

        try:
            text = extract_text(entry)
        except Exception as exc:
            print(f'Error: {entry.path}: {exc}')
            counts['error'] += 1
            continue

        if text is None:
            document = LexborHTMLParser(bytes(entry.get_item().content))

            if document.css_first('meta[http-equiv="refresh"]'):
                counts['html_redirect'] += 1
            elif document.css_first(
                    'link[href$="download_error_placeholder.css"]'
            ):
                counts['unavailable_article'] += 1
            else:
                counts['missing_content'] += 1
                print(f'Missing content: {entry.path}')

        elif not text.strip():
            counts['empty_text'] += 1
            print(f'Empty text: {entry.path}')
        else:
            counts['success'] += 1

    elapsed = perf_counter() - start
    peak_rss = max(peak_rss, process.memory_info().rss)

    eligible = (
        SAMPLE_SIZE
        - counts['redirect']
        - counts['html_redirect']
        - counts['non_html']
        - counts['unavailable_article']
    )

    for category, count in counts.items():
        print(f'{category}: {count}')

    if eligible:
        print(f'Success rate: {counts["success"] / eligible:.2%}')
        print(f'Elapsed time: {elapsed:.3f} seconds')
        print(f'Entries/sec: {SAMPLE_SIZE / elapsed:.2f}')
        print(f'Articles/sec: {counts["success"] / elapsed:.2f}')
        print(f'Initial RSS: {initial_rss / 1024 ** 2:.2f} MiB')
        print(f'Peak observed RSS: {peak_rss / 1024 ** 2:.2f} MiB')
        print(f'RSS increase: {(peak_rss - initial_rss) / 1024 ** 2:.2f} MiB')