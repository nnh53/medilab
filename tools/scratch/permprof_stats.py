import pstats

stats = pstats.Stats("/output/install.prof")
stats.sort_stats("cumulative")
stats.print_stats(
    r"permission\.py|role\.py|ir_access|res_groups\.py|invalidate_ormcache|_update_xmlids|_tag_record|audit|lock_mixin",
    50,
)
stats.print_callees(r"permission\.py.*\(create\)")
stats.print_callees(r"role\.py.*\((write|_sync_groups)\)")
