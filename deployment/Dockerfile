FROM python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/srv/src
COPY pyproject.toml .
RUN python -c "import tomllib,subprocess; subprocess.check_call(['pip','install','--no-cache-dir',*tomllib.load(open('pyproject.toml','rb'))['project']['optional-dependencies']['server']])" && pip check
COPY src/deskflow/__init__.py src/deskflow/permissions.py src/deskflow/
COPY src/deskflow/server/ src/deskflow/server/
COPY alembic.ini deployment/run.py ./
COPY server_migrations/ server_migrations/
USER 10001:10001
ENTRYPOINT ["python","run.py"]
CMD ["serve"]
