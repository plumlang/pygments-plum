"""The tokens of particular constructs."""

import pytest
from pygments.token import (
    Comment,
    Keyword,
    Name,
    Number,
    Operator,
    Punctuation,
    String,
    Text,
    Whitespace,
)

from pygments_plum import PlumLexer


def lex(code):
    """The tokens of `code`, without whitespace, merging neighbours of the
    same type."""
    out = []
    for token, value in PlumLexer().get_tokens(code):
        if token in Whitespace or (token in Text and value.isspace()):
            continue
        if out and out[-1][0] is token:
            out[-1] = (token, out[-1][1] + value)
        else:
            out.append((token, value))
    return out


def kinds(code):
    return dict((value, token) for token, value in lex(code))


# Keywords


@pytest.mark.parametrize(
    "word, token",
    [
        ("plant", Keyword.Declaration),
        ("root", Keyword.Declaration),
        ("branch", Keyword.Declaration),
        ("tree", Keyword.Declaration),
        ("trait", Keyword.Declaration),
        ("kind", Keyword.Declaration),
        ("seed", Keyword.Namespace),
        ("good", Keyword.Constant),
        ("bad", Keyword.Constant),
        ("true", Keyword.Constant),
        ("false", Keyword.Constant),
        ("none", Keyword.Constant),
        ("if", Keyword),
        ("else", Keyword),
        ("match", Keyword),
        ("for", Keyword),
        ("while", Keyword),
        ("break", Keyword),
        ("continue", Keyword),
        ("return", Keyword),
        ("try", Keyword),
        ("catch", Keyword),
        ("finally", Keyword),
        ("throw", Keyword),
        ("spawn", Keyword),
        ("weak", Keyword),
        ("and", Operator.Word),
        ("or", Operator.Word),
        ("not", Operator.Word),
        ("in", Operator.Word),
        ("is", Operator.Word),
        ("as", Operator.Word),
        ("self", Name.Builtin.Pseudo),
        ("super", Name.Builtin.Pseudo),
        ("_", Keyword.Pseudo),
    ],
)
def test_keyword(word, token):
    assert lex(word) == [(token, word)]


@pytest.mark.parametrize(
    "word",
    ["elif", "void", "plants", "planter", "_private", "name2", "good_bye", "nonexistent"],
)
def test_not_a_keyword(word):
    assert lex(word) == [(Name, word)]


def test_declarations():
    assert lex("branch area(r: float) -> float") == [
        (Keyword.Declaration, "branch"),
        (Name.Function, "area"),
        (Punctuation, "("),
        (Name, "r"),
        (Punctuation, ":"),
        (Keyword.Type, "float"),
        (Punctuation, ")"),
        (Operator, "->"),
        (Keyword.Type, "float"),
    ]
    assert kinds("tree Circle : Shape {")["Circle"] is Name.Class
    assert kinds("trait Shape {")["Shape"] is Name.Class
    assert kinds("kind Direction { North }")["Direction"] is Name.Class
    assert kinds("root limit = 10")["limit"] is Name.Constant
    assert kinds("plant total = 0")["total"] is Name.Variable


def test_seed():
    assert lex("seed net.http as web") == [
        (Keyword.Namespace, "seed"),
        (Name.Namespace, "net.http"),
        (Keyword.Namespace, "as"),
        (Name.Namespace, "web"),
    ]
    assert lex("seed ./models/user") == [
        (Keyword.Namespace, "seed"),
        (Name.Namespace, "./models/user"),
    ]
    tokens = lex("seed math { sqrt, PI }")
    assert tokens[:3] == [
        (Keyword.Namespace, "seed"),
        (Name.Namespace, "math"),
        (Punctuation, "{"),
    ]
    assert (Name.Constant, "PI") in tokens
    # The seed state ends with the line.
    assert lex("seed io\nplant x = 1")[2] == (Keyword.Declaration, "plant")


def test_builtins_and_types():
    assert kinds("drop(len(xs))")["drop"] is Name.Builtin
    assert kinds("drop(len(xs))")["len"] is Name.Builtin
    # A conversion is a built-in function when called, a type otherwise.
    assert kinds("int(text)")["int"] is Name.Builtin
    assert kinds("n: int")["int"] is Keyword.Type
    assert kinds("m: map[str, bool]")["map"] is Keyword.Type
    assert kinds("m: map[str, bool]")["bool"] is Keyword.Type
    assert kinds("throw ValueError(msg)")["ValueError"] is Name.Exception
    assert kinds("plant c = Circle(1.0)")["Circle"] is Name.Class
    assert kinds("drop(MAX_SIZE)")["MAX_SIZE"] is Name.Constant
    # After a dot, a name is a member, even a built-in's name.
    assert lex("s.len()")[:3] == [
        (Name, "s"),
        (Punctuation, "."),
        (Name.Attribute, "len"),
    ]
    assert lex("p?.name")[1:] == [(Operator, "?."), (Name.Attribute, "name")]


