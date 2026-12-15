from abc import ABC, abstractmethod
from datetime import timedelta
from math import ceil
from sys import stderr
from time import time

import curses


class StatusData:
    def __init__(self, starttime=None, block_count=-1):
        self.starttime = starttime
        self.blocks_done = 0
        self.blocks_written = 0
        self.block_count = block_count

    @property
    def blocks_unchanged(self):
        return self.blocks_done - self.blocks_written

    def record_write(self):
        self.blocks_written += 1
        self.blocks_done += 1

    def record_skip(self):
        self.blocks_done += 1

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

    def pre_finish(self):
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


class BlockMapStatusData(StatusData):
    def __init__(self, block_count, blocks_per_cell: int, starttime=None):
        super().__init__(starttime=starttime, block_count=block_count)
        self.blockmap = []
        self.blocks_per_cell = blocks_per_cell
        self.current_cell_written = False
        self.current_block_count = 0

    def _advance_block(self):
        self.current_block_count += 1
        if self.current_block_count >= self.blocks_per_cell:
            self.blockmap.append(self.current_cell_written)
            self.current_block_count = 0
            self.current_cell_written = False

    def record_write(self):
        super().record_write()
        self.current_cell_written = True
        self._advance_block()

    def record_skip(self):
        super().record_skip()
        self._advance_block()


class CursesView(StatusView):
    def __init__(self, data: StatusData = None):
        super().__init__(data=data)

        self.stdscr = curses.initscr()
        curses.noecho()
        curses.cbreak()
        self.stdscr.keypad(True)

        curses.start_color()
        curses.init_pair(1, curses.COLOR_WHITE, curses.COLOR_BLUE)
        curses.init_pair(2, curses.COLOR_BLACK, curses.COLOR_WHITE)
        curses.init_pair(3, curses.COLOR_BLACK, curses.COLOR_CYAN)
        curses.curs_set(0)

        self.stdscr.leaveok(True)
        self.stdscr.bkgd(' ', curses.color_pair(1))
        self.stdscr.erase()

        self.header = self.stdscr.subwin(1, curses.COLS, 0, 0)
        self.header.bkgd(' ', curses.color_pair(2))
        self.header.erase()
        self.header.addstr(0, 1, 'deltadd progress')

        self.footer = self.stdscr.subwin(1, curses.COLS, curses.LINES - 1, 0)
        self.footer.bkgd(" ", curses.color_pair(2))
        self.footer.erase()

        self.blockmap_width = curses.COLS
        self.blockmap_height = curses.LINES - 2
        self.blockmap = \
            self.stdscr.subwin(self.blockmap_height, self.blockmap_width, 1, 0)
        self.blockmap.bkgd(curses.ACS_CKBOARD, curses.color_pair(2))
        self.blockmap.erase()

        self.stdscr.refresh()

        cell_count = self.blockmap_width * self.blockmap_height
        blocks_per_cell = ceil(self.data.block_count / cell_count)
        self.data = BlockMapStatusData(
            self.data.block_count, blocks_per_cell,
            starttime=self.data.starttime
        )

    def draw_blockmap(self):
        for i, cell in enumerate(self.data.blockmap):
            if cell:
                # This block has been written
                c = curses.ACS_DIAMOND
            else:
                # This block has been skipped
                c = curses.ACS_CKBOARD

            y = i // self.blockmap_width
            x = i % self.blockmap_width
            self.blockmap.addch(y, x, c, curses.color_pair(3))

        self.blockmap.refresh()

    def draw(self):
        (t, v) = self.data.get_t_and_v()
        self.footer.addstr(
            0, 1, f'{str(t)}: writing data at {v} blocks / s               ')
        self.footer.refresh()

        self.draw_blockmap()

    def pre_finish(self):
        self.draw_blockmap()

        (t, _) = self.data.get_t_and_v()
        self.footer.erase()
        self.footer.addstr(
            0, 1, f'Operation finished in {str(t)}. Press any key to exit.')
        self.footer.refresh()
        self.stdscr.getch()

    def finish(self):
        curses.nocbreak()
        self.stdscr.keypad(False)
        curses.echo()
        curses.endwin()


StatusView.register_subclass('none', NullStatusView)
StatusView.register_subclass('noxfer', NullStatusView)
StatusView.register_subclass('xfer', FinalStatisticsView)
StatusView.register_subclass('progress', ProgressView)
StatusView.register_subclass('curses', CursesView)
