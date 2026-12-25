from io import StringIO
from unittest.mock import Mock

import numpy as np
import pytest

from graith import evaluate
from graith.bundle import open_bundle


@pytest.mark.parametrize("system", ["Linux", "Darwin", "Windows"])
def test_cpu_model(monkeypatch, system):
    monkeypatch.setattr(evaluate.platform, "system", lambda: system)
    monkeypatch.setattr(evaluate.platform, "processor", lambda: "Test CPU")
    monkeypatch.setattr(evaluate.subprocess, "check_output", Mock(return_value="Test CPU\n"))
    cpuinfo = StringIO("processor : 0\nmodel name\t: Test CPU\n")
    monkeypatch.setattr(evaluate.Path, "open", Mock(return_value=cpuinfo))
    assert evaluate._cpu_model() == "Test CPU"


@pytest.mark.parametrize("system", ["Linux", "Darwin", "Windows"])
def test_cpu_falls_back_to_architecture(monkeypatch, system):
    monkeypatch.setattr(evaluate.platform, "system", lambda: system)
    monkeypatch.setattr(evaluate.platform, "processor", lambda: "")
    monkeypatch.setattr(evaluate.platform, "machine", lambda: "arm64")
    monkeypatch.setattr(evaluate.Path, "open", Mock(side_effect=OSError))
    monkeypatch.setattr(evaluate.subprocess, "check_output", Mock(side_effect=OSError))
    assert evaluate._cpu_model() == "arm64"


def test_receipt_records_only_library_identity(bundle_dir, monkeypatch):
    deps = {
        "blas": {"name": "OpenBLAS", "version": "0.3.29", "lib directory": "/build/lib"},
        "lapack": {"name": "LAPACK", "version": "3.12"},
    }
    show = Mock(return_value={"Build Dependencies": deps})
    monkeypatch.setattr(np, "show_config", show)
    record = evaluate.environment_record(open_bundle(bundle_dir))
    show.assert_called_once_with(mode="dicts")
    assert record["blas"] == {"blas": "OpenBLAS 0.3.29", "lapack": "LAPACK 3.12"}


def test_legacy_numpy_omits_blas(bundle_dir, monkeypatch):
    monkeypatch.setattr(np, "show_config", lambda: None)
    assert "blas" not in evaluate.environment_record(open_bundle(bundle_dir))