# Strings


def test_plain_string_and_escapes():
    assert lex(r'"a\tb \{x\} \u{1F351} \q"') == [
        (String.Double, '"a'),
        (String.Escape, r"\t"),
        (String.Double, "b "),
        (String.Escape, r"\{"),
        (String.Double, "x"),
        (String.Escape, r"\}"),
        (String.Double, " "),
        (String.Escape, r"\u{1F351}"),
        # An unknown escape is plain string text, not an Error token.
        (String.Double, r' \q"'),
    ]


def test_interpolation_is_an_expression():
    assert lex('"Hi {user.name + "!"}"') == [
        (String.Double, '"Hi '),
        (String.Interpol, "{"),
        (Name, "user"),
        (Punctuation, "."),
        (Name.Attribute, "name"),
        (Operator, "+"),
        (String.Double, '"!"'),
        (String.Interpol, "}"),
        (String.Double, '"'),
    ]


def test_interpolation_format_spec():
    assert lex('"{self.area():.2} {n:>5}"') == [
        (String.Double, '"'),
        (String.Interpol, "{"),
        (Name.Builtin.Pseudo, "self"),
        (Punctuation, "."),
        (Name.Attribute, "area"),
        (Punctuation, "()"),
        (String.Interpol, ":.2}"),
        (String.Double, " "),
        (String.Interpol, "{"),
        (Name, "n"),
        (String.Interpol, ":>5}"),
        (String.Double, '"'),
    ]


def test_interpolation_nesting():
    # A map literal and a string with its own interpolation inside one.
    tokens = lex('"{f({"a": 1})} {"in {x}"} end"')
    assert (Punctuation, ":") in tokens  # inside brackets, not a format
    assert tokens[-1] == (String.Double, ' end"')
    assert [v for t, v in tokens if t is String.Interpol] == ["{", "}", "{", "{", "}", "}"]


def test_unclosed_string_ends_at_newline():
    assert lex('"never closed\nplant x = 1')[1] == (Keyword.Declaration, "plant")


def test_triple_quoted_string_spans_lines():
    code = 'root POEM = """\n    Roses are "red",\n    {colour}.\n    """\ndrop(POEM)'
    tokens = lex(code)
    assert tokens[:3] == [
        (Keyword.Declaration, "root"),
        (Name.Constant, "POEM"),
        (Operator, "="),
    ]
    assert tokens[3] == (String.Double, '"""\n    Roses are "red",\n    ')
    assert tokens[4:7] == [
        (String.Interpol, "{"),
        (Name, "colour"),
        (String.Interpol, "}"),
    ]
    assert tokens[7] == (String.Double, '.\n    """')
    assert tokens[8] == (Name.Builtin, "drop")


def test_single_quotes_are_still_a_string():
    assert lex("'single'") == [(String.Single, "'single'")]


# Numbers


@pytest.mark.parametrize(
    "text, token",
    [
        ("0", Number.Integer),
        ("42", Number.Integer),
        ("1_000_000", Number.Integer),
        ("0xFF", Number.Hex),
        ("0xdead_BEEF", Number.Hex),
        ("0o755", Number.Oct),
        ("0b1010_0101", Number.Bin),
        ("3.14", Number.Float),
        ("1e9", Number.Float),
        ("6.022e23", Number.Float),
        ("2.5e-3", Number.Float),
        ("1E+2", Number.Float),
        ("1_000.000_5", Number.Float),
    ],
)
def test_number(text, token):
    assert lex(text) == [(token, text)]


def test_ranges_and_methods_on_numbers():
    assert lex("1..5") == [(Number.Integer, "1"), (Operator, ".."), (Number.Integer, "5")]
    assert lex("0..=3") == [(Number.Integer, "0"), (Operator, "..="), (Number.Integer, "3")]
    assert lex("2.max(3)")[:3] == [
        (Number.Integer, "2"),
        (Punctuation, "."),
        (Name.Attribute, "max"),
    ]


# Comments


