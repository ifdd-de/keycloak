"""Keycloak's own account console (/realms/<realm>/account), as a fresh realm has it.

Keycloak creates these two clients with every realm. During an import it does so
before it reads the client scopes of the import file, so both stay without any
scope. Without the scope ``roles`` the tokens of the console carry no roles, and
its API answers everybody with 403 (verified with 26.8.2).

Keycloak leaves them out only if the import file names the client ``account``;
then the file has to describe both of them, with the roles.
"""
from .builtin import Builtin
from .model import Client, Grant, ProtocolMapper, Role

ACCOUNT = "account"
CONSOLE = "account-console"

#: What every user may do in the console; part of the default role.
DEFAULT_ROLES = ["view-profile", "manage-account"]


def roles() -> list[Role]:
    """The client roles of ``account``; ``${...}`` are Keycloak's own translations."""
    contains = {"manage-account": ["manage-account-links"], "manage-consent": ["view-consent"]}
    return [Role(name=name, description="${role_" + name + "}",
                 client_composites={ACCOUNT: contains[name]} if name in contains else {})
            for name in ("view-profile", "manage-account", "manage-account-links", "view-applications",
                         "view-consent", "manage-consent", "view-groups", "delete-account")]


def clients(realm: str, b: Builtin, optional_scopes: list[str]) -> list[Client]:
    home = f"/realms/{realm}/account/"

    def client(client_id: str, **settings) -> Client:
        return Client(
            client_id=client_id,
            name="${client_" + client_id + "}",
            public=True,
            standard_flow=True,
            root_url="${authBaseUrl}", base_url=home,
            redirect_uris=[home + "*"],
            full_scope_allowed=False,
            attributes={"post.logout.redirect.uris": "+", "pkce.code.challenge.method": "S256"},
            default_scopes=b.default_scopes,
            optional_scopes=optional_scopes,
            **settings,
        )

    return [
        client(ACCOUNT),
        client(CONSOLE,
               role_scope=Grant(client={ACCOUNT: ["manage-account", "view-groups"]}),
               mappers=[ProtocolMapper(name="audience resolve", mapper="oidc-audience-resolve-mapper",
                                       config={})]),
    ]
