#!/usr/bin/env python3
"""
Deterministic, token-saving skeleton pre-seeder for DingTalk AI Table rollup tables.
Generates day / week / month / overall seed rows (matching Excel/DingTalk WEEKNUM(date, 2))
and submits them in <=30-record batches via `dws aitable record create`, printing one compact summary.

Example config JSON:
{
  "profile": "<corpId>:<userId>",
  "baseId": "<BASE_ID>",
  "startDate": "2026-12-17",
  "endDate": "2027-03-31",
  "names": ["张三", "李四"],
  "existingMonths": ["2026-12"],
  "existingWeeks": ["2026-W49", "2026-W50", "2026-W51"],
  "existingDates": [],
  "day":     {"tableId": "<tblDay>",   "dateFieldId": "<fldDate>",   "nameFieldId": "<fldName>"},
  "week":    {"tableId": "<tblWeek>",  "weekFieldId": "<fldWeek>",   "nameFieldId": "<fldName>"},
  "month":   {"tableId": "<tblMonth>", "monthFieldId": "<fldMonth>", "nameFieldId": "<fldName>"},
  "overall": {"tableId": "<tblAll>",   "periodFieldId": "<fldPer>",  "typeFieldId": "<fldType>"}
}
"""
import argparse
import datetime
import json
import os
import subprocess
import sys
import tempfile


def weeknum_type2(d: datetime.date) -> int:
    """Matches Excel / DingTalk AI Table WEEKNUM(date, 2): week 1 starts Jan 1, new week every Monday."""
    jan1 = datetime.date(d.year, 1, 1)
    return ((d - jan1).days + jan1.weekday()) // 7 + 1


def run_batch(profile: str, base_id: str, table_id: str, records: list[dict], dry_run: bool) -> int:
    if not records:
        return 0
    if dry_run:
        return len(records)
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(records, tf, ensure_ascii=False)
        tmp_path = tf.name
    try:
        cmd = ["dws"]
        if profile:
            cmd += ["--profile", profile]
        cmd += [
            "aitable", "record", "create",
            "--base-id", base_id,
            "--table-id", table_id,
            "--records-file", tmp_path,
            "--format", "json",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        out = proc.stdout
        idx = out.find("{")
        if proc.returncode != 0 or idx == -1:
            raise RuntimeError(f"Batch failed on {table_id}: {proc.stderr or out}")
        resp = json.loads(out[idx:])
        if not resp.get("success", False):
            raise RuntimeError(f"API error on {table_id}: {resp.get('error')}")
        return len(resp.get("data", {}).get("newRecordIds", []))
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def submit_all(profile: str, base_id: str, table_id: str, records: list[dict], batch_size: int, dry_run: bool) -> tuple[int, int]:
    created = 0
    batches = 0
    for i in range(0, len(records), batch_size):
        batches += 1
        created += run_batch(profile, base_id, table_id, records[i:i + batch_size], dry_run)
    return created, batches


def main():
    p = argparse.ArgumentParser(description="Pre-seed future day/week/month/overall skeleton rows via dws")
    p.add_argument("--config", required=True, help="Path to preseed config JSON")
    p.add_argument("--batch-size", type=int, default=30, help="Records per dws call (max 30)")
    p.add_argument("--dry-run", action="store_true", help="Preview counts without writing")
    args = p.parse_args()

    if args.batch_size < 1 or args.batch_size > 30:
        raise ValueError("--batch-size must be between 1 and 30")

    cfg = json.load(open(args.config, encoding="utf-8"))
    profile = cfg.get("profile", "")
    base_id = cfg["baseId"]
    names = cfg["names"]
    start = datetime.date.fromisoformat(cfg["startDate"])
    end = datetime.date.fromisoformat(cfg["endDate"])
    existing_months = set(cfg.get("existingMonths", []))
    existing_weeks = set(cfg.get("existingWeeks", []))
    existing_dates = set(cfg.get("existingDates", []))

    days, new_months, new_weeks = [], [], []
    cur = start
    while cur <= end:
        ds = cur.strftime("%Y-%m-%d")
        if ds not in existing_dates:
            days.append(cur)
        m = cur.strftime("%Y-%m")
        if m not in existing_months and m not in new_months:
            new_months.append(m)
        w = f"{cur.year}-W{weeknum_type2(cur):02d}"
        if w not in existing_weeks and w not in new_weeks:
            new_weeks.append(w)
        cur += datetime.timedelta(days=1)

    mode = "DRY-RUN" if args.dry_run else "LIVE"
    print(f"[{mode}] Range: {start} ~ {end} ({len(days)} new days, {len(new_weeks)} new weeks, {len(new_months)} new months) x {len(names)} staff")

    summary = {}
    if "month" in cfg and new_months:
        mc = cfg["month"]
        recs = [{"cells": {mc["monthFieldId"]: m, mc["nameFieldId"]: n}} for m in new_months for n in names]
        c, b = submit_all(profile, base_id, mc["tableId"], recs, args.batch_size, args.dry_run)
        summary["month"] = f"{c} rows ({b} batches)"

    if "week" in cfg and new_weeks:
        wc = cfg["week"]
        recs = [{"cells": {wc["weekFieldId"]: w, wc["nameFieldId"]: n}} for w in new_weeks for n in names]
        c, b = submit_all(profile, base_id, wc["tableId"], recs, args.batch_size, args.dry_run)
        summary["week"] = f"{c} rows ({b} batches)"

    if "overall" in cfg:
        oc = cfg["overall"]
        recs = (
            [{"cells": {oc["periodFieldId"]: m, oc["typeFieldId"]: "月"}} for m in new_months]
            + [{"cells": {oc["periodFieldId"]: w, oc["typeFieldId"]: "周"}} for w in new_weeks]
            + [{"cells": {oc["periodFieldId"]: d.strftime("%Y-%m-%d"), oc["typeFieldId"]: "日"}} for d in days]
        )
        c, b = submit_all(profile, base_id, oc["tableId"], recs, args.batch_size, args.dry_run)
        summary["overall"] = f"{c} rows ({b} batches)"

    if "day" in cfg and days:
        dc = cfg["day"]
        recs = [{"cells": {dc["dateFieldId"]: d.strftime("%Y-%m-%d"), dc["nameFieldId"]: n}} for d in days for n in names]
        c, b = submit_all(profile, base_id, dc["tableId"], recs, args.batch_size, args.dry_run)
        summary["day"] = f"{c} rows ({b} batches)"

    print("Done:", json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
