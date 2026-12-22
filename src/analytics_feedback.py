"""Channel analytics with native YouTube Studio Table data.csv support.

Optional export path:
    state/youtube_table_export.csv

The file is intentionally optional and should not be committed to a public repository
unless the owner explicitly chooses to publish those analytics. The existing custom
shorts_metrics.csv hook-experiment input remains supported.
"""
from __future__ import annotations
import csv
import json
import os
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "state"
CSV_PATH = STATE / "shorts_metrics.csv"
EXPORT_PATH = STATE / "youtube_table_export.csv"
BASELINE = STATE / "channel_baseline.json"
OUT = Path(os.environ.get("ORBIT_ANALYTICS_OUTPUT", str(STATE / "performance_insights.json"))).expanduser()
HOOK_OUT = STATE / "hook_performance.json"
STYLES = ("impact-first", "prop-first", "reaction-first")


def load_csv(path: Path):
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def num(row, key):
    try:
        value = str(row.get(key, "")).strip().replace("%", "").replace(",", "")
        return float(value) if value else None
    except (TypeError, ValueError):
        return None


def classify_story(title: str) -> str:
    t = (title or "").lower()
    groups = [
        ("runaway-object", ("shopping cart", "cart escape", "runaway", "chair escape", "balloon took")),
        ("weather-reversal", ("umbrella", "wind", "snowball", "kite")),
        ("stubborn-machine", ("vending machine", "claw machine", "self-checkout", "elevator", "photocopier")),
        ("flying-delivery-or-food", ("pizza", "drone", "breakfast", "toast", "popcorn")),
        ("rebound-or-sports-prop", ("beach ball", "boomerang", "treadmill", "skateboard")),
        ("self-image-or-social", ("selfie", "photo", "portrait")),
    ]
    for label, terms in groups:
        if any(term in t for term in terms):
            return label
    return "other"


def read_youtube_export(path: Path):
    raw = load_csv(path)
    rows = []
    total_row = None
    for row in raw:
        content = (row.get("Content") or "").strip()
        if content.lower() == "total":
            total_row = row
            continue
        views = num(row, "Views") or 0
        duration = num(row, "Duration") or 0
        watch_hours = num(row, "Watch time (hours)") or 0
        if not content or views <= 0:
            continue
        watch_seconds = watch_hours * 3600
        avg_seconds = watch_seconds / views
        avg_pct = avg_seconds / duration * 100 if duration > 0 else None
        title = row.get("Video title", "")
        rows.append({
            "video_id": content,
            "title": title,
            "publish_time": row.get("Video publish time", ""),
            "duration_sec": duration,
            "views": int(views),
            "watch_hours": watch_hours,
            "avg_view_duration_sec": avg_seconds,
            "avg_view_percentage": avg_pct,
            "subscribers_gained": int(num(row, "Subscribers") or 0),
            "thumbnail_impressions": int(num(row, "Thumbnail impressions") or 0),
            "thumbnail_ctr_pct": num(row, "Thumbnail click-through rate (%)"),
            "story_family": classify_story(title),
        })
    return rows, total_row


def weighted_average(rows, value_key, weight_key="views"):
    valid = [(r.get(value_key), r.get(weight_key, 0)) for r in rows]
    valid = [(float(v), float(w)) for v, w in valid if v is not None and w and w > 0]
    denom = sum(w for _, w in valid)
    return sum(v * w for v, w in valid) / denom if denom else None


