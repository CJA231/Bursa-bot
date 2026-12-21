"""测试共用：合成日线、JS 公式引擎对照。"""
import json
import math
import os
import subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
JS_ENGINE = os.path.join(os.path.dirname(__file__), "js", "load_engine.js")


def synth_bars(n=90, seed=7):
    """确定性的合成日线，价格在 1~3 之间走动，偶尔放量。"""
    bars = []
    px = 1.25
    state = seed
    for i in range(n):
        state = (1103515245 * state + 12345) & 0x7FFFFFFF
        shock = ((state % 2001) - 1000) / 100000.0
        o = round(px, 3)
        c = round(max(0.2, px * (1 + shock) + 0.002), 3)
        h = round(max(o, c) + 0.01 + (state % 7) / 1000.0, 3)
        lo = round(min(o, c) - 0.01 - (state % 5) / 1000.0, 3)
        vol = 800_000 + (state % 50) * 20_000
        if i % 11 == 0:
            vol *= 3
        bars.append({"open": o, "high": h, "low": lo, "close": c, "volume": int(vol)})
        px = c
    return bars


def js_eval(bars, formulas):
    proc = subprocess.run(
        ["node", JS_ENGINE],
        input=json.dumps({"bars": bars, "formulas": formulas}),
        text=True,
        capture_output=True,
        cwd=ROOT,
        check=False,
    )
    if proc.returncode:
        raise AssertionError(f"JS engine failed ({proc.returncode}): {proc.stderr or proc.stdout}")
    return json.loads(proc.stdout)


def values_close(a, b, rel=1e-9, abs_tol=1e-8):
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, float) and math.isnan(a):
        return b is None or (isinstance(b, float) and math.isnan(b))
    if isinstance(b, float) and math.isnan(b):
        return a is None or (isinstance(a, float) and math.isnan(a))
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(values_close(x, y, rel, abs_tol) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b)) <= max(abs_tol, rel * max(1.0, abs(float(a)), abs(float(b))))
    return a == b
