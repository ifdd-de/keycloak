"""Everybody can open their own account: /realms/<realm>/account.

Code under test: ``clients()`` and ``roles()`` in ``realm/ifdd_realm/account.py``;
``default_role()`` in ``realm/ifdd_realm/roles.py``.

Before
    Keycloak creates the clients of its account console before it reads the client
    scopes of the import file. In a realm of this template both had no scope at all,
    not even ``roles``. The console opened, but its API answered every request with
    403, so nobody could change their password or set up a second factor there.

After
    The realm file describes the two clients as a fresh realm has them.

The first part checks the realm file. The second part starts Keycloak, signs in
and asks the API of the console. It takes about a minute, therefore it runs only
on request:

    IFDD_KEYCLOAK_LIVE=1 pytest -q tests/test_account_console.py
"""

import base64
import hashlib
import html
import json
import os
import re
import secrets
import shutil
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

import pytest

from test_template import realm_of, render

SCOPES = {"acr", "basic", "email", "profile", "roles", "web-origins"}


# --- the realm file ---------------------------------------------------------------------


@pytest.fixture
def realm(tmp_path):
    return realm_of(render(tmp_path))[1]


def client_of(realm, client_id):
    return next(c for c in realm["clients"] if c["clientId"] == client_id)


@pytest.mark.parametrize("client_id", ["account", "account-console"])
def test_the_clients_of_the_console_have_the_scopes_of_a_fresh_realm(realm, client_id):
    assert SCOPES <= set(client_of(realm, client_id)["defaultClientScopes"])


def test_the_import_file_brings_every_role_of_the_console(realm):
    """Once the file names the client ``account``, Keycloak adds none of them itself."""
    assert {role["name"] for role in realm["roles"]["client"]["account"]} == {
        "view-profile", "manage-account", "manage-account-links", "view-applications",
        "view-consent", "manage-consent", "view-groups", "delete-account",
    }


def test_every_user_may_manage_the_own_account_and_nothing_more(realm):
    default = next(r for r in realm["roles"]["realm"] if r["name"] == realm["defaultRole"]["name"])
    assert default["composites"]["client"]["account"] == ["view-profile", "manage-account"]


def test_the_console_belongs_to_its_own_realm(tmp_path):
    realm = realm_of(render(tmp_path, ifdd_oidc_realm="https://id.example.test/realms/other"))[1]
    assert client_of(realm, "account-console")["redirectUris"] == ["/realms/other/account/*"]


# --- a running Keycloak -----------------------------------------------------------------

live = pytest.mark.skipif(
    not (os.environ.get("IFDD_KEYCLOAK_LIVE") and shutil.which("docker")),
    reason="starts Keycloak; set IFDD_KEYCLOAK_LIVE=1",
)
USER, PASSWORD = "ada", "correct horse battery"


def docker(*args, **options):
    return subprocess.run(["docker", *args], check=True, capture_output=True, text=True, **options).stdout


class Browser:
    """Just enough of a browser: it keeps cookies and does not follow redirects.

    Keycloak marks its cookies as Secure. The cookie jar of Python would not send
    them over plain HTTP to localhost, which browsers do.
    """

    def __init__(self):
        self.cookies = {}

    def request(self, url, data=None, **headers):
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *args):
                return None

        if self.cookies:
            headers["Cookie"] = "; ".join(f"{name}={value}" for name, value in self.cookies.items())
        body = urllib.parse.urlencode(data).encode() if data else None
        request = urllib.request.Request(url, body, headers)
        try:
            answer = urllib.request.build_opener(NoRedirect).open(request, timeout=30)
        except urllib.error.HTTPError as error:
            answer = error
        for line in answer.headers.get_all("Set-Cookie") or []:
            name, value = line.split(";")[0].split("=", 1)
            self.cookies[name] = value
        return answer


@pytest.fixture(scope="module")
def keycloak(tmp_path_factory):
    """Keycloak with the realm of the template and one user; yields the realm's URL."""
    file, realm = realm_of(render(tmp_path_factory.mktemp("live")))
    file.chmod(0o644)
    file.parent.chmod(0o755)
    image = "quay.io/keycloak/keycloak:26.8.2"
    names = sorted(set(re.findall(r"\$\{(IFDD_KEYCLOAK_\w+)\}", file.read_text())))
    environment = [f"--env={name}={secrets.token_hex(16)}" for name in names]
    container = docker(
        "run", "--detach", "--rm", "--publish=127.0.0.1::8080", *environment,
        "--env=KC_BOOTSTRAP_ADMIN_USERNAME=admin", "--env=KC_BOOTSTRAP_ADMIN_PASSWORD=admin",
        f"--volume={file}:/opt/keycloak/data/import/{file.name}:ro",
        image, "start-dev", "--import-realm",
    ).strip()
    try:
        url = f"http://{docker('port', container, '8080').splitlines()[0]}/realms/{realm['realm']}"
        for _ in range(90):
            try:
                urllib.request.urlopen(url, timeout=5).close()
                break
            except OSError:
                time.sleep(2)
        docker("exec", "--interactive", container, "bash", "-e", input=f"""
            PATH=$PATH:/opt/keycloak/bin
            kcadm.sh config credentials --server http://localhost:8080 --realm master \\
              --user admin --password admin --config /tmp/kcadm
            kcadm.sh create users --config /tmp/kcadm -r {realm['realm']} -s username={USER} -s enabled=true \\
              -s firstName=Ada -s lastName=Example -s email=ada@example.test -s emailVerified=true
            kcadm.sh set-password --config /tmp/kcadm -r {realm['realm']} --username {USER} \\
              --new-password '{PASSWORD}'
        """)
        yield url
    finally:
        docker("rm", "--force", container)


def sign_in_to_the_console(url):
    """Authorization code flow with PKCE, like the console does it; returns the access token."""
    browser, verifier = Browser(), secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    client = {"client_id": "account-console", "redirect_uri": f"{url}/account/"}
    query = urllib.parse.urlencode({
        **client, "response_type": "code", "scope": "openid",
        "code_challenge": challenge, "code_challenge_method": "S256",
    })
    page = browser.request(f"{url}/protocol/openid-connect/auth?{query}").read().decode()
    form = html.unescape(re.search(r'<form[^>]*action="([^"]+)"', page)[1])
    answer = browser.request(form, {"username": USER, "password": PASSWORD})
    assert answer.status == 302, "the sign-in itself failed"
    code = urllib.parse.parse_qs(urllib.parse.urlsplit(answer.headers["Location"]).query)["code"][0]
    token = browser.request(f"{url}/protocol/openid-connect/token", {
        **client, "grant_type": "authorization_code", "code": code, "code_verifier": verifier,
    })
    return json.load(token)["access_token"]


@live
def test_a_user_sees_the_own_account(keycloak):
    token = sign_in_to_the_console(keycloak)

    answer = Browser().request(f"{keycloak}/account/", Accept="application/json",
                               Authorization=f"Bearer {token}")

    assert answer.status == 200, "the API of the account console refuses the user"
    assert json.load(answer)["username"] == USER


@live
def test_a_user_sees_how_to_sign_in_password_and_second_factor(keycloak):
    token = sign_in_to_the_console(keycloak)

    answer = Browser().request(f"{keycloak}/account/credentials", Accept="application/json",
                               Authorization=f"Bearer {token}")

    assert answer.status == 200
    assert "password" in {kind["type"] for kind in json.load(answer)}
