import hashlib

TRAIN_RATIO = 0.95
VALIDATION_RATIO = 0.025
TEST_RATIO = 0.025


def get_partition(path):
    digest = hashlib.sha256(path.encode('utf-8')).digest()
    value = int.from_bytes(digest[:8], 'big') / 2**64

    if value < TRAIN_RATIO:
        return 'train'

    if value < TRAIN_RATIO + VALIDATION_RATIO:
        return 'validation'

    return 'test'