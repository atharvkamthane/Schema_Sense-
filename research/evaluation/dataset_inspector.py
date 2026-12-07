"""
Dataset discovery, verification, and manifest generation for SchemaSense AI NL-to-SQL evaluation.

Inspects immutable SQLite databases in research/evaluation/datasets/source/ using read-only
connections (mode=ro), verifies integrity and completeness, distinguishes declared foreign keys
from data-evidenced inferred relationships, and writes dataset_manifest.json.
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SQLITE_EXTENSIONS = {".sqlite", ".sqlite3", ".db"}
REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "Backend" / "backend"
DEFAULT_SOURCE_DIR = Path(__file__).resolve().parent / "datasets" / "source"
DEFAULT_MANIFEST_PATH = Path(__file__).resolve().parent / "datasets" / "dataset_manifest.json"

# Expected core business tables (each entry is a tuple of accepted singular/plural aliases; missing ones are reported, never invented)
EXPECTED_CORE_TABLES = {
    "northwind": [
        ("customers", "customer"),
        ("orders", "order"),
        ("order details", "orderdetails", "order_details"),
        ("products", "product"),
        ("employees", "employee"),
        ("categories", "category"),
        ("suppliers", "supplier"),
    ],
    "chinook": [
        ("customer", "customers"),
        ("employee", "employees"),
        ("invoice", "invoices"),
        ("invoiceline", "invoice_items", "invoicelines"),
        ("track", "tracks"),
        ("album", "albums"),
        ("artist", "artists"),
    ],
}


def compute_sha256(file_path: Path) -> str:
    """Computes SHA-256 hex digest of a file in streaming 64 KiB chunks."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def discover_source_databases(source_dir: Path = DEFAULT_SOURCE_DIR) -> Dict[str, Path]:
    """Discovers SQLite files in source_dir and maps normalized dataset name -> Path."""
    if not source_dir.exists():
        return {}
    found: Dict[str, Path] = {}
    for p in sorted(source_dir.iterdir()):
        if p.is_file() and p.suffix.lower() in SQLITE_EXTENSIONS:
            key = p.stem.lower()
            found[key] = p
    return found


def _quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _open_ro(db_path: Path) -> sqlite3.Connection:
    resolved = db_path.resolve()
    conn = sqlite3.connect(f"file:{resolved.as_posix()}?mode=ro", uri=True)
    conn.execute("PRAGMA query_only = ON;")
    return conn


