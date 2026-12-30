"""The realm knows the roles for erasing documents and for reading names.

Code under test: ``client_roles()`` in ``realm/ifdd_realm/roles.py``.

Before
    ifdd-be checks two further roles: one for ``DELETE /{segment}/{id}/versions``
    (erase a document with its history) and one for ``POST /names`` (names for the
    UI of another backend). The realm did not have them. Whoever needed one had to
    create it by hand, under exactly the right name.

After
    Both exist as client roles of the backend client and can be assigned. Nobody
    has them by default: an update gives no user a right it did not have.
"""

import json
import re

import pytest
from cookiecutter.exceptions import FailedHookException

from test_template import build, realm_of, render

ERASE, NAMES = "ifdd_nodes_erase", "ifdd_names_ro"


@pytest.fixture
def realm(tmp_path):
    return realm_of(render(tmp_path))[1]


def backend_roles(realm):
    return {role["name"] for role in realm["roles"]["client"]["ifdd"]}


def test_both_roles_exist_at_the_backend_client(realm):
    assert {ERASE, NAMES} <= backend_roles(realm)


def test_nobody_gets_one_of_them_by_default(realm):
    """No group, no service account, not the default role, no scope mapping."""
    granting = {name: realm[name] for name in ("groups", "users", "scopeMappings", "clientScopeMappings")}
    granting["composite roles"] = [role["composites"] for role in realm["roles"]["realm"] if role["composite"]]

    for role in (ERASE, NAMES):
        assert f'"{role}"' not in json.dumps(granting)


def test_the_names_follow_the_variables_that_ifdd_be_reads(tmp_path):
    realm = realm_of(render(tmp_path, ifdd_be_role_nodes_erase="x_erase",
                            ifdd_be_role_names_read="x_names"))[1]
    assert {"x_erase", "x_names"} <= backend_roles(realm)
    assert {ERASE, NAMES}.isdisjoint(backend_roles(realm))


def test_a_name_that_another_role_has_already_is_refused(tmp_path):
    """Otherwise everybody who may write could erase as well."""
    with pytest.raises(FailedHookException):
        render(tmp_path, ifdd_be_role_nodes_erase="ifdd_nodes_rw")


def test_a_values_file_from_before_still_works(tmp_path):
    instance = render(tmp_path)
    values = instance / "realm" / "values.toml"
    values.write_text(re.sub(r"(?m)^(nodes_erase|names_read) = .*\n", "", values.read_text()))

    assert build(instance).returncode == 0
    assert {ERASE, NAMES}.isdisjoint(backend_roles(realm_of(instance)[1]))
