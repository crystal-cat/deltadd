from abc import ABC, abstractmethod
from datetime import timedelta
from sys import stderr
from time import time


class StatusData:
    def __init__(self, starttime=None, block_count=-1):
        self.starttime = starttime
        self.blocks_done = 0
        self.blocks_written = 0
        self.block_count = block_count

    @property
    def blocks_unchanged(self):
        return self.blocks_done - self.blocks_written

    def get_t_and_v(self):
        t = timedelta(seconds=(time() - self.starttime))
        v = self.blocks_done / t.total_seconds()
        return (t, v)


class StatusView(ABC):
    SUBCLASSES = dict()

    def __init__(self, data: StatusData = None):
        self.data = data if data is not None else StatusData(time())

    @classmethod
    def register_subclass(cls, status_arg: str, subclass):
        cls.SUBCLASSES[status_arg] = subclass

    @classmethod
    def create_view(cls, status_arg: str, *args, **kwargs):
        return cls.SUBCLASSES[status_arg](*args, **kwargs)

    @abstractmethod
    def draw(self):
        pass

    @abstractmethod
    def finish(self):
        pass


class NullStatusView(StatusView):
    def draw(self):
        pass

    def finish(self):
        pass


class ProgressView(StatusView):
    def _draw(self):
        (t, v) = self.data.get_t_and_v()

        stderr.write(f'\r{str(t)}, ')
        stderr.write(f'{self.data.blocks_done} blocks read, ')
        stderr.write(f'{self.data.blocks_written} blocks written, ')
        stderr.write(f'{self.data.blocks_unchanged} blocks unchanged, ')
        stderr.write(f'{v:.2f} blocks/s   ')

    def draw(self):
        self._draw()
        stderr.flush()

    def finish(self):
        self._draw()
        stderr.write('\n')
        stderr.flush()


class FinalStatisticsView(ProgressView):
    def draw(self):
        pass


StatusView.register_subclass('none', NullStatusView)
StatusView.register_subclass('noxfer', NullStatusView)
StatusView.register_subclass('xfer', FinalStatisticsView)
StatusView.register_subclass('progress', ProgressView)
