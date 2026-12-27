"""Übertragungspaket mit einem rein synthetischen Git-Index prüfen."""

import hashlib
import runpy
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest


@pytest.fixture
def project(tmp_path):
    script = tmp_path / "deployment/package.py"
    script.parent.mkdir()
    shutil.copyfile(Path(__file__).parents[1] / "deployment/package.py", script)
    names = [
        "src/deskflow/server/api.py",
        "src/deskflow/permissions.py",
        "src/deskflow/__init__.py",
        "server_migrations/env.py",
        "server_migrations/versions/0001_test.py",
        "alembic.ini",
        "pyproject.toml",
    ]
    names.extend(
        "deployment/" + name
        for name in [
            "Dockerfile",
            "Dockerfile.dockerignore",
            "compose.yaml",
            "test.yaml",
            "run.py",
            "init.sh",
            "install.sh",
            "context.sh",
            "nginx.conf",
            "pg_hba.conf",
            "status.sh",
            "backup.sh",
            "restore.sh",
        ]
    )
    for name in [*names, "private.txt", "src/deskflow/server/private.py"]:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"Test\r\n")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(
        ["git", "add", "--", *names, "private.txt"], cwd=tmp_path, check=True
    )
    return script, tmp_path / "local/deskflow.tar.gz", names


def build(script):
    return subprocess.run(
        [sys.executable, "-I", str(script)],
        cwd=script.parent,
        check=True,
        capture_output=True,
        text=True,
    )


def test_package(project):
    script, output, names = project
    output.parent.mkdir()
    output.write_bytes(b"Alt")
    result = build(script)
    assert result.stdout == hashlib.sha256(output.read_bytes()).hexdigest() + "\n"
    with tarfile.open(output) as archive:
        assert sorted(archive.getnames()) == sorted(names)
        assert all(
            m.isfile() and archive.extractfile(m).read() == b"Test\n" for m in archive
        )


@pytest.mark.parametrize(
    "failure", ["missing", "link", "untracked", "write", "corrupt", "replace"]
)
def test_package_preserves_previous(project, tmp_path, failure, monkeypatch, capsys):
    script, output, _ = project
    build(script)
    previous = output.read_bytes()
    last = tmp_path / "deployment/restore.sh"
    last.write_bytes(b"Neu")
    if failure in ("missing", "link"):
        last.unlink()
        if failure == "link":
            try:
                last.symlink_to(tmp_path / "private.txt")
            except OSError:
                if sys.platform == "win32":
                    pytest.skip("Keine Berechtigung für symbolische Links")
                raise
    elif failure == "untracked":
        subprocess.run(
            ["git", "update-index", "--force-remove", "--", "deployment/restore.sh"],
            cwd=tmp_path,
            check=True,
        )
    elif failure == "replace":

        def reject(path, target):
            assert path.parent == output.parent and target == output
            raise PermissionError("Ziel gesperrt")

        monkeypatch.setattr(Path, "replace", reject)
    else:
        original = tarfile.TarFile.addfile

        def addfile(archive, info, fileobj=None):
            if info.name == "deployment/restore.sh":
                if failure == "write":
                    raise OSError("Simulierter Schreibfehler")
                return
            original(archive, info, fileobj)

        monkeypatch.setattr(tarfile.TarFile, "addfile", addfile)
    with pytest.raises((OSError, ValueError, subprocess.CalledProcessError)):
        runpy.run_path(str(script), run_name="__main__")
    assert not capsys.readouterr().out
    assert output.read_bytes() == previous
    assert list(output.parent.iterdir()) == [output]

    output.unlink()
    with pytest.raises((OSError, ValueError, subprocess.CalledProcessError)):
        runpy.run_path(str(script), run_name="__main__")
    assert not capsys.readouterr().out
    assert not list(output.parent.iterdir())
