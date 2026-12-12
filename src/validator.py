# import sqlglot
# from sqlglot import exp

# ALLOWED_TABLES = {
#     "orders", "order_items", "order_payments", "order_reviews",
#     "products", "sellers", "customers", "category_translation",
# }

# # Never allowed in raw output (aggregates like COUNT(DISTINCT ...) are fine)
# SENSITIVE_COLUMNS = {
#     "customer_id", "customer_unique_id", "customer_zip_code_prefix",
#     "seller_zip_code_prefix", "review_comment_title", "review_comment_message",
# }

# MAX_ROWS = 1000


# class Blocked(Exception):
#     """Raised when a query fails validation. The message is safe to show the user."""


# def _in_aggregate(node) -> bool:
#     return node.find_ancestor(exp.AggFunc) is not None


# def validate_sql(sql: str) -> str:
#     """Return a safe, LIMIT-capped version of the SQL, or raise Blocked."""
#     # 1. Must parse, and must be exactly one statement
#     try:
#         statements = sqlglot.parse(sql, read="duckdb")
#     except Exception:
#         raise Blocked("Blocked: the model did not return valid SQL.")
#     statements = [s for s in statements if s is not None]
#     if len(statements) != 1:
#         raise Blocked("Blocked: exactly one SQL statement is allowed.")
#     tree = statements[0]

#     # 2. Only read queries
#     if not isinstance(tree, (exp.Select, exp.Union)):
#         raise Blocked("Blocked: only read-only SELECT queries are allowed.")
#     forbidden = (exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create,
#                  exp.Alter, exp.Command, exp.Copy, exp.Pragma, exp.Set)
#     if any(tree.find(f) for f in forbidden):
#         raise Blocked("Blocked: only read-only SELECT queries are allowed.")

#     # 3. Table allowlist (CTE names are fine; table functions like read_csv are not)
#     cte_names = {c.alias for c in tree.find_all(exp.CTE)}
#     for t in tree.find_all(exp.Table):
#         if not isinstance(t.this, exp.Identifier):
#             raise Blocked("Blocked: table functions are not allowed.")
#         if t.name not in ALLOWED_TABLES and t.name not in cte_names:
#             raise Blocked(f"Blocked: table '{t.name}' is not allowed.")

#     # 4. No SELECT * and no sensitive columns in raw output
#     for select in tree.find_all(exp.Select):
#         for proj in select.expressions:
#             for star in proj.find_all(exp.Star):
#                 if not _in_aggregate(star):
#                     raise Blocked("Blocked: SELECT * is not allowed. Name the columns you need.")
#             for col in proj.find_all(exp.Column):
#                 if col.name in SENSITIVE_COLUMNS and not _in_aggregate(col):
#                     raise Blocked(f"Blocked: column '{col.name}' is sensitive and can only be used inside aggregates.")

#     # 5. Cap rows
#     limit = tree.args.get("limit")
#     if limit is None:
#         tree = tree.limit(MAX_ROWS)
#     else:
#         try:
#             if int(limit.expression.name) > MAX_ROWS:
#                 tree = tree.limit(MAX_ROWS)
#         except (ValueError, AttributeError):
#             tree = tree.limit(MAX_ROWS)

#     return tree.sql(dialect="duckdb")
#---------------------------  


import sqlglot
from sqlglot import exp

ALLOWED_TABLES = {
    "orders", "order_items", "order_payments", "order_reviews",
    "products", "sellers", "customers", "category_translation",
}

# Never allowed in raw output (COUNT(DISTINCT ...) is allowed)
SENSITIVE_COLUMNS = {
    "customer_id", "customer_unique_id", "customer_zip_code_prefix",
    "seller_zip_code_prefix", "review_comment_title", "review_comment_message",
}

MAX_ROWS = 1000


class Blocked(Exception):
    """Raised when a query fails validation. The message is safe to show the user."""


def _in_aggregate(node) -> bool:
    return node.find_ancestor(exp.AggFunc) is not None


def _in_count(node) -> bool:
    """Sensitive columns are only safe inside COUNT(...).
    ARRAY_AGG, STRING_AGG, MAX, etc. can expose raw values."""
    return isinstance(node.find_ancestor(exp.AggFunc), exp.Count)


def validate_sql(sql: str) -> str:
    """Return a safe, LIMIT-capped version of the SQL, or raise Blocked."""

    # 1. Must parse, and must be exactly one statement
    try:
        statements = sqlglot.parse(sql, read="duckdb")
    except Exception:
        raise Blocked("Blocked: the model did not return valid SQL.")

    statements = [s for s in statements if s is not None]

    if len(statements) != 1:
        raise Blocked("Blocked: exactly one SQL statement is allowed.")

    tree = statements[0]

    # 2. Only read queries
    if not isinstance(tree, (exp.Select, exp.Union)):
        raise Blocked("Blocked: only read-only SELECT queries are allowed.")

    forbidden = (
        exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create,
        exp.Alter, exp.Command, exp.Copy, exp.Pragma, exp.Set
    )

    if any(tree.find(f) for f in forbidden):
        raise Blocked("Blocked: only read-only SELECT queries are allowed.")

    # 3. Table allowlist (CTE names are fine; table functions are not)
    cte_names = {c.alias for c in tree.find_all(exp.CTE)}

    for t in tree.find_all(exp.Table):
        if not isinstance(t.this, exp.Identifier):
            raise Blocked("Blocked: table functions are not allowed.")

        if t.name not in ALLOWED_TABLES and t.name not in cte_names:
            raise Blocked(f"Blocked: table '{t.name}' is not allowed.")

    # 4. No SELECT * and no sensitive columns outside COUNT()
    for select in tree.find_all(exp.Select):
        for proj in select.expressions:

            for star in proj.find_all(exp.Star):
                if not _in_aggregate(star):
                    raise Blocked(
                        "Blocked: SELECT * is not allowed. Name the columns you need."
                    )

            for col in proj.find_all(exp.Column):
                if col.name in SENSITIVE_COLUMNS and not _in_count(col):
                    raise Blocked(
                        f"Blocked: column '{col.name}' is sensitive "
                        "and can only be used inside COUNT()."
                    )

    # 5. Cap rows
    limit = tree.args.get("limit")

    if limit is None:
        tree = tree.limit(MAX_ROWS)
    else:
        try:
            if int(limit.expression.name) > MAX_ROWS:
                tree = tree.limit(MAX_ROWS)
        except (ValueError, AttributeError):
            tree = tree.limit(MAX_ROWS)

    return tree.sql(dialect="duckdb")
