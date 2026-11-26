#!/usr/bin/env python3
"""
delta dd
Works just as the dd command, but writes only what is has to.

Use it to minimize flash wear and cut down time
writing incremental updates to raw images.
"""

__author__ = 'Krista Karppinen'
__license__ = 'GPLv3'

import sys
from kvargparse import (
    KeyValueArgParser, HelpScreenInvoked, InvalidArgumentException)


def main(args):
    """ Main entry point of the app """
    print('hello world')
    print(args)


if __name__ == '__main__':
    """ This is executed when run from the command line """
    parser = KeyValueArgParser(
        description='Copy data from input to output, ' +
                    'only writing what\'s necessary.'
    )

    parser.add_argument(
        'if', metavar='FILE', help='read from FILE instead of standard input')
    parser.add_argument(
        'of', metavar='FILE', help='write to FILE instead of standard output')
    parser.add_argument(
        'bs', metavar='BYTES', type=int, default=512,
        help='read and write up to BYTES bytes at a time (default: 512)')
    parser.add_argument(
        'count', metavar='N', type=int,
        help='copy only N input blocks')
    parser.add_argument(
        'seek', 'oseek', metavar='BYTES', type=int, default=0,
        help='skip N bs sized output blocks')
    parser.add_argument(
        'skip', 'iseek', metavar='BYTES', type=int, default=0,
        help='skip N bs sized input blocks')

    try:
        args = parser.parse_args(sys.argv[1:])
    except HelpScreenInvoked as e:
        print(e.help_text)
        sys.exit(0)
    except InvalidArgumentException as e:
        print(e)
        sys.exit(1)

    main(args)