def _infer_relationships_with_evidence(
    conn: sqlite3.Connection,
    tables_info: Dict[str, Dict[str, Any]],
    declared_fks: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Infers candidate relationships when not already declared as formal FKs.
    Requires both naming/type compatibility AND actual data value overlap evidence.
    """
    declared_sigs = {
        (fk["source_table"].lower(), fk["source_column"].lower(), fk["target_table"].lower(), fk["target_column"].lower())
        for fk in declared_fks
    }
    declared_sigs |= {
        (fk["target_table"].lower(), fk["target_column"].lower(), fk["source_table"].lower(), fk["source_column"].lower())
        for fk in declared_fks
    }

    # Build lookup of single-column primary keys
    pk_targets: List[Tuple[str, str, str]] = []
    for tname, tinfo in tables_info.items():
        pks = tinfo["primary_keys"]
        if len(pks) == 1:
            pk_col = pks[0]
            col_type = next((c["type"] for c in tinfo["columns"] if c["name"] == pk_col), "")
            pk_targets.append((tname, pk_col, col_type))

    inferred: List[Dict[str, Any]] = []
    cur = conn.cursor()

    for src_table, tinfo in tables_info.items():
        if tinfo["row_count"] == 0:
            continue
        for col in tinfo["columns"]:
            src_col = col["name"]
            if src_col in tinfo["primary_keys"]:
                continue
            src_lower = src_col.lower().replace("_", "")
            for tgt_table, tgt_col, _ in pk_targets:
                if tgt_table == src_table or tables_info[tgt_table]["row_count"] == 0:
                    continue
                sig = (src_table.lower(), src_col.lower(), tgt_table.lower(), tgt_col.lower())
                if sig in declared_sigs:
                    continue

                tgt_col_lower = tgt_col.lower().replace("_", "")
                tgt_singular = tgt_table.lower().rstrip("s").replace("_", "")
                name_match = (
                    src_lower == tgt_col_lower
                    or src_lower == f"{tgt_singular}id"
                    or src_lower == f"{tgt_table.lower().replace('_', '')}id"
                )
                if not name_match:
                    continue

                # Check data-level inclusion ratio (non-null source values present in target PK)
                try:
                    q = (
                        f"SELECT "
                        f"COUNT(DISTINCT CASE WHEN s.{_quote_ident(src_col)} IS NOT NULL THEN s.{_quote_ident(src_col)} END) AS src_cnt, "
                        f"COUNT(DISTINCT CASE WHEN t.{_quote_ident(tgt_col)} IS NOT NULL THEN s.{_quote_ident(src_col)} END) AS matched_cnt "
                        f"FROM {_quote_ident(src_table)} s "
                        f"LEFT JOIN {_quote_ident(tgt_table)} t ON s.{_quote_ident(src_col)} = t.{_quote_ident(tgt_col)}"
                    )
                    src_cnt, matched_cnt = cur.execute(q).fetchone()
                    if src_cnt and src_cnt > 0:
                        overlap_ratio = round(matched_cnt / src_cnt, 4)
                        if overlap_ratio >= 0.8:
                            inferred.append({
                                "source_table": src_table,
                                "source_column": src_col,
                                "target_table": tgt_table,
                                "target_column": tgt_col,
                                "relationship_type": "inferred",
                                "confidence": overlap_ratio,
                                "evidence": {
                                    "name_heuristic": True,
                                    "distinct_non_null_source_values": src_cnt,
                                    "matched_target_pk_values": matched_cnt,
                                    "value_inclusion_ratio": overlap_ratio,
                                },
                            })
                except sqlite3.Error:
                    continue

    return inferred


def inspect_database(dataset_name: str, db_path: Path) -> Dict[str, Any]:
    """Inspects a single SQLite database in read-only mode and returns its manifest entry."""
    stat = db_path.stat()
    sha256 = compute_sha256(db_path)
    try:
        rel_path = str(db_path.resolve().relative_to(REPO_ROOT.resolve())).replace("\\", "/")
    except ValueError:
        rel_path = str(db_path.resolve())

    warnings: List[str] = []
    conn = _open_ro(db_path)
    try:
        cur = conn.cursor()
        sqlite_version = cur.execute("SELECT sqlite_version()").fetchone()[0]
        integrity_rows = [r[0] for r in cur.execute("PRAGMA integrity_check").fetchall()]
        integrity_passed = integrity_rows == ["ok"]

        fk_violations = cur.execute("PRAGMA foreign_key_check").fetchall()
        fk_check_passed = len(fk_violations) == 0
        if not fk_check_passed:
            warnings.append(f"PRAGMA foreign_key_check reported {len(fk_violations)} violation(s).")

        table_names = [
            r[0]
            for r in cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
        ]

        tables_info: Dict[str, Dict[str, Any]] = {}
        declared_fks: List[Dict[str, Any]] = []
        empty_tables: List[str] = []
        tables_without_pk: List[str] = []

        for tname in table_names:
            row_count = cur.execute(f"SELECT COUNT(*) FROM {_quote_ident(tname)}").fetchone()[0]
            if row_count == 0:
                empty_tables.append(tname)

            raw_cols = cur.execute(f"PRAGMA table_info({_quote_ident(tname)})").fetchall()
            # (cid, name, type, notnull, dflt_value, pk)
            columns = [
                {
                    "name": c[1],
                    "type": c[2] or "TEXT",
                    "notnull": bool(c[3]),
                    "primary_key_order": int(c[5]),
                }
                for c in raw_cols
            ]
            pks = [c[1] for c in sorted((c for c in raw_cols if c[5]), key=lambda x: x[5])]
            if not pks:
                tables_without_pk.append(tname)

            raw_fks = cur.execute(f"PRAGMA foreign_key_list({_quote_ident(tname)})").fetchall()
            # (id, seq, table, from, to, on_update, on_delete, match)
            table_fks = []
            for fk in raw_fks:
                fk_entry = {
                    "source_table": tname,
                    "source_column": fk[3],
                    "target_table": fk[2],
                    "target_column": fk[4],
                    "relationship_type": "declared_foreign_key",
                    "on_update": fk[5],
                    "on_delete": fk[6],
                }
                table_fks.append(fk_entry)
                declared_fks.append(fk_entry)

            tables_info[tname] = {
                "row_count": row_count,
                "primary_keys": pks,
                "columns": columns,
                "declared_foreign_keys": table_fks,
            }

        inferred_rels = _infer_relationships_with_evidence(conn, tables_info, declared_fks)

        # Completeness check
        lower_to_actual = {t.lower(): t for t in table_names}
        expected_core = EXPECTED_CORE_TABLES.get(dataset_name.lower(), [])
        missing_core = [
            aliases[0]
            for aliases in expected_core
            if not any(alias in lower_to_actual for alias in aliases)
        ]
        if missing_core:
            warnings.append(f"Expected core table(s) not found: {missing_core}")
        if empty_tables:
            warnings.append(f"Empty table(s) with 0 rows: {empty_tables}")
        if tables_without_pk:
            warnings.append(f"Table(s) without primary key: {tables_without_pk}")

        # Verify joins along declared FKs execute cleanly
        join_errors: List[str] = []
        for fk in declared_fks:
            try:
                q = (
                    f"SELECT COUNT(*) FROM {_quote_ident(fk['source_table'])} s "
                    f"JOIN {_quote_ident(fk['target_table'])} t "
                    f"ON s.{_quote_ident(fk['source_column'])} = t.{_quote_ident(fk['target_column'])}"
                )
                cur.execute(q).fetchone()
            except sqlite3.Error as exc:
                join_errors.append(f"{fk['source_table']}.{fk['source_column']}->{fk['target_table']}.{fk['target_column']}: {exc}")
        if join_errors:
            warnings.append(f"Join verification errors: {join_errors}")

        completeness_status = "complete" if (integrity_passed and len(table_names) > 0 and not join_errors) else "incomplete"
        if completeness_status == "complete" and (not fk_check_passed or missing_core):
            completeness_status = "usable_with_warnings"

        return {
            "dataset_name": dataset_name,
            "source_filename": db_path.name,
            "source_path": rel_path,
            "file_size_bytes": stat.st_size,
            "sha256": sha256,
            "sqlite_version": sqlite_version,
            "inspected_at": datetime.now(timezone.utc).isoformat(),
            "integrity_check": {
                "passed": integrity_passed,
                "result": integrity_rows,
            },
            "foreign_key_check": {
                "passed": fk_check_passed,
                "violation_count": len(fk_violations),
            },
            "table_count": len(table_names),
            "table_names": table_names,
            "tables": tables_info,
            "declared_foreign_keys": declared_fks,
            "inferred_relationships": inferred_rels,
            "completeness_status": completeness_status,
            "missing_expected_core_tables": missing_core,
            "empty_tables": empty_tables,
            "tables_without_primary_key": tables_without_pk,
            "warnings": warnings,
        }
    finally:
        conn.close()


def generate_dataset_manifest(
    source_dir: Path = DEFAULT_SOURCE_DIR,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    required_datasets: Tuple[str, ...] = ("northwind", "chinook"),
) -> Dict[str, Any]:
    """Inspects all required datasets in source_dir and writes dataset_manifest.json."""
    discovered = discover_source_databases(source_dir)
    datasets_out: Dict[str, Any] = {}
    missing: List[str] = []

    for req in required_datasets:
        if req not in discovered:
            missing.append(req)
        else:
            datasets_out[req] = inspect_database(req, discovered[req])

    # Include any extra sqlite files found in source_dir as well
    for k, p in discovered.items():
        if k not in datasets_out:
            datasets_out[k] = inspect_database(k, p)

    manifest = {
        "manifest_version": "1.0.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_directory": str(source_dir.resolve()),
        "required_datasets": list(required_datasets),
        "missing_required_datasets": missing,
        "datasets": datasets_out,
    }

    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    return manifest


if __name__ == "__main__":
    m = generate_dataset_manifest()
    print(f"Manifest written to {DEFAULT_MANIFEST_PATH}")
    print(f"Missing required datasets: {m['missing_required_datasets']}")
    for dname, dinfo in m["datasets"].items():
        print(
            f"  {dname}: {dinfo['table_count']} tables, "
            f"{len(dinfo['declared_foreign_keys'])} declared FKs, "
            f"{len(dinfo['inferred_relationships'])} inferred rels, "
            f"status={dinfo['completeness_status']}, warnings={len(dinfo['warnings'])}"
        )
