"""Коди завершення CLI та захист вхідних даних."""

import os
import subprocess
import sys
import tomllib
from importlib.metadata import version

import pytest

from kzp_lab06.cli import main

from conftest import ROOT
from test_reporting import EXPECTED


def test_cli_success(tmp_path):
    source = ROOT / "data" / "lab06.csv"
    before = source.read_bytes()
    output = tmp_path / "звіт.txt"
    assert main([str(source), str(output)]) == 0
    assert output.read_bytes() == EXPECTED.encode("utf-8")
    assert source.read_bytes() == before


def test_cli_invalid_data_keeps_existing_output(tmp_path, capsys):
    source = tmp_path / "bad.csv"
    source.write_text("bad,header\n", encoding="utf-8")
    output = tmp_path / "report.txt"
    output.write_text("previous", encoding="utf-8")
    assert main([str(source), str(output)]) == 2
    assert "Рядок 1" in capsys.readouterr().err
    assert output.read_text(encoding="utf-8") == "previous"


@pytest.mark.parametrize("alias", ["same", "relative", "hardlink", "symlink"])
def test_cli_refuses_input_alias(tmp_path, capsys, alias):
    source = tmp_path / "input.csv"
    before = (ROOT / "data" / "lab06.csv").read_bytes()
    source.write_bytes(before)
    output = source
    if alias == "relative":
        output = source.parent / "." / source.name
    elif alias in ("hardlink", "symlink"):
        output = tmp_path / "alias.csv"
        try:
            if alias == "hardlink":
                os.link(source, output)
            else:
                output.symlink_to(source)
        except OSError as error:
            pytest.skip(f"Файлова система не дозволяє {alias}: {error}")
    assert main([str(source), str(output)]) == 2
    assert "різними файлами" in capsys.readouterr().err
    assert source.read_bytes() == before


@pytest.mark.parametrize("threshold", ["-1", "nan", "inf", "bad"])
def test_cli_invalid_threshold(tmp_path, capsys, threshold):
    arguments = [
        str(ROOT / "data" / "lab06.csv"),
        str(tmp_path / "out.txt"),
        f"--threshold={threshold}",
    ]
    if threshold == "bad":
        with pytest.raises(SystemExit) as caught:
            main(arguments)
        assert caught.value.code == 2
    else:
        assert main(arguments) == 2
    assert capsys.readouterr().err
    assert not (tmp_path / "out.txt").exists()


def test_version_matches_pyproject(capsys):
    metadata = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    with pytest.raises(SystemExit) as caught:
        main(["--version"])
    assert caught.value.code == 0
    assert capsys.readouterr().out == f"kzp-lab06 {metadata['project']['version']}\n"
    assert version("kzp-autoparts") == metadata["project"]["version"]


@pytest.mark.parametrize("case", ["success", "missing", "bad_csv", "write_error"])
def test_real_module_exit_codes(tmp_path, case):
    source = ROOT / "data" / "lab06.csv"
    output = tmp_path / "summary.txt"
    if case == "missing":
        source = tmp_path / "absent.csv"
    elif case == "bad_csv":
        source = tmp_path / "bad.csv"
        source.write_text("bad\n", encoding="utf-8")
    elif case == "write_error":
        output = tmp_path
    result = subprocess.run(
        [sys.executable, "-m", "kzp_lab06.cli", str(source), str(output)],
        capture_output=True,
        encoding="utf-8",
        cwd=tmp_path,
        check=False,
    )
    assert result.returncode == (0 if case == "success" else 2)
    assert "Traceback" not in result.stderr
    if case == "success":
        assert output.read_bytes() == EXPECTED.encode("utf-8")
    else:
        assert "Помилка:" in result.stderr
