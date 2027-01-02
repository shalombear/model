import pytest
from libzim.reader import Archive

from src.extract import extract_text, zim_path

@pytest.fixture(scope="module")
def zim():
    return Archive(zim_path)

@pytest.mark.parametrize('path', [
    'Mathematics',
    'Quadratic_formula',
    'Sulfuric_acid',
    'Periodic_table',
    'English_phonology',
    'Python_(programming_language)',
    'Hebrew_language',
])
def test_extraction(benchmark, zim, path):
    entry = zim.get_entry_by_path(path)
    text = benchmark(extract_text, entry)

    assert text