import json

cr = env.cr  # noqa: F821


def rows(sql):
    cr.execute(sql)
    return [[str(value) for value in row] for row in cr.fetchall()]


GROUP = "{alias}.name->>'en_US'"
dump = {
    "permissions": rows(
        "SELECT p.code, p.document_model, p.action, p.scope, p.name->>'en_US', g.name->>'en_US' "
        "FROM medilab_permission p JOIN res_groups g ON g.id = p.group_id ORDER BY p.code"
    ),
    "accesses": rows(
        "SELECT a.name, m.model, g.name->>'en_US', a.operation, a.domain, a.active "
        "FROM ir_access a JOIN ir_model m ON m.id = a.model_id LEFT JOIN res_groups g ON g.id = a.group_id "
        "ORDER BY a.name, m.model, a.operation, g.name->>'en_US', a.domain"
    ),
    "groups": rows("SELECT name->>'en_US' FROM res_groups ORDER BY 1"),
    "xmlids": rows(
        "SELECT d.module, d.name, d.model, d.noupdate, "
        "COALESCE(g.name->>'en_US', a.name, p.code, r.code) "
        "FROM ir_model_data d "
        "LEFT JOIN res_groups g ON d.model = 'res.groups' AND g.id = d.res_id "
        "LEFT JOIN ir_access a ON d.model = 'ir.access' AND a.id = d.res_id "
        "LEFT JOIN medilab_permission p ON d.model = 'medilab.permission' AND p.id = d.res_id "
        "LEFT JOIN medilab_role r ON d.model = 'medilab.role' AND r.id = d.res_id "
        "WHERE d.model IN ('res.groups', 'ir.access', 'medilab.permission', 'medilab.role') "
        "ORDER BY d.module, d.name"
    ),
    "implied": rows(
        "SELECT g.name->>'en_US', h.name->>'en_US' FROM res_groups_implied_rel r "
        "JOIN res_groups g ON g.id = r.gid JOIN res_groups h ON h.id = r.hid ORDER BY 1, 2"
    ),
    "role_permissions": rows(
        "SELECT r.code, p.code FROM medilab_role_permission_rel x JOIN medilab_role r ON r.id = x.role_id "
        "JOIN medilab_permission p ON p.id = x.permission_id ORDER BY 1, 2"
    ),
    "user_groups": rows(
        "SELECT u.login, g.name->>'en_US' FROM res_groups_users_rel x JOIN res_users u ON u.id = x.uid "
        "JOIN res_groups g ON g.id = x.gid ORDER BY 1, 2"
    ),
    "audit_entries": rows(
        "SELECT count(*) FROM information_schema.tables WHERE table_name = 'medilab_audit_entry'"
    ),
}
with open("/output/state.json", "w", encoding="utf-8") as stream:
    json.dump(dump, stream, indent=1)
print({key: len(value) for key, value in dump.items()})
