#!/usr/bin/env python3
"""
delta dd
Works just as the dd command, but writes only what is has to.

Use it to minimize flash wear and cut down time
writing incremental updates to raw images.
"""

__author__ = 'Krista Karppinen'
__license__ = 'GPLv3'

import io
import os
import math
import sys
import time

from kvargparse import (
    KeyValueArgParser, HelpScreenInvoked, InvalidArgumentException)
from status import StatusData, StatusView
from timer import RepeatingEventTimer


def process(f_src, f_dest, args) -> int:
    try:
        f_src.seek(args['iseek'])
    except io.UnsupportedOperation:
        # If we can't seek input, say stdin, read to skip instead
        f_src.read(args['iseek'])

    disable_diff = False

    try:
        f_dest.seek(args['oseek'])
    except io.UnsupportedOperation as e:
        # If we can't seek output, say stdout, there's no way we can do diff
        disable_diff = True

        # Accept a value of 0 for output seek, otherwise reraise
        if args['oseek'] != 0:
            raise e

    block_count = args['count']
    if block_count is None:
        src_bytecount = os.fstat(f_src.fileno()).st_size
        if src_bytecount > 0:
            block_count = math.ceil(src_bytecount / args['bs'])

    status_view = StatusView.create_view(
        args['status'],
        data=StatusData(starttime=time.time(), block_count=block_count)
    )

    status_timer = None
    if args['status'] not in {'none', 'noxfer'}:
        status_timer = RepeatingEventTimer(2.0)
        status_timer.start()

    try:
        while block_count is None or \
              status_view.data.blocks_done < block_count:

            src_block = f_src.read(args['bs'])
            if not src_block:
                break

            if disable_diff:
                if not args['simulate']:
                    f_dest.write(src_block)
                status_view.data.record_write()
            else:
                dest_block = f_dest.read(args['bs'])

                if src_block != dest_block:
                    if not args['simulate']:
                        if dest_block:
                            f_dest.seek(-len(dest_block), os.SEEK_CUR)
                        f_dest.write(src_block)
                    status_view.data.record_write()
                else:
                    status_view.data.record_skip()

            if status_timer is not None and status_timer.pop():
                status_view.draw()

        status_view.pre_finish()

    except KeyboardInterrupt:
        pass

    finally:
        if status_timer is not None:
            status_timer.cancel()

        if args['status'] not in {'none', 'noxfer'}:
            sys.stdout.flush()
            status_view.finish()

    return status_view.data.blocks_written


def open_or(path, mode, default=None):
    return default if path is None else open(path, mode)


def main(args):
    open_existing = args['of'] is not None and os.path.exists(args['of'])
    dest_mode = 'r+b' if open_existing else 'w+b'
    b_stdout = sys.stdout.buffer

    with open_or(args['if'], 'rb', default=sys.stdin.buffer) as f_src:
        with open_or(args['of'], dest_mode, default=b_stdout) as f_dest:
            process(f_src, f_dest, args)


if __name__ == '__main__':
    """ This is executed when run from the command line """
    parser = KeyValueArgParser(
        description='Copy data from input to output, ' +
                    'only writing what\'s necessary.'
    )

    parser.add_argument(
        'if', metavar='FILE',
        help='read from FILE instead of standard input')
    parser.add_argument(
        'of', metavar='FILE',
        help='write to FILE instead of standard output. Beware: using ' +
             'standard output, which can\'t be seeked, disables the diff ' +
             'function!')
    parser.add_argument(
        'bs', metavar='BYTES', type=int, default=512,
        help='read and write up to BYTES bytes at a time (default: 512)')
    parser.add_argument(
        'count', metavar='N', type=int, help='copy only N input blocks')
    parser.add_argument(
        'iseek', 'skip', metavar='BYTES', type=int, default=0,
        help='skip N bs sized input blocks')
    parser.add_argument(
        'oseek', 'seek', metavar='BYTES', type=int, default=0,
        help='skip N bs sized output blocks')
    parser.add_argument(
        'simulate', metavar='BOOL', type=bool, default=False,
        help='Only simulate, do not write anything')
    parser.add_argument(
        'status', metavar='LEVEL', default='xfer',
        choices=['none', 'noxfer', 'xfer', 'progress', 'curses'],
        help='''The LEVEL of information to print to standard error;
                          \'none\' suppresses everything but error messages,
                          \'noxfer\' suppresses the final transfer statistics,
                          \'xfer\' shows final transfer statistics (default),
                          \'progress\' shows periodic transfer statistics,
                          \'curses\' shows a detailed block map using ncurses
             ''')

    try:
        args = parser.parse_args(sys.argv[1:])
    except HelpScreenInvoked as e:
        print(e.help_text)
        sys.exit(0)
    except InvalidArgumentException as e:
        print(e)
        sys.exit(1)

    main(args)
