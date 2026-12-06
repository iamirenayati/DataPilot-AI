"""Strict AST-based SQL security firewall using SQLGlot (SQLite dialect).

Model-generated SQL is treated as untrusted code. Only a single read-only
SELECT / non-recursive WITH / UNION query referencing allowlisted business
tables, columns, and safe SQL functions is permitted.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
import sqlglot
from sqlglot import exp

from app.core.config import settings
from app.semantic.layer import get_allowed_schema

ALLOWED_FUNCTIONS: frozenset[str] = frozenset({
    # Aggregates
    "count", "sum", "avg", "min", "max", "total", "group_concat",
    # Math
    "round", "abs", "coalesce", "ifnull", "nullif", "cast", "iif",
    # String
    "lower", "upper", "trim", "ltrim", "rtrim", "length", "substr", "substring", "instr", "replace",
    # Date / time
    "date", "time", "datetime", "strftime", "julianday",
    # Window / utility
    "row_number", "rank", "dense_rank", "over",
})

BLOCKED_NODE_TYPES: tuple[type[exp.Expression], ...] = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Alter,
    exp.Create,
    exp.Command,
    exp.Pragma,
    exp.Attach,
    exp.Detach,
    exp.Transaction,
    exp.Commit,
    exp.Rollback,
    exp.LoadData,
    exp.Merge,
    exp.Into,
    exp.Lock,
)

# Extra defensive check for SQLite-specific dangerous keywords/functions even before AST walk
_DANGEROUS_PATTERN = re.compile(
    r"\b(attach|detach|pragma|vacuum|reindex|load_extension|sqlite_master|"
    r"sqlite_schema|sqlite_temp_master|sqlite_version|randomblob|zeroblob|"
    r"fts3_tokenizer|edit|readfile|writefile)\b",
    re.IGNORECASE,
)


@dataclass
class ValidationResult:
    ok: bool
    safe_sql: str | None = None
    tables_used: list[str] = field(default_factory=list)
    rejection_code: str | None = None
    message_en: str = ""
    message_fa: str = ""


def _reject(code: str, msg_en: str, msg_fa: str) -> ValidationResult:
    return ValidationResult(
        ok=False,
        rejection_code=code,
        message_en=msg_en,
        message_fa=msg_fa,
    )


def validate_sql(sql: str, max_rows: int | None = None) -> ValidationResult:
    """Parse and validate untrusted SQL against strict read-only policy."""
    limit_cap = max_rows or settings.max_query_rows
    raw = (sql or "").strip()

    if not raw:
        return _reject("EMPTY_SQL", "Query is empty.", "پرس‌وجوی SQL خالی است.")

    if len(raw) > settings.max_sql_chars:
        return _reject(
            "QUERY_TOO_LONG",
            f"Query exceeds maximum length of {settings.max_sql_chars} characters.",
            f"طول پرس‌وجو از حد مجاز ({settings.max_sql_chars} کاراکتر) بیشتر است.",
        )

    # Strip one optional trailing semicolon only; reject embedded semicolons / multi-statements
    trimmed = raw.rstrip(";").strip()
    if ";" in trimmed:
        return _reject(
            "MULTI_STATEMENT_BLOCKED",
            "Multiple SQL statements are blocked by security policy.",
            "اجرای هم‌زمان چند دستور SQL توسط سیاست امنیتی مسدود شده است.",
        )

    if _DANGEROUS_PATTERN.search(trimmed):
        return _reject(
            "FORBIDDEN_CONSTRUCT",
            "Query references a restricted administrative, system, or extension construct.",
            "پرس‌وجو شامل دستورات یا توابع سیستمی غیرمجاز است.",
        )

    try:
        parsed = sqlglot.parse(trimmed, read="sqlite")
    except Exception:
        return _reject(
            "SQL_PARSE_ERROR",
            "Query could not be parsed as valid SQLite SQL.",
            "پرس‌وجوی تولیدشده ساختار معتبر SQLite ندارد.",
        )

    if len(parsed) != 1 or parsed[0] is None:
        return _reject(
            "MULTI_STATEMENT_BLOCKED",
            "Exactly one SQL statement is permitted.",
            "تنها یک دستور SQL مجاز است.",
        )

    root = parsed[0]

    # Root must be SELECT or UNION/INTERSECT/EXCEPT
    if not isinstance(root, (exp.Select, exp.Union)):
        return _reject(
            "NON_SELECT_BLOCKED",
            f"Only read-only SELECT queries are permitted (got {type(root).__name__}).",
            "تنها دستورات خواندنی SELECT مجاز هستند و هرگونه تغییر داده مسدود است.",
        )

    # Disallow WITH RECURSIVE (DoS prevention)
    with_clause = root.args.get("with")
    if isinstance(with_clause, exp.With) and with_clause.args.get("recursive"):
        return _reject(
            "RECURSIVE_CTE_BLOCKED",
            "Recursive CTEs are blocked to protect query execution bounds.",
            "عبارات بازگشتی (WITH RECURSIVE) برای حفظ محدودیت منابع مسدود هستند.",
        )

    allowed_schema = get_allowed_schema()
    allowed_tables = set(allowed_schema.keys())

    # Collect CTE alias names across the tree
    cte_names: set[str] = set()
    for cte in root.find_all(exp.CTE):
        alias = cte.alias_or_name
        if alias:
            cte_names.add(alias.lower())

    # Collect table aliases -> real table name (for qualified column validation)
    alias_to_table: dict[str, str] = {}
    referenced_tables: list[str] = []

    for node in root.walk():
        if isinstance(node, BLOCKED_NODE_TYPES):
            return _reject(
                "WRITE_OR_ADMIN_BLOCKED",
                f"Blocked unsafe SQL operation: {type(node).__name__}.",
                "عملیات تغییر داده یا مدیریتی در SQL مجاز نیست.",
            )

        if isinstance(node, exp.With) and node.args.get("recursive"):
            return _reject(
                "RECURSIVE_CTE_BLOCKED",
                "Recursive CTEs are blocked.",
                "عبارات بازگشتی (WITH RECURSIVE) مسدود هستند.",
            )

        if isinstance(node, exp.Table):
            if node.db or node.catalog:
                return _reject(
                    "QUALIFIED_DB_BLOCKED",
                    "Cross-database or attached schema references are forbidden.",
                    "ارجاع به پایگاه‌داده‌های خارجی یا متصل‌شده مجاز نیست.",
                )
            tname = (node.name or "").lower()
            if not tname:
                continue
            if tname not in cte_names:
                if tname not in allowed_tables:
                    return _reject(
                        "DISALLOWED_TABLE",
                        f"Table '{node.name}' is not in the public business schema allowlist.",
                        f"جدول «{node.name}» در فهرست جداول مجاز تحلیل قرار ندارد.",
                    )
                if tname not in referenced_tables:
                    referenced_tables.append(tname)
                alias_name = (node.alias_or_name or tname).lower()
                alias_to_table[alias_name] = tname
                alias_to_table[tname] = tname

        # Validate SQL functions
        if isinstance(node, exp.Func):
            fname = (node.sql_name() or "").lower()
            # SQLGlot represents typed expressions (Count, Sum, Coalesce, Substr, Case, Cast, Anonymous, etc.)
            if isinstance(node, exp.Anonymous):
                anon_name = (node.name or "").lower()
                if anon_name not in ALLOWED_FUNCTIONS:
                    return _reject(
                        "DISALLOWED_FUNCTION",
                        f"SQL function '{node.name}' is not in the read-only allowlist.",
                        f"تابع «{node.name}» در فهرست توابع مجاز قرار ندارد.",
                    )
            elif fname and fname not in ALLOWED_FUNCTIONS:
                # Allow benign SQLGlot internal operator wrappers like 'paren', 'neg', 'and', 'or'
                if fname not in {"paren", "neg", "not", "and", "or", "eq", "neq", "gt", "gte", "lt", "lte", "add", "sub", "mul", "div", "like", "ilike", "in", "between", "is", "case", "if", "when", "then", "else", "window", "extract", "distinct"}:
                    return _reject(
                        "DISALLOWED_FUNCTION",
                        f"SQL function '{fname}' is not permitted.",
                        f"تابع «{fname}» مجاز نیست.",
                    )

    if not referenced_tables:
        return _reject(
            "NO_BUSINESS_TABLE",
            "Query must reference at least one allowlisted business table.",
            "پرس‌وجو باید حداقل به یکی از جداول مجاز کسب‌وکار ارجاع دهد.",
        )

    # Validate qualified columns against allowlisted table columns
    for col in root.find_all(exp.Column):
        col_name = (col.name or "").lower()
        table_ref = (col.table or "").lower()
        if table_ref and table_ref in alias_to_table:
            real_table = alias_to_table[table_ref]
            if col_name != "*" and col_name not in allowed_schema[real_table]:
                return _reject(
                    "DISALLOWED_COLUMN",
                    f"Column '{col.table}.{col.name}' does not exist in table '{real_table}'.",
                    f"ستون «{col.name}» در جدول «{real_table}» وجود ندارد.",
                )

    # Enforce LIMIT cap on root query
    existing_limit = root.args.get("limit")
    if existing_limit is None:
        root.set("limit", exp.Limit(expression=exp.Literal.number(limit_cap)))
    elif isinstance(existing_limit, exp.Limit) and isinstance(existing_limit.expression, exp.Literal):
        try:
            val = int(existing_limit.expression.this)
            if val > limit_cap or val <= 0:
                existing_limit.set("expression", exp.Literal.number(limit_cap))
        except ValueError:
            existing_limit.set("expression", exp.Literal.number(limit_cap))

    safe_sql = root.sql(dialect="sqlite")
    return ValidationResult(
        ok=True,
        safe_sql=safe_sql,
        tables_used=referenced_tables,
    )
