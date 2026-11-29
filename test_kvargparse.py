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
        for _ in testparser._generate_args(['--help']):
            pass

    test_input = []
    result = [x for x in testparser._generate_args(test_input)]
    assert result == []

    test_input = ['a=x', 'b=y', 'meow=nya', 'weight=12']
    result = {k: v for (k, v) in testparser._generate_args(test_input)}
    assert result == {'a': 'x', 'b': 'y', 'meow': 'nya', 'weight': 12}


def test_basicargs(testparser):
    defaults = {'a': None, 'b': None, 'meow': 'Meow!', 'weight': None}
    assert testparser.parse_args([]) == defaults

    results1 = defaults
    results1['a'] = '1'
    assert testparser.parse_args(['a=1']) == results1

    results2 = defaults
    results2['a'] = '2'
    results2['b'] = 'foo'
    results2['weight'] = 666
    assert testparser.parse_args(['a=2', 'b=foo', 'weight=666']) == results2


def test_failures(testparser):
    with pytest.raises(kvargparse.InvalidArgumentException):
        testparser.parse_args(['unknown=3'])

    with pytest.raises(kvargparse.ArgumentTypeMismatch):
        testparser.parse_args(['weight=heavy'])

    with pytest.raises(kvargparse.MalformedArgument):
        testparser.parse_args(['--unknown-option'])

    with pytest.raises(kvargparse.MalformedArgument):
        testparser.parse_args(['meow'])

    with pytest.raises(kvargparse.MalformedArgument):
        testparser.parse_args(['--unknown-option'])

    with pytest.raises(kvargparse.MalformedArgument):
        testparser.parse_args(['meow='])

    with pytest.raises(kvargparse.DuplicateArgumentException):
        testparser.parse_args(['meow=mew', 'meow=nyaa'])


def test_dest():
    parser = kvargparse.KeyValueArgParser()
    parser.add_argument('cat', dest='kitty')
    assert parser.parse_args(['cat=meow']) == {'kitty': 'meow'}

    with pytest.raises(kvargparse.InvalidArgumentException):
        assert parser.parse_args(['kitty=meow'])

    parser = kvargparse.KeyValueArgParser()
    parser.add_argument('in', 'input', dest='inputarg')
    assert parser.parse_args(['in=1234']) == {'inputarg': '1234'}
    assert parser.parse_args(['input=1234']) == {'inputarg': '1234'}

    with pytest.raises(kvargparse.DuplicateArgumentException):
        parser.parse_args(['in=1234', 'input=321'])


def test_aliases():
    parser = kvargparse.KeyValueArgParser()
    parser.add_argument('fs', 'filesystem')
    assert parser.parse_args(['fs=btrfs']) == {'fs': 'btrfs'}
    assert parser.parse_args(['filesystem=ext4']) == {'fs': 'ext4'}

    with pytest.raises(kvargparse.DuplicateArgumentException):
        parser.parse_args(['fs=fat32', 'filesystem=hpfs'])


def test_types():
    parser = kvargparse.KeyValueArgParser()
    parser.add_argument('debug', type=bool)
    assert parser.parse_args(['debug=True']) == {'debug': True}
    assert parser.parse_args(['debug=1']) == {'debug': True}
    assert parser.parse_args(['debug=False']) == {'debug': False}
    assert parser.parse_args(['debug=0']) == {'debug': False}

    with pytest.raises(kvargparse.ArgumentTypeMismatch):
        assert parser.parse_args(['debug=meow'])


def test_help(testparser):
    with pytest.raises(kvargparse.HelpScreenInvoked):
        testparser.parse_args(['--help'])

    with pytest.raises(kvargparse.HelpScreenInvoked):
        testparser.parse_args(['a=1', '--help'])

    with pytest.raises(kvargparse.HelpScreenInvoked):
        testparser.parse_args(['--help', 'meow=Miau!'])
