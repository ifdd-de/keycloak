"""The backup service waits for the database before its first dump.

Code under test: ``backup`` in ``docker-compose-production.yml``.

Before
    ``depends_on`` holds for ``docker compose up`` only. After a restart of the host
    Docker starts all containers at once. The dump on start then met a database that
    was not ready yet, failed, and the service stayed unhealthy until the next
    scheduled run, by default until the next day.

After
    The service asks ``pg_isready`` until the database answers and then runs the
    start script of the image as before.
"""

import os
import subprocess

import pytest
import yaml

from test_template import render


@pytest.fixture
def backup(tmp_path):
    instance = render(tmp_path)
    compose = yaml.safe_load((instance / "docker-compose-production.yml").read_text())
    return compose["services"]["backup"]


def run_start_command(backup, directory, refusals):
    """Run the command of the service with stand-ins for ``pg_isready`` and ``/init.sh``.

    The database refuses ``refusals`` times before it is ready. Returns the lines
    both stand-ins have written, in their order.
    """
    log = directory / "log"
    scripts = {
        "pg_isready": f'echo "asked $*" >> {log}\ntest "$(grep -c asked {log})" -gt {refusals}\n',
        "init.sh": f"echo backup >> {log}\n",
        "sleep": "exit 0\n",                                # the test does not wait
    }
    for name, text in scripts.items():
        (directory / name).write_text("#!/bin/sh\n" + text)
        (directory / name).chmod(0o755)

    command = [part.replace("/init.sh", str(directory / "init.sh")) for part in backup["command"]]
    environment = {**os.environ, "PATH": f"{directory}:{os.environ['PATH']}"}
    subprocess.run(command, check=True, env=environment, timeout=20)
    return log.read_text().splitlines()


@pytest.mark.parametrize("refusals", [0, 3], ids=["database is ready", "database still starts"])
def test_the_backup_runs_only_when_the_database_answers(backup, tmp_path, refusals):
    *questions, last = run_start_command(backup, tmp_path, refusals)

    assert last == "backup"
    assert len(questions) == refusals + 1


def test_it_asks_the_database_that_it_saves(backup, tmp_path):
    question = run_start_command(backup, tmp_path, 0)[0]

    settings = backup["environment"]
    for option, name in (("-h", "POSTGRES_HOST"), ("-U", "POSTGRES_USER"), ("-d", "POSTGRES_DB")):
        assert f"{option} {settings[name]}" in question
