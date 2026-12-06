import db


def add_reference(
    citation_key,
    cite_type,
    title,
    year,
    author,
    publisher=None,
    journal=None,
    volume=None,
    number=None,
):
    author_id = add_or_get_author(author)
    if cite_type == "book":
        sql = """
            INSERT INTO all_references
            (citation_key, cite_type, title, year, publisher)
            VALUES (?, ?, ?, ?, ?)
        """
        db.execute(sql, [citation_key, cite_type, title, year, publisher])
    else:
        sql = """
            INSERT INTO all_references
            (citation_key, cite_type, title, year, journal, volume, number)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        db.execute(sql, [citation_key, cite_type, title, year, journal, volume, number])

    reference_id = db.last_insert_id()
    sql = """
        INSERT INTO reference_authors
        (reference_id, author_id, position)
        VALUES (?, ?, 1)
    """
    db.execute(sql, [reference_id, author_id])
    return reference_id


def add_or_get_author(name):
    sql = "SELECT id FROM authors WHERE name = ?"
    rows = db.query(sql, [name])
    if not rows:  # check if author doesn't exist yet
        sql = "INSERT INTO authors (name) VALUES (?)"
        db.execute(sql, [name])
        author_id = db.last_insert_id()
    else:
        author_id = rows[0]["id"]

    return author_id


def get_all_references(order_by="year"):
    order = "a.name ASC" if order_by == "author" else "r.year DESC"

    sql = f"""
        SELECT r.*, a.name AS author
        FROM all_references r
        LEFT JOIN reference_authors ra
            ON r.id = ra.reference_id AND ra.position = 1
        LEFT JOIN authors a
            ON ra.author_id = a.id
        WHERE r.status = 1
        ORDER BY {order}
    """
    return db.query(sql)


def search_references(title="", year_from=None, year_to=None):
    conditions = ["r.status = 1", "r.title LIKE ?"]
    params = [f"%{title}%"]
    if year_from is not None:
        conditions.append("r.year >= ?")
        params.append(year_from)
    if year_to is not None:
        conditions.append("r.year <= ?")
        params.append(year_to)

    sql = f"""
        SELECT r.*, a.name AS author
        FROM all_references r
        LEFT JOIN reference_authors ra
            ON r.id = ra.reference_id AND ra.position = 1
        LEFT JOIN authors a
            ON ra.author_id = a.id
        WHERE {" AND ".join(conditions)}
        ORDER BY r.year DESC
    """
    return db.query(sql, params)


def get_oldest_and_smallest_year():
    row = db.query(
        "SELECT MIN(year) AS oldest, MAX(year) AS newest FROM all_references WHERE status = 1"
    )[0]
    if row["oldest"] is None:
        return None
    return row["oldest"], row["newest"]


# call get_all_references() for year order
# call get_all_references("author") for autho order


def get_a_reference(reference_id):
    sql = """
            SELECT r.*, a.name AS author
            FROM all_references r
            LEFT JOIN reference_authors ra
                ON r.id = ra.reference_id AND ra.position = 1
            LEFT JOIN authors a
                ON ra.author_id = a.id
            WHERE r.id = ? AND r.status = 1
        """

    rows = db.query(sql, [reference_id])
    return rows[0] if rows else None


def update_a_reference(
    reference_id,
    citation_key,
    cite_type,
    title,
    year,
    author,
    publisher=None,
    journal=None,
    volume=None,
    number=None,
):
    if get_a_reference(reference_id) is None:
        return False

    author_id = add_or_get_author(author)

    if cite_type == "book":
        sql = """
            UPDATE all_references
            SET citation_key = ?, cite_type = ?, title = ?, year = ?, publisher = ?
            WHERE id = ? AND status = 1
        """
        db.execute(sql, [citation_key, cite_type, title, year, publisher, reference_id])
    else:
        sql = """
            UPDATE all_references
            SET citation_key = ?, cite_type = ?, title = ?, year = ?, journal = ?, volume = ?, number = ?
            WHERE id = ? AND status = 1
        """
        db.execute(
            sql,
            [
                citation_key,
                cite_type,
                title,
                year,
                journal,
                volume,
                number,
                reference_id,
            ],
        )

    author_link = db.query(
        "SELECT 1 FROM reference_authors WHERE reference_id = ? AND position = 1",
        [reference_id],
    )
    if author_link:
        sql = """
            UPDATE reference_authors
            SET author_id = ?
            WHERE reference_id = ? AND position = 1
        """
        db.execute(sql, [author_id, reference_id])
    else:
        sql = """
            INSERT INTO reference_authors (reference_id, author_id, position)
            VALUES (?, ?, 1)
        """
        db.execute(sql, [reference_id, author_id])

    return reference_id


def delete_reference(reference_id):
    # Author connected to the reference
    sql = """
        SELECT author_id
        FROM reference_authors
        WHERE reference_id = ?
        """
    rows = db.query(sql, [reference_id])

    sql = "DELETE FROM all_references WHERE id = ?"
    db.execute(sql, [reference_id])

    # Delete only authors that aren't connected to any references
    for row in rows:
        sql = """
            DELETE FROM authors
            WHERE id = ?
            AND id NOT IN (
                SELECT author_id FROM reference_authors
            )
        """
        db.execute(sql, [row["author_id"]])
