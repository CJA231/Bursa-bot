"""模块拆分、通行码比较相关的静态检查，以及 workflow 不再把输入直接插进 shell。"""
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def test_debug_workflow_uses_env_for_dispatch_inputs():
    text = _read(".github/workflows/debug_stock.yml")
    assert "SYMBOL: ${{ github.event.inputs.symbol }}" in text
    assert "DAYS_BACK: ${{ github.event.inputs.days_back }}" in text
    run_block = text.split("- name: Run debug script", 1)[1].split("run:", 1)[1]
    assert "${{ github.event.inputs.symbol }}" not in run_block
    assert "${{ github.event.inputs.days_back }}" not in run_block
    assert '"$SYMBOL"' in run_block
    assert '"$DAYS_BACK"' in run_block


def test_worker_uses_constant_time_compare_and_rate_limit():
    text = _read("worker/ai-proxy.js")
    assert "secretsEqual" in text
    assert "timingSafeEqual" in text or "SHA-256" in text
    assert "X-Pass') !== env.PASS" not in text
    assert "X-Edit-Pass') !== env.EDIT_PASS" not in text
    assert "too many requests" in text
    assert "AUTH_FAIL_LIMIT" in text


def test_company_json_placeholders_untouched():
    text = _read("data/company.json")
    assert "[COMPANY NAME] SDN. BHD." in text
    assert "[legal@yourdomain.com]" in text


def test_requirements_are_pinned():
    lines = [ln.strip() for ln in _read("requirements.txt").splitlines() if ln.strip() and not ln.startswith("#")]
    assert lines
    for ln in lines:
        assert "==" in ln, ln
        assert re.match(r"^[A-Za-z0-9_.-]+==[A-Za-z0-9_.+-]+$", ln), ln
