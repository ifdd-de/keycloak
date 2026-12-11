"""Groups. People get their rights by membership, assigned in the admin console."""
from . import roles
from .model import Group
from .values import Values

# Group of a context pattern: ifdd_ctx_<pattern>. `ifdd-meta keycloak
# add-context-group` (repository ifdd-de/meta) uses the same prefix.
CONTEXT_GROUP_PREFIX = "ifdd_ctx_"


def groups(v: Values) -> list[Group]:
    g = v.groups
    return [
        Group(name=g.nodes_readers, grant=roles.read(v)),
        Group(name=g.nodes_writers, grant=roles.write(v)),
        Group(name=g.nodes_privileged, grant=roles.privileged(v)),
        Group(name=g.wf_admins),           # admitted to ifdd-wf by oauth2-proxy (claim groups)
        # every domain context; together with a node group (read or write)
        Group(name=CONTEXT_GROUP_PREFIX + v.roles.context_root, grant=roles.context_root(v)),
    ] + [
        # admitted to ifdd-lab and its admin page by the hub (claim groups)
        Group(name=name) for name in (g.lab_users, g.lab_admins) if name and v.lab_client
    ]