def test_comment():
    assert lex("plant x = 1  # the answer, {not} \"interpolated\"") == [
        (Keyword.Declaration, "plant"),
        (Name.Variable, "x"),
        (Operator, "="),
        (Number.Integer, "1"),
        (Comment.Single, '# the answer, {not} "interpolated"'),
    ]


def test_block_comment_nests_and_spans_lines():
    assert lex('#[ a\n  #[ nested ]# "b" plant\n]# plant x = #[ c ]# 1') == [
        (Comment.Multiline, '#[ a\n  #[ nested ]# "b" plant\n]#'),
        (Keyword.Declaration, "plant"),
        (Name.Variable, "x"),
        (Operator, "="),
        (Comment.Multiline, "#[ c ]#"),
        (Number.Integer, "1"),
    ]


def test_unclosed_block_comment_runs_to_the_end():
    assert lex("#[ open #[ ]#\nplant x = 1\n") == [
        (Comment.Multiline, "#[ open #[ ]#\nplant x = 1\n"),
    ]


def test_doc_comment():
    # (lex() merges neighbouring tokens of a type: the two ## lines are two)
    assert [t for t in PlumLexer().get_tokens("## Adds *two*.\n##\n") if t[0] is String.Doc] == [
        (String.Doc, "## Adds *two*."),
        (String.Doc, "##"),
    ]
    assert lex("### not a doc\n##[ a doc ]#") == [
        (Comment.Single, "### not a doc"),
        (String.Doc, "##[ a doc ]#"),
    ]


def test_comment_markers_in_strings():
    assert lex('"#[ no ]# ## no"') == [(String.Double, '"#[ no ]# ## no"')]


def test_hash_in_string_is_not_a_comment():
    assert lex('drop("#1 {n} # not a comment")  # a comment') == [
        (Name.Builtin, "drop"),
        (Punctuation, "("),
        (String.Double, '"#1 '),
        (String.Interpol, "{"),
        (Name, "n"),
        (String.Interpol, "}"),
        (String.Double, ' # not a comment"'),
        (Punctuation, ")"),
        (Comment.Single, "# a comment"),
    ]
    tokens = lex('"""\n# still the string\n"""')
    assert tokens == [(String.Double, '"""\n# still the string\n"""')]


# Operators


def test_operators_longest_first():
    code = "// //= ** **= << <<= >> >>= == != <= >= -> => ?. ?? .. ..= += %= ^= ~"
    tokens = [(t, v) for t, v in PlumLexer().get_tokens(code) if not v.isspace()]
    assert tokens == [(Operator, op) for op in code.split()]


# Plumlang 2.4: raw strings, nested format widths, one-line match arms


def test_raw_string_has_no_escapes_or_interpolation():
    assert lex(r'plant p = r"^\d+{2,3} # not a comment"') == [
        (Keyword.Declaration, "plant"),
        (Name.Variable, "p"),
        (Operator, "="),
        (String.Affix, "r"),
        (String.Double, r'"^\d+{2,3} # not a comment"'),
    ]


def test_raw_string_ends_at_the_next_quote():
    assert lex(r'drop(r"C:\plum\", x)') == [
        (Name.Builtin, "drop"),
        (Punctuation, "("),
        (String.Affix, "r"),
        (String.Double, r'"C:\plum\"'),
        (Punctuation, ","),
        (Name, "x"),
        (Punctuation, ")"),
    ]


def test_raw_string_does_not_span_lines():
    assert lex('r"open\nplant x = 1')[2] == (Keyword.Declaration, "plant")


def test_raw_triple_quoted_string():
    code = 'r"""\n    {"a": "b"} \\n ""\n    """\ndrop(1)'
    tokens = lex(code)
    assert tokens[:2] == [
        (String.Affix, "r"),
        (String.Double, '"""\n    {"a": "b"} \\n ""\n    """'),
    ]
    assert tokens[2] == (Name.Builtin, "drop")


def test_r_is_only_a_prefix_at_the_start_of_a_token():
    assert lex('bar"x"') == [(Name, "bar"), (String.Double, '"x"')]
    assert lex('r + "x"')[0] == (Name, "r")


