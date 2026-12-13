import deltadd
import pytest
import random
import tempfile


class TempFileForTesting():
    def __init__(self):
        self.f = tempfile.NamedTemporaryFile()

        # Expose some interfaces
        self.read = self.f.read
        self.write = self.f.write
        self.seek = self.f.seek
        self.name = self.f.name

    def __del__(self):
        self.f.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        return False

    def write_random_bytes(self, count: int):
        self.f.write(random.randbytes(count))

    def write_sequential_bytes(
            self, count: int, start: int = 0, step: int = 1):

        current_byte = start
        for i in range(0, count):
            self.f.write(current_byte.to_bytes())
            current_byte += step


def get_default_args():
    return {
        'iseek': 0, 'oseek': 0, 'count': None, 'bs': 512,
        'simulate': False, 'status': None
    }


@pytest.mark.parametrize(
    "src_len,dest_len",
    [(1000, 1000), (50, 51), (512, 512), (1, 1), (0, 0), (100, 50), (60, 100),
     (0, 600), (700, 0)]
)
def test_write(src_len, dest_len):
    with TempFileForTesting() as src:
        with TempFileForTesting() as dest:
            src.write_random_bytes(src_len)
            dest.write_random_bytes(dest_len)
            src.seek(0)
            dest.seek(0)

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


@pytest.mark.parametrize(
    "iseek,oseek,count,src_len,dest_len",
    [(0, 0, 50, 100, 100), (0, 4, 48, 100, 100), (7, 0, 48, 100, 100),
     (2, 9, 23, 80, 100), (2, 9, 23, 101, 64), (2, 9, 0, 80, 100)]
)
def test_seek(iseek, oseek, count, src_len, dest_len):
    with TempFileForTesting() as src:
        with TempFileForTesting() as dest:
            src.write_sequential_bytes(src_len, start=0x00, step=1)
            dest.write_sequential_bytes(dest_len, start=0xFF, step=-1)
            src.seek(0)
            dest.seek(0)

            args = get_default_args()
            args['if'] = src.name
            args['of'] = dest.name
            args['iseek'] = iseek
            args['oseek'] = oseek
            args['count'] = count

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

            assert new_src_data == old_src_data
            assert new_dest_data[oseek:oseek+count] == \
                   old_src_data[iseek:iseek+count]
