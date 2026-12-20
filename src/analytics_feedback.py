"""Optional offline review of a YouTube Studio Shorts CSV export.

Expected columns:
episode_id,scenario_id,viewed_vs_swiped_away_pct,avg_view_percentage,
avg_view_duration_sec,likes,comments,shares

This tool does not scrape YouTube or promise virality. It turns uploaded Studio
analytics into a concise report for human story/animation improvements.
"""
import csv, json, statistics
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
CSV_PATH=ROOT/"state"/"shorts_metrics.csv"
OUT=ROOT/"state"/"performance_insights.json"

def number(row,key):
    value=(row.get(key) or "").strip().replace("%","")
    try:return float(value)
    except (TypeError,ValueError):return None

def main():
    if not CSV_PATH.exists():
        raise SystemExit("Add a YouTube Studio CSV export at state/shorts_metrics.csv first.")
    rows=[]
    with CSV_PATH.open(newline="",encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            rows.append(row)
    if not rows:
        raise SystemExit("Metrics CSV is empty.")
    groups={}
    for row in rows:
        sid=(row.get("scenario_id") or "unknown").strip()
        groups.setdefault(sid,[]).append(row)
    report={"sample_count":len(rows),"scenario_summary":{},"recommendations":[]}
    for sid,items in groups.items():
        measures={}
        for col in ("viewed_vs_swiped_away_pct","avg_view_percentage","avg_view_duration_sec","likes","comments","shares"):
            vals=[number(x,col) for x in items]
            vals=[v for v in vals if v is not None]
            if vals:measures[col]=round(statistics.mean(vals),2)
        report["scenario_summary"][sid]={"videos":len(items),"metrics":measures}
    # Heuristics are directional, not platform ranking weights.
    all_viewed=[number(x,"viewed_vs_swiped_away_pct") for x in rows]
    all_retention=[number(x,"avg_view_percentage") for x in rows]
    all_viewed=[x for x in all_viewed if x is not None]
    all_retention=[x for x in all_retention if x is not None]
    if all_viewed and statistics.mean(all_viewed)<50:
        report["recommendations"].append("Test a clearer first-second visual hook; many viewers are swiping away.")
    if all_retention and statistics.mean(all_retention)<70:
        report["recommendations"].append("Shorten setup and move the first escalation earlier; average viewed percentage is low.")
    if not report["recommendations"]:
        report["recommendations"].append("Compare the top and bottom scenario groups, then test one deliberate creative change at a time.")
    OUT.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("Wrote",OUT)
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
