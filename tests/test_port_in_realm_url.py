"""A realm URL with a port, e.g. https://id.dev.example.test:2443/realms/ifdd.

Code under test: ``KC_HOSTNAME`` in ``docker-compose-production.yml``; ``.env`` in
``dotenv.dist``.

Before
    The hook accepted a port in ``ifdd_oidc_realm``, but the port went into the
    router rule of Traefik as well: ``Host(`id.dev.example.test:2443`)``. Traefik
    compares the host without its port, so the rule matched no request and Keycloak
    could not be reached.

After
    The port belongs to the public URL (``KC_HOSTNAME``) and not to the rule. An
    instance without a port gets the same ``.env`` as before.
"""

import json
import subprocess

import pytest

from test_template import COMPOSE, render

WITHOUT_PORT = "id.dev.example.test"
WITH_PORT = "id.dev.example.test:2443"


@pytest.fixture
def instance(tmp_path):
    return lambda host: render(tmp_path, ifdd_oidc_realm=f"https://{host}/realms/ifdd")


def keycloak_service(instance):
    """The service as compose sees it, with every variable of ``.env`` filled in."""
    result = subprocess.run(f"{COMPOSE} -f docker-compose-production.yml config --format json",
                            shell=True, cwd=instance, check=True, capture_output=True, text=True)
    return json.loads(result.stdout)["services"]["keycloak"]


def variables(instance):
    lines = (instance / ".env").read_text().splitlines()
    return dict(line.split("=", 1) for line in lines if "=" in line and not line.startswith("#"))


compose_needed = pytest.mark.skipif(not COMPOSE, reason="docker compose not available")


@compose_needed
@pytest.mark.parametrize("host", [WITHOUT_PORT, WITH_PORT])
def test_the_router_rule_names_the_host_without_its_port(instance, host):
    labels = keycloak_service(instance(host))["labels"]
    rules = [value for name, value in labels.items() if name.endswith(".rule")]
    assert rules == [f"Host(`{WITHOUT_PORT}`)"]


@compose_needed
@pytest.mark.parametrize("host", [WITHOUT_PORT, WITH_PORT])
def test_the_public_url_keeps_its_port(instance, host):
    """Every token names this URL as its issuer; the services compare it literally."""
    environment = keycloak_service(instance(host))["environment"]
    assert environment["KC_HOSTNAME"] == f"https://{host}"


def test_the_host_of_the_rule_is_a_variable_of_its_own(instance):
    env = variables(instance(WITH_PORT))
    assert env["IFDD_KEYCLOAK_HOST"] == WITH_PORT
    assert env["IFDD_KEYCLOAK_ROUTER_HOST"] == WITHOUT_PORT


def test_without_a_port_there_is_no_new_variable(instance):
    env = variables(instance(WITHOUT_PORT))
    assert env["IFDD_KEYCLOAK_HOST"] == WITHOUT_PORT
    assert "IFDD_KEYCLOAK_ROUTER_HOST" not in env
