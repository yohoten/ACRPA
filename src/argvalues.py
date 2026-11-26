# -*- coding: utf-8 -*-
"""argvalues — 脚本参数的类型安全取值（P0/F1）。

背景
----
``script_io._norm_arg`` 把 Excel/JSON 里的参数统一归一成字符串：
Excel 数值单元格 ``500`` 读出来是 ``"500.0"``。而各 handler 过去用
``int(row[i].value)`` / ``isinstance(x, int)`` 解析，于是：

    · ``坐标, 500.0, 300.0``  → ``ValueError: invalid literal for int()``
    · ``滚轮, -3.0``          → ``isinstance(..., int)`` 为假 → 回退 -300（100 倍）
    · ``按键, a, 3.0``        → ``_safe_get(..., int)`` 回退 1（静默少按）

本模块提供**唯一**的宽松数值解析口径：接受 int/float/数字字符串
（含 ``"5.0"`` / ``" 5 "`` / ``"+5"`` / ``"1e3"``），拒绝 NaN/Inf/非数字。
纯标准库、无 state/tkinter 依赖，可被 engine / commands / 测试直接导入。
"""

import math
import re

# 布尔真值词（与 commands._TRUE_WORDS / engine._yes 保持同一套中文习惯）
_TRUE_WORDS = ("是", "1", "true", "yes", "y", "on", "开", "√")
_FALSE_WORDS = ("否", "0", "false", "no", "n", "off", "关", "×")

# 设置变量用的"标量"识别：只接受**没有前导零**的整数与常规小数。
# 前导零（"001"）、超长数字（手机号/身份证/订单号）一律保留字符串语义。
_INT_LITERAL_RE = re.compile(r"^[+-]?(?:0|[1-9]\d{0,8})$")
_FLOAT_LITERAL_RE = re.compile(r"^[+-]?(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?$")


def to_text(value):
    """任意值 → 文本（None → 空串）。"""
    if value is None:
        return ""
    return value if isinstance(value, str) else str(value)


def to_float(value, default=None):
    """宽松解析 float；无法解析/非有限值 → default。

    ``to_float("5.0") == 5.0`` / ``to_float(" 5 ") == 5.0`` /
    ``to_float(True) == 1.0`` / ``to_float("abc", 2.0) == 2.0``。
    """
    if value is None:
        return default
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    if isinstance(value, (int, float)):
        try:
            result = float(value)
        except (TypeError, ValueError, OverflowError):
            return default
        return result if math.isfinite(result) else default
    text = str(value).strip()
    if not text:
        return default
    try:
        result = float(text)
    except (TypeError, ValueError, OverflowError):
        return default
    return result if math.isfinite(result) else default


def to_int(value, default=None):
    """宽松解析 int；非整数（如 ``"5.5"``）→ default，不静默截断。

    ``to_int("500.0") == 500`` / ``to_int(3.0) == 3`` / ``to_int("3.5") is None``。
    """
    number = to_float(value, None)
    if number is None:
        return default
    if not float(number).is_integer():
        return default
    try:
        return int(number)
    except (TypeError, ValueError, OverflowError):
        return default


def to_bool(value, default=False):
    """宽松解析布尔；无法识别 → default（保持各命令既有的失败开放语义）。"""
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    text = str(value).strip().lower()
    if not text:
        return default
    if text in _TRUE_WORDS:
        return True
    if text in _FALSE_WORDS:
        return False
    return default


def coerce_scalar(value):
    """``设置变量`` / ``工作流变量`` 的值归一。

    - 非字符串原样返回（程序生成的脚本可保留真正数值）；
    - ``"001"``、11 位以上数字（手机号/证件号）、``"1,000"`` 保留字符串；
    - ``"5"`` / ``"-3"`` → int，``"5.5"`` → float；
    - 其余（含空串、布尔词、路径）原样保留。
    """
    if not isinstance(value, str):
        return value
    text = value.strip()
    if not text or text != value:
        # 允许 " 5 " → 5，但纯空白/含首尾空白的标识符保持原样更安全
        if not text:
            return value
    # 数值优先：旧引擎会把 "1"/"0" 也转成 int，且 true/是 等词不匹配数值正则。
    if _INT_LITERAL_RE.match(text):
        try:
            number = int(text)
        except ValueError:
            return value
        if -2 ** 31 <= number < 2 ** 31:
            return number
        return value
    if _FLOAT_LITERAL_RE.match(text):
        try:
            return float(text)
        except ValueError:
            return value
    return value


__all__ = ["to_text", "to_float", "to_int", "to_bool", "coerce_scalar"]