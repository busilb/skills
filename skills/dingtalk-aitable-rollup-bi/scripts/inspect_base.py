#!/usr/bin/env python3
"""
Zero-token compact inspector for DingTalk AI Table Base.
Calls `dws` locally and prints a concise Markdown summary (tables, fields, date range, staff list)
so the LLM doesn't have to ingest 50KB+ raw JSON payloads.
"""
import argparse
import json
import subprocess
import sys


def run_dws(profile: str, args: list[str]) -> dict:
    cmd = ["dws"]
    if profile:
        cmd += ["--profile", profile]
    cmd += args + ["--format", "json"]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    out = proc.stdout
    idx = out.find("{")
    if idx == -1:
        raise RuntimeError(f"dws failed ({proc.returncode}): {proc.stderr or out}")
    data = json.loads(out[idx:])
    if not data.get("success", True):
        raise RuntimeError(f"dws error: {data.get('error')}")
    return data


def cell_val(cells: dict, fid: str):
    v = cells.get(fid)
    if isinstance(v, dict):
        if "name" in v:
            return v["name"]
        if "value" in v and isinstance(v["value"], list) and v["value"]:
            return v["value"][0]
    return v


def main():
    p = argparse.ArgumentParser(description="Compact DingTalk AI Table Base inspector (token-saver)")
    p.add_argument("--profile", default="", help="dws profile (corpId:userId)")
    p.add_argument("--base-id", required=True, help="AI Table Base ID")
    p.add_argument("--detail-table", default="", help="Detail tableId to inspect fields & date range")
    p.add_argument("--date-field", default="", help="Date fieldId in detail table (auto-detected if omitted)")
    p.add_argument("--staff-table", default="", help="Optional staff/group dimension tableId")
    args = p.parse_args()

    base = run_dws(args.profile, ["aitable", "base", "get", "--base-id", args.base_id])["data"]
    print(f"# Base: {base.get('baseName')} (`{args.base_id}`)")
    print(f"- URL: {base.get('url')}")
    print("\n## Tables")
    for t in base.get("tables", []):
        sync_tag = " [sync]" if t.get("sync") else ""
        print(f"- `{t['tableId']}` | {t['tableName']}{sync_tag}")
    print("\n## Dashboards")
    for d in base.get("dashboards", []):
        print(f"- `{d['dashboardId']}` | {d['dashboardName']} ({d.get('chartCount', 0)} charts)")

    if args.detail_table:
        flds = run_dws(
            args.profile,
            ["aitable", "field", "get", "--base-id", args.base_id, "--table-id", args.detail_table],
        )["data"].get("fields", [])
        print(f"\n## Detail Table Fields (`{args.detail_table}`)")
        date_fid = args.date_field
        for f in flds:
            if not date_fid and f.get("type") == "date":
                date_fid = f["fieldId"]
            print(f"- `{f['fieldId']}` | {f['fieldName']} | `{f['type']}`")
        if date_fid:
            earliest = run_dws(
                args.profile,
                [
                    "aitable", "record", "query",
                    "--base-id", args.base_id, "--table-id", args.detail_table,
                    "--sort", json.dumps([{"fieldId": date_fid, "order": "asc"}]),
                    "--limit", "1",
                ],
            )["data"].get("records", [])
            latest = run_dws(
                args.profile,
                [
                    "aitable", "record", "query",
                    "--base-id", args.base_id, "--table-id", args.detail_table,
                    "--sort", json.dumps([{"fieldId": date_fid, "order": "desc"}]),
                    "--limit", "1",
                ],
            )["data"].get("records", [])
            min_d = cell_val(earliest[0]["cells"], date_fid) if earliest else None
            max_d = cell_val(latest[0]["cells"], date_fid) if latest else None
            print(f"\n## Date Range (`{date_fid}`): `{min_d}` ~ `{max_d}`")

    if args.staff_table:
        sflds = run_dws(
            args.profile,
            ["aitable", "field", "get", "--base-id", args.base_id, "--table-id", args.staff_table],
        )["data"].get("fields", [])
        srecs = run_dws(
            args.profile,
            ["aitable", "record", "query", "--base-id", args.base_id, "--table-id", args.staff_table, "--limit", "100"],
        )["data"].get("records", [])
        print(f"\n## Staff Dimension (`{args.staff_table}`, {len(srecs)} rows)")
        fid_map = [(f["fieldId"], f["fieldName"]) for f in sflds]
        for r in srecs:
            vals = [f"{fname}={cell_val(r['cells'], fid)}" for fid, fname in fid_map]
            print("- " + " | ".join(vals))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
