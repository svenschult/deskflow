"""Erstellt ein Übertragungspaket aus ausdrücklich zugelassenen Serverdateien."""

import gzip
import hashlib
import io
import subprocess
import tarfile
from pathlib import Path
from tempfile import NamedTemporaryFile

root = Path(__file__).resolve().parents[1]
output = root / "local" / "deskflow.tar.gz"
patterns = [
    "src/deskflow/server/*.py",
    "src/deskflow/permissions.py",
    "src/deskflow/__init__.py",
    "server_migrations/*.py",
    "alembic.ini",
    "pyproject.toml",
]
patterns.extend(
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


def sources() -> dict[str, bytes]:
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z", "--error-unmatch", "--", *patterns], cwd=root
    )
    files = {}
    for name in tracked.decode().removesuffix("\0").split("\0"):
        source = root / name
        if (
            name in files
            or "\\" in name
            or not source.is_relative_to(root)
            or source.resolve() != source
            or source.is_symlink()
            or not source.is_file()
        ):
            raise ValueError(name)
        files[name] = source.read_text(encoding="utf-8").encode()
    return files


def package() -> str:
    files = sources()
    output.parent.mkdir(exist_ok=True)
    if output.parent.resolve() != output.parent or output.is_symlink():
        raise ValueError("Ungültiger Archivpfad")
    with NamedTemporaryFile(dir=output.parent, delete_on_close=False) as temp:
        with tarfile.open(fileobj=temp, mode="w:gz") as archive:
            for name, data in files.items():
                info = tarfile.TarInfo(name)
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
        temp.close()
        path = Path(temp.name)
        result = path.read_bytes()
        with tarfile.open(
            fileobj=io.BytesIO(gzip.decompress(result)), mode="r:"
        ) as archive:
            if archive.getnames() != list(files):
                raise ValueError("Abweichende Archivliste")
            for member in archive:
                if (
                    not member.isfile()
                    or archive.extractfile(member).read() != files[member.name]
                ):
                    raise ValueError("Abweichender Archivinhalt")
        digest = hashlib.sha256(result).hexdigest()
        path.replace(output)
        return digest


if __name__ == "__main__":
    print(package())
