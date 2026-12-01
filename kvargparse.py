import sys
from typing import Collection, Generator, Optional


class HelpScreenInvoked(Exception):
    def __init__(self, help_text):
        super().__init__('Help screen invoked.')
        self.help_text = help_text


class InvalidArgumentException(Exception):
    pass


class MalformedArgument(InvalidArgumentException):
    def __init__(self, arg: str):
        super().__init__(f'Could not parse argument: {arg}')


class ArgumentTypeMismatch(InvalidArgumentException):
    def __init__(self, arg_name: str, arg_type: type, arg_value):
        typestr = f"'{arg_type.__name__}'"
        argval = f"'{arg_value}'"
        msg = f"Argument {arg_name}: expected type {typestr}, got {argval}"
        super().__init__(msg)


class UnrecognizedChoiceException(InvalidArgumentException):
    def __init__(self, arg_name: str, arg_value):
        super().__init__(f'Unrecognized choice for {arg_name}: {arg_value}')


class DuplicateArgumentException(InvalidArgumentException):
    def __init__(self, arg: str):
        super().__init__(f'Argument passed multiple times: {arg}')


class UnrecognizedArgument(InvalidArgumentException):
    def __init__(self, arg: str):
        super().__init__(f'Unrecognized argument: {arg}')


class ArgumentTemplate:
    def __init__(self,
                 dest: str,
                 metavar: str = 'VALUE',                 # noqa: E251
                 type: type = str,                       # noqa: E251
                 choices: Optional[Collection] = None,   # noqa: E251
                 default = None,                         # noqa: E251
                 help: Optional[str] = None):            # noqa: E251
        self.dest = dest
        self.metavar = metavar
        self.type = type
        self.choices = choices
        self.default = default
        self.help = help

    def update(self, **kvargs):
        for name, val in kvargs.items():
            # This throws an exception if the attribute doesn't exist
            getattr(self, name)
            setattr(self, name, val)


class KeyValueArgParser:
    """
    Key / value argument parser
    Parses "key1=val1 key2=val2" style arguments
    """
    def __init__(self, prog=None, description=None):
        self.argbank = dict()
        self.prog = prog or sys.argv[0]
        self.description = description or ''

    def add_argument(
        self,
        *argnames: str,
        **kvargs
    ):
        # These are the defaults
        arg = ArgumentTemplate(dest=argnames[0])
        arg.update(**kvargs)
        arg.names = argnames

        for argname in argnames:
            self.argbank[argname] = arg

    def help(self) -> str:
        h = f'Usage: {self.prog} [options]\n'
        h += self.description + '\n\n'
        namecols = []
        argcols = []
        lastarg = None

        for arg in self.argbank.values():
            if arg == lastarg:
                # Do not generate further entries for aliases
                continue

            allnames = [f'{n}={arg.metavar}' for n in arg.names]
            namecols.append(', '.join(allnames))
            argcols.append(f'{arg.help}')
            lastarg = arg

        namecol_len = max([len(nc) for nc in namecols])
        for i in range(0, len(namecols)):
            nspaces = namecol_len - len(namecols[i]) + 3
            h += namecols[i] + ' ' * nspaces + argcols[i] + '\n'

        return h + '\n'

    def _generate_args(self, args: list[str]) -> Generator[(str, object)]:
        args_passed = set()

        for arg in args:
            if arg == '--help':
                raise HelpScreenInvoked(help_text=self.help())

            parts = arg.split('=')
            if len(parts) != 2:
                raise MalformedArgument(arg)

            [arg_name, arg_val] = parts
            if arg_name == '' or arg_val == '':
                raise MalformedArgument(arg)

            try:
                arg_match = self.argbank[arg_name]
                if arg_match.dest in args_passed:
                    raise DuplicateArgumentException(arg_name)

                args_passed.add(arg_match.dest)

                if arg_match.choices is not None:
                    if arg_val not in arg_match.choices:
                        raise UnrecognizedChoiceException(arg_name, arg_val)

                # Special case: boolean arguments
                if arg_match.type == bool:
                    if arg_val in {'1', 'true', 'True', 'TRUE'}:
                        yield (arg_match.dest, True)
                    elif arg_val in {'0', 'false', 'False', 'FALSE'}:
                        yield (arg_match.dest, False)
                    else:
                        raise ArgumentTypeMismatch(arg_name, bool, arg_val)

                else:
                    yield (arg_match.dest, arg_match.type(arg_val))

            except KeyError:
                raise UnrecognizedArgument(arg_name)
            except ValueError:
                raise ArgumentTypeMismatch(arg_name, arg_match.type, arg_val)

    def parse_args(self, args: list[str]) -> dict[str, object]:
        argdict = {a.dest: a.default for (_, a) in self.argbank.items()}
        argdict.update({key: val for (key, val) in self._generate_args(args)})
        return argdict
