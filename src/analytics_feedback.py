"""Channel performance review and cautious hook-style feedback loop.

CSV columns: video_id,title,scenario_id,hook_style,views,viewed_vs_swiped_away_pct,
avg_view_percentage,avg_view_duration_sec,likes,shares,subscribers_gained
Export per-video data from YouTube Studio and add scenario_id/hook_style from
state/published.json. A style is promoted only after at least four videos exist
for every experimental hook style.
"""
import csv,json,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
STATE=ROOT/"state"
CSV_PATH=STATE/"shorts_metrics.csv"
BASELINE=STATE/"channel_baseline.json"
OUT=STATE/"performance_insights.json"
HOOK_OUT=STATE/"hook_performance.json"
STYLES=("impact-first","prop-first","reaction-first")

def num(row,key):
    try:return float(str(row.get(key,"")).strip().replace("%",""))
    except (TypeError,ValueError):return None

def main():
    baseline=json.loads(BASELINE.read_text(encoding="utf-8")) if BASELINE.exists() else {}
    rows=[]
    if CSV_PATH.exists():
        with CSV_PATH.open(newline="",encoding="utf-8-sig") as handle:
            rows=list(csv.DictReader(handle))
    report={"baseline":baseline.get("shorts",{}),"sample_count":len(rows),
            "hook_summary":{},"scenario_summary":{},"recommendations":[]}
    # A one-video snapshot is useful for prioritising experiments, but it must
    # never override the channel-wide baseline or auto-tune hook weights alone.
    recent_path = STATE/"latest_short_snapshot.json"
    if recent_path.exists():
        try:
            recent = json.loads(recent_path.read_text(encoding="utf-8"))
            views = int(recent.get("views", 0))
            stayed = float(recent.get("stayed_to_watch_pct", 0))
            if views > 0 and stayed > 0:
                report["recent_single_video_snapshot"] = {
                    "views": views, "stayed_to_watch_pct": stayed,
                    "swiped_away_pct": recent.get("swiped_away_pct"),
                    "sample_warning": recent.get("sample_warning", "Single-video sample")
                }
                if views < 500:
                    report["recommendations"].append(
                        f"Recent Short: {views} views and {stayed:.1f}% stayed-to-watch. Treat as an early signal only; keep all three hook styles balanced until a larger sample is available."
                    )
                if stayed < 15:
                    report["recommendations"].append(
                        "Prioritise a visible story-object/action in frame one, start motion immediately, remove any intro slate, and make the opening narration describe the same visible action."
                    )
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            report["recommendations"].append("Recent one-video snapshot could not be parsed; channel-wide baseline remains unchanged.")
    if not rows:
        stayed=baseline.get("shorts",{}).get("stayed_to_watch_pct")
        if stayed is not None and stayed<25:
            report["recommendations"].append(
              "Baseline stayed-to-watch is 15.4%. Prioritise an immediate cold-open action and compare three hook styles; do not add an intro or logo slate."
            )
        no_cc=baseline.get("captions",{}).get("no_subtitles_or_cc_pct")
        if no_cc is not None and no_cc>=90:
            report["recommendations"].append(
              "98.4% of views showed no subtitle/CC track. Upload the English SRT as a native caption track; retain burned-in captions as a visual fallback."
            )
        report["recommendations"].append(
          "Top screenshot examples include pizza drone, umbrella, runaway cart and breakfast mishaps. Treat these as concepts to test, not proof that a specific title caused views."
        )
        report["recommendations"].append(
          "The United States is 23.9% of geography views, not a majority. Keep clear US-English dialogue but make physical comedy understandable without region-specific slang."
        )
        OUT.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
        print(json.dumps(report,indent=2,ensure_ascii=False));return
    by_hook={s:[] for s in STYLES};by_scenario={}
    for row in rows:
        style=(row.get("hook_style") or "").strip()
        value=num(row,"viewed_vs_swiped_away_pct")
        if style in by_hook and value is not None:by_hook[style].append(value)
        scenario=(row.get("scenario_id") or "unknown").strip()
        by_scenario.setdefault(scenario,[]).append(row)
    for style,vals in by_hook.items():
        report["hook_summary"][style]={"videos":len(vals),"mean_stayed_to_watch_pct":round(statistics.mean(vals),2) if vals else None}
    for scenario,items in by_scenario.items():
        measures={}
        for key in ("views","viewed_vs_swiped_away_pct","avg_view_percentage","avg_view_duration_sec","likes","shares","subscribers_gained"):
            vals=[num(x,key) for x in items];vals=[v for v in vals if v is not None]
            if vals:measures[key]=round(statistics.mean(vals),2)
        report["scenario_summary"][scenario]={"videos":len(items),"metrics":measures}
    # Only alter weights once all three styles have enough observations.
    if all(len(by_hook[s])>=4 for s in STYLES):
        means={s:statistics.mean(by_hook[s]) for s in STYLES}
        floor=min(means.values())
        weights={s:round(max(0.15,means[s]-floor+1.0),3) for s in STYLES}
        HOOK_OUT.write_text(json.dumps({"minimum_samples_per_style":4,"sample_sizes":{s:len(by_hook[s]) for s in STYLES},"mean_stayed_to_watch_pct":means,"weights":weights},indent=2),encoding="utf-8")
        report["recommendations"].append("Hook style weights updated from at least four videos per style. Re-check after the next 12-20 uploads.")
    else:
        report["recommendations"].append("Keep the three hook styles balanced until every style has at least four measured videos.")
    OUT.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(report,indent=2,ensure_ascii=False))
if __name__=="__main__":main()
