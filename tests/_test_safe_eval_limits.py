# -*- coding: utf-8 -*-
"""safe_eval 资源上限回归（P3/F12）。

只验证“不会分配巨型对象”，不涉及表达式白名单本身。
"""
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

import safe_eval                                        # noqa: E402
from safe_eval import EvalError                         # noqa: E402

_passed = [0]
_failed = [0]


def check(name, cond, detail=""):
    if cond:
        _passed[0] += 1
        print("[OK]   " + name)
    else:
        _failed[0] += 1
        print("[FAIL] " + name + ("  -> " + detail if detail else ""))


def _rejects(expr):
    try:
        safe_eval.safe_eval_math(expr, {})
    except EvalError:
        return True
    except Exception:
        return False
    return False


def main():
    check("普通算术仍可用", safe_eval.safe_eval_math("1 + 2 * 3", {}) == 7)
    check("2 ** 1000 允许", safe_eval.safe_eval_math("2 ** 1000", {}) == 2 ** 1000)
    check("2 ** 200000 被拒绝", _rejects("2 ** 200000"))
    check("超长字符串重复被拒绝", _rejects("'a' * 1000001"))
    check("超大移位被拒绝", _rejects("1 << 100001"))
    check("除零转为 EvalError", _rejects("1 / 0"))

    print("")
    print("结果: 通过 {} / 失败 {}".format(_passed[0], _failed[0]))
    return 1 if _failed[0] else 0


if __name__ == "__main__":
    sys.exit(main())