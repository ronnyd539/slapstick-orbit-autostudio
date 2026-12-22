"""R5 originality guard adapted to Slapstick Orbit's current story engine.

Uses only the Python standard library. It evaluates the actual story beats and
history before producer.py reserves a story. Rejected candidates do not alter
history. Accepted stories are recorded through the existing record_episode()
path, so the existing workflow's episode_history.json persistence is retained.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Tuple

STOPWORDS = {
    "a", "an", "the", "to", "of", "and", "or", "for", "on", "in", "at",
    "as", "is", "it", "he", "his", "she", "they", "then", "with", "from",
    "by", "up", "down", "just", "one", "very", "this", "that", "was",
    "were", "be", "are", "we", "i", "you", "my", "your", "me", "him",
    "but", "so", "orbit", "little", "tiny", "really", "finally", "now",
}
BEAT_WEIGHTS = {
    "hook": 0.15,
    "setup": 0.15,
    "escalation": 0.25,
    "payoff": 0.30,
    "dialogue": 0.15,
}


def _tokens(value: str) -> List[str]:
    words = re.findall(r"[a-z0-9]+", str(value or "").lower())
    return [w for w in words if w not in STOPWORDS and len(w) > 1]


def _similarity(left: str, right: str) -> float:
    """Blend token overlap and sequence similarity to catch paraphrased repeats."""
    a = _tokens(left)
    b = _tokens(right)
    if not a or not b:
        return 0.0
    aset, bset = set(a), set(b)
    token_overlap = len(aset & bset) / max(1, len(aset | bset))
    seq = difflib.SequenceMatcher(None, " ".join(a), " ".join(b), autojunk=False).ratio()
    return 0.58 * token_overlap + 0.42 * seq


def _story_beats(item: Dict) -> Dict[str, str]:
    beats = item.get("beats")
    if isinstance(beats, dict):
        return {key: str(beats.get(key, "")) for key in BEAT_WEIGHTS}
    return {key: str(item.get(key, "")) for key in BEAT_WEIGHTS}


def _weighted_beat_similarity(candidate: Dict, previous: Dict) -> Tuple[float, Dict[str, float]]:
    current = _story_beats(candidate)
    old = _story_beats(previous)
    scores = {}
    available_weight = 0.0
    weighted_total = 0.0
    for beat, weight in BEAT_WEIGHTS.items():
        if current.get(beat) and old.get(beat):
            score = _similarity(current[beat], old[beat])
            scores[beat] = score
            weighted_total += score * weight
            available_weight += weight
    if available_weight:
        return weighted_total / available_weight, scores
    # Older history entries only have a flattened text field. Retain useful
    # protection for that legacy data until newer structured signatures accrue.
    return _similarity(candidate.get("voice_text", ""), previous.get("text", "")), scores


def _load_history(history_file: Path) -> Dict:
    path = Path(history_file)
    if not path.exists():
        return {"recent_scripts": [], "scenario_ids": [], "story_fingerprints": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError) as exc:
        raise RuntimeError(f"Cannot read episode history safely: {exc}") from exc
    if not isinstance(data, dict):
        raise RuntimeError("Episode history is not a JSON object; refusing originality check.")
    data.setdefault("recent_scripts", [])
    return data


def evaluate_candidate(candidate: Dict, history: Dict) -> Tuple[bool, List[str]]:
    """Return (accepted, reasons). Rules are intentionally conservative."""
    reasons: List[str] = []
    voice_lines = candidate.get("voice_lines") or []
    if len(voice_lines) != 6 or any(not str(line).strip() for line in voice_lines):
        reasons.append("story must contain six non-empty narration beats")
        return False, reasons

    scenario_id = str(candidate.get("scenario_id") or candidate.get("id") or "")
    action = str(candidate.get("action") or "")
    prop = str(candidate.get("prop") or "")
    title = str(candidate.get("title") or "")

    recent = [x for x in history.get("recent_scripts", []) if isinstance(x, dict)][-60:]
    recent_20 = recent[-20:]
    recent_12 = recent[-12:]

    # A 27-family rotation already exists in story_engine.py. This guard backs
    # it up so a scenario cannot recur too soon after a cycle wraps.
    if scenario_id and any(str(x.get("scenario_id", "")) == scenario_id for x in recent_20):
        reasons.append(f"scenario '{scenario_id}' appeared in the last 20 episodes")

    # Also catch the same prop/action combination even if someone later renames
    # a scenario ID without materially changing its physical gag.
    if action and prop and any(
        str(x.get("action", "")) == action and str(x.get("prop", "")) == prop
        for x in recent_12
    ):
        reasons.append(f"same prop/action combination '{prop}/{action}' appeared in the last 12 episodes")

    fingerprint = str(candidate.get("story_fingerprint") or "")
    if fingerprint and fingerprint in set(history.get("story_fingerprints", [])):
        reasons.append("exact story fingerprint already exists")

    for previous in recent:
        old_title = str(previous.get("title", ""))
        if title and old_title and _similarity(title, old_title) >= 0.90:
            reasons.append(f"title is too similar to recent episode '{old_title[:55]}'")
            break

        overall, beat_scores = _weighted_beat_similarity(candidate, previous)
        if overall >= 0.68:
            reasons.append(f"story-beat similarity {overall:.2f} is too high")
            break
        # A copied payoff plus a similar escalation often means the plot is the
        # same even when the hook/setup were rewritten.
        if beat_scores.get("payoff", 0) >= 0.84 and beat_scores.get("escalation", 0) >= 0.72:
            reasons.append("escalation and punchline are too similar to a recent story")
            break

    return not reasons, reasons


def choose_episode(
    make_episode: Callable[[str], Dict],
    slot_key: str,
    history_file: Path,
    max_attempts: int = 30,
) -> Dict:
    """Try multiple deterministic story candidates; never reserve rejected ones."""
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    history = _load_history(history_file)
    rejection_counts: Dict[str, int] = {}
    for attempt in range(max_attempts):
        candidate_slot = slot_key if attempt == 0 else f"{slot_key}|originality-candidate-{attempt}"
        candidate = make_episode(candidate_slot)
        accepted, reasons = evaluate_candidate(candidate, history)
        if accepted:
            candidate["originality"] = {
                "status": "passed",
                "attempts": attempt + 1,
                "max_attempts": max_attempts,
                "guard_version": "R5-adapted-1",
            }
            print(
                f"ORIGINALITY PASS: attempt {attempt + 1}/{max_attempts} | "
                f"scenario={candidate.get('scenario_id')} | "
                f"title={candidate.get('title')}",
                flush=True,
            )
            return candidate
        for reason in reasons:
            rejection_counts[reason] = rejection_counts.get(reason, 0) + 1
        print(
            f"ORIGINALITY HOLD: candidate {attempt + 1}/{max_attempts}: "
            + "; ".join(reasons),
            flush=True,
        )

    top_reasons = sorted(rejection_counts.items(), key=lambda item: item[1], reverse=True)[:5]
    summary = "; ".join(f"{count}x {reason}" for reason, count in top_reasons) or "no acceptable candidate"
    raise RuntimeError(
        f"Originality gate rejected all {max_attempts} candidates. "
        f"No episode was reserved or uploaded. Top reasons: {summary}. "
        "Add genuinely new scene families or beat concepts before retrying."
    )


def self_test() -> None:
    older = {
        "scenario_id": "cart_runaway",
        "action": "cart",
        "prop": "cart",
        "title": "The Shopping Cart Escape",
        "text": "Orbit went shopping. The cart rolled away. Orbit chased it. The cart stopped. Orbit slid past.",
        "beats": {
            "hook": "Orbit went shopping for one item.",
            "setup": "He puts the item in the cart and turns away.",
            "escalation": "The cart rolls away and Orbit chases it.",
            "payoff": "The cart stops but Orbit slides past.",
            "dialogue": "I found the express lane!",
        },
    }
    history = {"recent_scripts": [older], "story_fingerprints": ["already-used"]}
    duplicate = {
        "scenario_id": "cart_runaway", "action": "cart", "prop": "cart",
        "title": "The Shopping Cart Escape", "story_fingerprint": "already-used",
        "voice_lines": ["a", "b", "c", "d", "e", "f"],
        "voice_text": "Orbit goes shopping and the cart rolls away.",
        "hook": "Orbit went shopping for one item.",
        "setup": "He puts the item in the cart and turns away.",
        "escalation": "The cart rolls away and Orbit chases it.",
        "payoff": "The cart stops but Orbit slides past.",
        "dialogue": "I found the express lane!",
    }
    ok, reasons = evaluate_candidate(duplicate, history)
    assert not ok and reasons, "The duplicate cart story was not rejected"

    fresh = {
        "scenario_id": "museum_lasers", "action": "laser", "prop": "laser_grid",
        "title": "The Museum Sneeze Protocol", "story_fingerprint": "new-fingerprint",
        "voice_lines": ["Red beams flash.", "Orbit sees a display.", "He tiptoes to the case.",
                        "A sneeze triggers every sensor.", "The alarm draws his outline.", "That was a loud sneeze!"],
        "voice_text": "Red beams flash. Orbit sees a display. He tiptoes to the case. A sneeze triggers every sensor. The alarm draws his outline. That was a loud sneeze!",
        "hook": "Red beams flash.", "setup": "Orbit sees a display.",
        "escalation": "A sneeze triggers every sensor.", "payoff": "The alarm draws his outline.",
        "dialogue": "That was a loud sneeze!",
    }
    ok, reasons = evaluate_candidate(fresh, history)
    assert ok, f"A distinct museum story was rejected: {reasons}"
    print("ORIGINALITY SELF-TEST PASS: duplicate rejected; distinct concept accepted.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        print("R5 adapted originality guard. Use --self-test to run local checks.")
