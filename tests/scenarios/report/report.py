def export_ids(rows, category, page):
    ids = [row_id for row_id, group in rows if group == category]
    return ids[page * 2:page * 2 + 2]