def test_format_width_from_an_expression():
    assert lex('"{x:>{w}.{p + 2}f}|{y:{w * 2}}"') == [
        (String.Double, '"'),
        (String.Interpol, "{"),
        (Name, "x"),
        (String.Interpol, ":>{"),
        (Name, "w"),
        (String.Interpol, "}.{"),
        (Name, "p"),
        (Operator, "+"),
        (Number.Integer, "2"),
        (String.Interpol, "}f}"),
        (String.Double, "|"),
        (String.Interpol, "{"),
        (Name, "y"),
        (String.Interpol, ":{"),
        (Name, "w"),
        (Operator, "*"),
        (Number.Integer, "2"),
        (String.Interpol, "}}"),
        (String.Double, '"'),
    ]


def test_format_width_with_brackets():
    tokens = lex('"{x:<{sizes[0]}} end"')
    assert (Punctuation, "[") in tokens
    assert tokens[-1] == (String.Double, ' end"')


def test_one_line_match_arms():
    assert lex('match n { 0 => "none", 1, 2 => "few", else => "many", }') == [
        (Keyword, "match"),
        (Name, "n"),
        (Punctuation, "{"),
        (Number.Integer, "0"),
        (Operator, "=>"),
        (String.Double, '"none"'),
        (Punctuation, ","),
        (Number.Integer, "1"),
        (Punctuation, ","),
        (Number.Integer, "2"),
        (Operator, "=>"),
        (String.Double, '"few"'),
        (Punctuation, ","),
        (Keyword, "else"),
        (Operator, "=>"),
        (String.Double, '"many"'),
        (Punctuation, ",}"),
    ]


# `step` after a range, and throw used as a value (plumlang 2.4)


def test_step_after_a_range():
    assert lex("for n in 99..=0 step -1 {")[6] == (Keyword, "step")
    assert (Keyword, "step") in lex("list(0..n step k * 2)")
    tokens = lex("for i in 0..10 step step {")
    assert tokens[6] == (Keyword, "step") and tokens[7] == (Name, "step")


@pytest.mark.parametrize(
    "code",
    ["plant step = 2", "for step in steps {", "drop(step - 1)", "if step and done {", "step"],
)
def test_step_elsewhere_is_a_name(code):
    assert (Keyword, "step") not in lex(code)


def test_throw_as_a_value():
    assert lex('maybe ?? throw ValueError("none")')[:3] == [
        (Name, "maybe"),
        (Operator, "??"),
        (Keyword, "throw"),
    ]


# Tuples (plumlang 2.4)


def test_tuple_items_by_number():
    assert lex("nested.0.1") == [
        (Name, "nested"),
        (Punctuation, "."),
        (Number.Integer, "0"),
        (Punctuation, "."),
        (Number.Integer, "1"),
    ]
    assert lex("pair?.1") == [(Name, "pair"), (Operator, "?."), (Number.Integer, "1")]
    assert lex("0..10") == [(Number.Integer, "0"), (Operator, ".."), (Number.Integer, "10")]
    assert lex("3.14") == [(Number.Float, "3.14")]


def test_tuple_declarations():
    assert lex("plant ((x, y), _) = p") == [
        (Keyword.Declaration, "plant"),
        (Punctuation, "(("),
        (Name.Variable, "x"),
        (Punctuation, ","),
        (Name.Variable, "y"),
        (Punctuation, "),"),
        (Name.Variable, "_"),
        (Punctuation, ")"),
        (Operator, "="),
        (Name, "p"),
    ]
    assert lex("root (LOW, HIGH) = (1, 10)")[:5] == [
        (Keyword.Declaration, "root"),
        (Punctuation, "("),
        (Name.Constant, "LOW"),
        (Punctuation, ","),
        (Name.Constant, "HIGH"),
    ]
    # The type after the brackets is highlighted as usual.
    assert lex("plant (w, h): (float, float) = (2, 3)")[4:8] == [
        (Name.Variable, "h"),
        (Punctuation, "):("),
        (Keyword.Type, "float"),
        (Punctuation, ","),
    ]


def test_tuple_types_values_and_patterns():
    kinds_ = kinds("branch divmod(a: int, b: int) -> (int, int) => (a // b, a % b)")
    assert kinds_["divmod"] is Name.Function and kinds_["int"] is Keyword.Type
    assert (Keyword.Type, "str") in lex("plant table: map[(int, int), list[(str, float?)]] = {:}")
    assert lex("for i, (name, size) in xs {")[:4] == [
        (Keyword, "for"),
        (Name, "i"),
        (Punctuation, ",("),
        (Name, "name"),
    ]
    assert lex('match p { (0, _) => "origin" }')[3:7] == [
        (Number.Integer, "0"),
        (Punctuation, ","),
        (Keyword.Pseudo, "_"),
        (Punctuation, ")"),
    ]
