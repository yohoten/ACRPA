# -*- coding: utf-8 -*-
"""loop_spec — ``循环开始`` 参数的唯一解析口径（P0/F2）。

修复的问题
----------
旧实现 ``int(loop_param)`` 失败即把参数当"条件表达式"：

    ``循环开始 5.0``（Excel 数值单元格）→ ``safe_eval("5.0")`` 恒真 → 跑到硬上限 1000
    ``循环开始 5000``                  → 被硬编码的 ``while count < 1000`` 静默截断

本模块把参数明确分成三类，非法值**显式失败**，不再猜测：

    Count(n)     固定次数（接受 "5" / "5.0" / 5）
    Condition(s) 条件循环（含 ``${}``、比较运算符或逻辑运算）
    Invalid(msg) 无法识别（空值 / 负数 / 小数 / 纯文本）

固定次数不再有 1000 上限；条件循环保留安全上限，命中时由执行层判失败。
"""

import re

from argvalues import to_float

# 条件循环安全上限：命中即判定为疑似死循环（执行层记 error 并终止）
CONDITIONAL_LOOP_LIMIT = 10000

# 条件表达式特征：变量占位符 / 比较 / 逻辑运算
_CONDITION_RE = re.compile(r"\$\{|[{}]|<=|>=|==|!=|<|>|\band\b|\bor\b|\bnot\b", re.IGNORECASE)

COUNT = "count"
CONDITION = "condition"
INVALID = "invalid"

# 纯变量引用（``${times}``）—— 可能是动态次数而非布尔条件
_PURE_VAR_RE = re.compile(r"^\$\{([A-Za-z_][A-Za-z0-9_.]*)\}$")


class LoopSpec(object):
    """循环参数解析结果（不可变的小值对象）。"""

    __slots__ = ("kind", "count", "expr", "error")

    def __init__(self, kind, count=0, expr="", error=""):
        self.kind = kind
        self.count = count
        self.expr = expr
        self.error = error

    @property
    def ok(self):
        return self.kind != INVALID

    def __repr__(self):
        if self.kind == COUNT:
            return "LoopSpec(count={})".format(self.count)
        if self.kind == CONDITION:
            return "LoopSpec(condition={!r})".format(self.expr)
        return "LoopSpec(invalid={!r})".format(self.error)


def parse_loop_spec(raw):
    """``循环开始`` 参数 → :class:`LoopSpec`（绝不抛异常）。"""
    text = "" if raw is None else str(raw).strip()
    if not text:
        return LoopSpec(INVALID, error="循环参数为空（需要次数或条件表达式）")
    if _CONDITION_RE.search(text):
        return LoopSpec(CONDITION, expr=text)
    number = to_float(text, None)
    if number is None:
        return LoopSpec(INVALID, error="无法识别循环参数: {!r}（应为次数或条件表达式）".format(text))
    if number < 0:
        return LoopSpec(INVALID, error="循环次数不能为负数: {!r}".format(text))
    if not float(number).is_integer():
        return LoopSpec(INVALID, error="循环次数必须是整数: {!r}".format(text))
    return LoopSpec(COUNT, count=int(number))


def resolve_count(spec, variables):
    """纯变量引用的条件形态 → 按变量值重新解析为固定次数。

    ``循环开始 ${times}`` 在旧实现里被当成恒真条件（跑到安全上限），
    既可解释为「动态次数」也可解释为「条件为真」；这里明确：**纯变量引用**
    且值为非负整数时按次数执行，其余（``${n} < 3``）仍按条件执行。
    """
    if spec.kind != CONDITION or not isinstance(variables, dict):
        return spec
    match = _PURE_VAR_RE.match(spec.expr.strip())
    if not match:
        return spec
    value = variables.get(match.group(1))
    if value is None:
        return spec
    alt = parse_loop_spec(value)
    return alt if alt.ok else spec


__all__ = [
    "CONDITIONAL_LOOP_LIMIT", "COUNT", "CONDITION", "INVALID",
    "LoopSpec", "parse_loop_spec", "resolve_count",
]