def main():
    baseline = json.loads(BASELINE.read_text(encoding="utf-8")) if BASELINE.exists() else {}
    custom_rows = load_csv(CSV_PATH)
    export_rows, export_total = read_youtube_export(EXPORT_PATH)

    report = {
        "baseline": baseline.get("shorts", {}),
        "custom_hook_sample_count": len(custom_rows),
        "youtube_export_video_count": len(export_rows),
        "hook_summary": {},
        "scenario_summary": {},
        "story_family_summary": {},
        "recommendations": [],
    }

    if export_rows:
        views = sum(r["views"] for r in export_rows)
        watch_hours = sum(r["watch_hours"] for r in export_rows)
        average_duration = weighted_average(export_rows, "avg_view_duration_sec")
        average_pct = weighted_average(export_rows, "avg_view_percentage")
        subs = sum(r["subscribers_gained"] for r in export_rows)
        impressions = sum(r["thumbnail_impressions"] for r in export_rows)
        ctr_weighted = weighted_average(
            [{"views": r["thumbnail_impressions"], "ctr": r["thumbnail_ctr_pct"]}
             for r in export_rows], "ctr"
        )
        report["youtube_export_summary"] = {
            "listed_video_rows": len(export_rows),
            "listed_video_views": views,
            "listed_video_watch_hours": round(watch_hours, 4),
            "weighted_average_view_duration_sec": round(average_duration, 2) if average_duration is not None else None,
            "weighted_average_view_percentage": round(average_pct, 2) if average_pct is not None else None,
            "listed_video_subscribers": subs,
            "thumbnail_impressions": impressions,
            "impression_weighted_thumbnail_ctr_pct": round(ctr_weighted, 2) if ctr_weighted is not None else None,
        }
        if export_total:
            report["youtube_export_total_row"] = {
                "views": int(num(export_total, "Views") or 0),
                "watch_hours": num(export_total, "Watch time (hours)"),
                "subscribers": int(num(export_total, "Subscribers") or 0),
            }
            total_views = int(num(export_total, "Views") or 0)
            report["youtube_export_summary"]["views_not_in_listed_rows"] = total_views - views

        qualified = [r for r in export_rows if r["views"] >= 100]
        best_retention = sorted(
            qualified,
            key=lambda r: (r["avg_view_percentage"] or 0, r["avg_view_duration_sec"]),
            reverse=True,
        )[:8]
        best_reach = sorted(export_rows, key=lambda r: r["views"], reverse=True)[:8]
        report["best_retention_videos"] = [
            {k: r[k] for k in ("video_id", "title", "views", "duration_sec",
                               "avg_view_duration_sec", "avg_view_percentage", "story_family")}
            for r in best_retention
        ]
        report["best_reach_videos"] = [
            {k: r[k] for k in ("video_id", "title", "views", "avg_view_duration_sec",
                               "avg_view_percentage", "story_family")}
            for r in best_reach
        ]

        family_groups = {}
        for r in export_rows:
            family_groups.setdefault(r["story_family"], []).append(r)
        for family, items in family_groups.items():
            report["story_family_summary"][family] = {
                "videos": len(items),
                "views": sum(x["views"] for x in items),
                "weighted_avg_view_duration_sec": round(weighted_average(items, "avg_view_duration_sec"), 2),
                "weighted_avg_view_percentage": round(weighted_average(items, "avg_view_percentage"), 2),
            }

        if average_pct is not None and average_pct < 25:
            report["recommendations"].append(
                "The export's weighted average viewed percentage is under 25%. Keep the current two-per-day cadence, but prioritise the first 0.5–1.0 seconds and an earlier visible payoff."
            )
        if best_retention:
            top = best_retention[0]
            report["recommendations"].append(
                f"Use {top['story_family']} pacing as a reference: {top['title']} averaged "
                f"{top['avg_view_duration_sec']:.2f}s ({top['avg_view_percentage']:.1f}%) "
                f"across {top['views']} views. Recreate the structural principle, not the same gag."
            )
        if report["youtube_export_summary"]["views_not_in_listed_rows"] != 0:
            report["recommendations"].append(
                "The export total row differs from the sum of listed video rows. Keep the difference visible; do not treat the per-video list as a complete accounting of the channel total."
            )
        if impressions < 500:
            report["recommendations"].append(
                "Thumbnail impressions are limited for these Shorts. Do not optimise primarily for thumbnail CTR; prioritise Shorts-feed viewed-versus-swiped-away and average view duration."
            )

    # Existing per-video hook experiment CSV remains supported. Use view-weighted
    # averages only after a meaningful minimum sample for each style.
    by_hook = {style: [] for style in STYLES}
    by_scenario = {}
    for row in custom_rows:
        style = (row.get("hook_style") or "").strip()
        stayed = num(row, "viewed_vs_swiped_away_pct")
        views = num(row, "views") or 0
        if style in by_hook and stayed is not None and views > 0:
            by_hook[style].append({"stayed": stayed, "views": views})
        scenario = (row.get("scenario_id") or "unknown").strip()
        by_scenario.setdefault(scenario, []).append(row)

    for style, items in by_hook.items():
        report["hook_summary"][style] = {
            "videos": len(items),
            "views": sum(x["views"] for x in items),
            "view_weighted_stayed_to_watch_pct": round(
                sum(x["stayed"] * x["views"] for x in items) / sum(x["views"] for x in items), 2
            ) if items else None,
        }

    for scenario, items in by_scenario.items():
        metrics = {}
        for key in ("views", "viewed_vs_swiped_away_pct", "avg_view_percentage",
                    "avg_view_duration_sec", "likes", "shares", "subscribers_gained"):
            vals = [num(x, key) for x in items]
            vals = [v for v in vals if v is not None]
            if vals:
                metrics[key] = round(statistics.mean(vals), 2)
        report["scenario_summary"][scenario] = {"videos": len(items), "metrics": metrics}

    min_videos = 4
    min_views = 300
    eligible = all(
        len(by_hook[s]) >= min_videos and sum(x["views"] for x in by_hook[s]) >= min_views
        for s in STYLES
    )
    if eligible:
        means = {
            s: sum(x["stayed"] * x["views"] for x in by_hook[s]) / sum(x["views"] for x in by_hook[s])
            for s in STYLES
        }
        floor = min(means.values())
        weights = {s: round(max(0.15, means[s] - floor + 1.0), 3) for s in STYLES}
        HOOK_OUT.write_text(json.dumps({
            "minimum_samples_per_style": min_videos,
            "minimum_views_per_style": min_views,
            "sample_sizes": {s: len(by_hook[s]) for s in STYLES},
            "view_totals": {s: sum(x["views"] for x in by_hook[s]) for s in STYLES},
            "view_weighted_stayed_to_watch_pct": means,
            "weights": weights,
        }, indent=2), encoding="utf-8")
        report["recommendations"].append(
            "Hook weights updated using view-weighted stayed-to-watch data after the minimum per-style sample and view thresholds were met."
        )
    elif custom_rows:
        report["recommendations"].append(
            "Keep all three hook styles balanced. Do not auto-tune from fewer than four videos and 300 views per style."
        )

    recent_path = STATE / "latest_short_snapshot.json"
    if recent_path.exists():
        try:
            recent = json.loads(recent_path.read_text(encoding="utf-8"))
            views = int(recent.get("views", 0))
            stayed = float(recent.get("stayed_to_watch_pct", 0))
            if views > 0 and stayed > 0:
                report["recent_single_video_snapshot"] = {
                    "views": views,
                    "stayed_to_watch_pct": stayed,
                    "swiped_away_pct": recent.get("swiped_away_pct"),
                    "sample_warning": recent.get("sample_warning", "Single-video sample"),
                }
                if views < 500:
                    report["recommendations"].append(
                        f"Recent individual Short: {views} views and {stayed:.1f}% stayed-to-watch. Treat as an early signal, not a channel-wide baseline."
                    )
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            report["recommendations"].append("Recent one-video snapshot could not be parsed.")

    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
