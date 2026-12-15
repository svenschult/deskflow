"""Erstellt ein Übertragungspaket aus ausdrücklich zugelassenen Serverdateien."""

import hashlib
import io
import subprocess
import tarfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
output = root / "local" / "deskflow.tar.gz"
files = subprocess.check_output(
    [
        "git",
        "ls-files",
        "src/deskflow/server/*.py",
        "src/deskflow/permissions.py",
        "src/deskflow/__init__.py",
        "server_migrations/*.py",
        "alembic.ini",
        "pyproject.toml",
    ],
    cwd=root,
    text=True,
).splitlines()
files.extend(
    "deployment/" + name
    for name in (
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
    )
)
output.parent.mkdir(exist_ok=True)
with tarfile.open(output, "w:gz") as archive:
    for name in files:
        source = root / name
        if source.is_symlink() or not source.resolve().is_relative_to(root):
            raise ValueError(name)
        data = source.read_text(encoding="utf-8").encode()
        info = tarfile.TarInfo(name)
        info.size = len(data)
        archive.addfile(info, io.BytesIO(data))
print(hashlib.sha256(output.read_bytes()).hexdigest())
