import deltadd
import pytest
import random
import tempfile


class RandomBinaryTempFile():
    def __init__(self, length: int = None):
        self.f = tempfile.NamedTemporaryFile()
        if length is None:
            length = random.randint(100, 1000)

        # Expose some interfaces
        self.read = self.f.read
        self.write = self.f.write
        self.seek = self.f.seek
        self.name = self.f.name

        self.write_random_bytes(length)
        self.seek(0)

    def __del__(self):
        self.f.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        return False

    def write_random_bytes(self, count: int):
        self.f.write(random.randbytes(count))


def get_default_args():
    return {
        'iseek': 0, 'oseek': 0, 'count': None, 'bs': 512,
        'simulate': False, 'status': None
    }


@pytest.mark.parametrize("src_len,dest_len", \
[(1000, 1000), (50, 51), (512, 512), (1, 1), (0, 0), (100, 50), (60, 100), \
(0, 600), (700, 0)])
def test_write(src_len, dest_len):
    with RandomBinaryTempFile(src_len) as src:
        with RandomBinaryTempFile(dest_len) as dest:
            args = get_default_args()
            args['if'] = src.name
            args['of'] = dest.name

            old_src_data = src.read()
            assert len(old_src_data) == src_len
            src.seek(0)

            old_dest_data = dest.read()
            assert len(old_dest_data) == dest_len
            dest.seek(0)

            deltadd.process(src, dest, args)

            src.seek(0)
            dest.seek(0)
            new_src_data = src.read()
            new_dest_data = dest.read()

            assert len(new_src_data) == src_len
            assert len(new_dest_data) == max(src_len, dest_len)
            assert new_src_data == old_src_data
            assert new_dest_data[:src_len] == old_src_data
            assert new_dest_data[src_len+1:] == old_dest_data[src_len+1:]
