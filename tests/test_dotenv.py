from textwrap import dedent

from envcheck.dotenv import parse


def test_parses_common_forms() -> None:
    result = parse(dedent("""
        # comment
        PLAIN=value
        export EXPORTED=1
        SPACED = spaced value
        EMPTY=
        EMPTY_QUOTED=""
        WITH_COMMENT=abc # trailing
        ONLY_COMMENT= # nothing here
        HASH_IN_VALUE=abc#def
        SINGLE='x'
        not a variable
        1INVALID=x
    """))

    assert {name: v.empty for name, v in result.items()} == {
        "PLAIN": False,
        "EXPORTED": False,
        "SPACED": False,
        "EMPTY": True,
        "EMPTY_QUOTED": True,
        "WITH_COMMENT": False,
        "ONLY_COMMENT": True,
        "HASH_IN_VALUE": False,
        "SINGLE": False,
    }


def test_line_numbers_and_multiline_values() -> None:
    result = parse('A=1\nKEY="-----BEGIN\nline\n-----END"\nB=2\n')

    assert [(v.name, v.line) for v in result.values()] == [("A", 1), ("KEY", 2), ("B", 5)]
    assert not result["KEY"].empty


def test_escaped_quote_does_not_close_value() -> None:
    result = parse('A="say \\"hi\\""\nB=2')
    assert set(result) == {"A", "B"}


def test_later_definition_wins() -> None:
    result = parse("A=1\nA=\n")
    assert result["A"].empty
    assert result["A"].line == 2
