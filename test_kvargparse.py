import kvargparse
import pytest


@pytest.fixture
def testparser():
    parser = kvargparse.KeyValueArgParser()
    parser.add_argument('a')
    parser.add_argument('b', help='Help for b')
    parser.add_argument('meow', default='Meow!')
    parser.add_argument('weight', metavar='kg', type=int)
    return parser

def test_generate_args(testparser):
    with pytest.raises(kvargparse.HelpScreenInvoked):
        for _ in testparser._generate_args(['./test.py', '--help']):
            pass

    test_input = ['./test.py']
    result = [x for x in testparser._generate_args(test_input)]
    assert result == []

    test_input = ['./test.py', 'a=x', 'b=y', 'meow=nya', 'weight=12']
    result = {k: v for (k, v) in testparser._generate_args(test_input)}
    assert result == {'a': 'x', 'b': 'y', 'meow': 'nya', 'weight': 12}

def test_basicargs(testparser):
    defaults = {'a': None, 'b': None, 'meow': 'Meow!', 'weight': None}
    assert testparser.parse_args([]) == defaults

    results1 = defaults
    results1['a'] = '1'
    assert testparser.parse_args(['./test.py', 'a=1']) == results1

def test_help(testparser):
    with pytest.raises(kvargparse.HelpScreenInvoked):
        testparser.parse_args(['./test.py', '--help'])

    with pytest.raises(kvargparse.HelpScreenInvoked):
        testparser.parse_args(['./test.py', 'a=1', '--help'])

    with pytest.raises(kvargparse.HelpScreenInvoked):
        testparser.parse_args(['./test.py', '--help', 'meow=Miau!'])
