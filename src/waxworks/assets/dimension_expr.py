"""Arithmetic over numeric asset parameters.

Expressions are the only way part sizes and centers depend on parameters.
Names must be numeric parameters. There is no function call syntax.
"""

from __future__ import annotations

import math
from collections.abc import Mapping

from waxworks.assets.compile_error import AssetCompileError


class _Token:
    __slots__ = ("kind", "value")

    def __init__(self, kind: str, value: str) -> None:
        self.kind = kind
        self.value = value


class _Lexer:
    def __init__(self, source: str) -> None:
        self._source = source
        self._i = 0
        self._n = len(source)

    def tokens(self) -> list[_Token]:
        out: list[_Token] = []
        while self._i < self._n:
            ch = self._source[self._i]
            if ch.isspace():
                self._i += 1
                continue
            if ch in "+-*/()":
                if ch == "(":
                    kind = "lparen"
                elif ch == ")":
                    kind = "rparen"
                else:
                    kind = "op"
                out.append(_Token(kind, ch))
                self._i += 1
                continue
            if ch.isdigit() or ch == ".":
                out.append(_Token("num", self._number()))
                continue
            if ch.isalpha() or ch == "_":
                out.append(_Token("name", self._name()))
                continue
            raise AssetCompileError(
                "bad_expr",
                f"unexpected character {ch!r} in {self._source!r}",
            )
        out.append(_Token("end", ""))
        return out

    def _number(self) -> str:
        start = self._i
        saw_dot = False
        while self._i < self._n:
            ch = self._source[self._i]
            if ch.isdigit():
                self._i += 1
                continue
            if ch == "." and not saw_dot:
                saw_dot = True
                self._i += 1
                continue
            break
        text = self._source[start : self._i]
        if text in {"", "."}:
            raise AssetCompileError("bad_expr", f"bad number in {self._source!r}")
        return text

    def _name(self) -> str:
        start = self._i
        self._i += 1
        while self._i < self._n and (
            self._source[self._i].isalnum() or self._source[self._i] == "_"
        ):
            self._i += 1
        return self._source[start : self._i]


class _Parser:
    def __init__(
        self,
        tokens: list[_Token],
        source: str,
        numbers: Mapping[str, float],
    ) -> None:
        self._tokens = tokens
        self._source = source
        self._numbers = numbers
        self._i = 0

    def parse(self) -> float:
        value = self._expr()
        if self._peek().kind != "end":
            raise AssetCompileError("bad_expr", f"trailing input in {self._source!r}")
        if not math.isfinite(value):
            raise AssetCompileError(
                "bad_expr", f"non-finite result from {self._source!r}"
            )
        return value

    def _expr(self) -> float:
        value = self._term()
        while self._peek().kind == "op" and self._peek().value in "+-":
            op = self._pop().value
            rhs = self._term()
            value = value + rhs if op == "+" else value - rhs
        return value

    def _term(self) -> float:
        value = self._factor()
        while self._peek().kind == "op" and self._peek().value in "*/":
            op = self._pop().value
            rhs = self._factor()
            if op == "/" and rhs == 0.0:
                raise AssetCompileError(
                    "bad_expr", f"division by zero in {self._source!r}"
                )
            value = value * rhs if op == "*" else value / rhs
        return value

    def _factor(self) -> float:
        tok = self._peek()
        if tok.kind == "op" and tok.value in "+-":
            self._pop()
            value = self._factor()
            return value if tok.value == "+" else -value
        if tok.kind == "num":
            self._pop()
            return float(tok.value)
        if tok.kind == "name":
            self._pop()
            if tok.value not in self._numbers:
                raise AssetCompileError(
                    "bad_expr",
                    f"unknown or non-numeric name {tok.value!r} in {self._source!r}",
                )
            return float(self._numbers[tok.value])
        if tok.kind == "lparen":
            self._pop()
            value = self._expr()
            if self._peek().kind != "rparen":
                raise AssetCompileError("bad_expr", f"missing ')' in {self._source!r}")
            self._pop()
            return value
        raise AssetCompileError("bad_expr", f"expected a value in {self._source!r}")

    def _peek(self) -> _Token:
        return self._tokens[self._i]

    def _pop(self) -> _Token:
        tok = self._tokens[self._i]
        self._i += 1
        return tok


def evaluate_dimension(source: str, numbers: Mapping[str, float]) -> float:
    """Evaluate a meters expression. Names must be keys of ``numbers``."""
    if not isinstance(source, str) or not source.strip():
        raise AssetCompileError("bad_expr", "empty dimension expression")
    return _Parser(_Lexer(source).tokens(), source, numbers).parse()
