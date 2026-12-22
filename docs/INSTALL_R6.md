# Slapstick Orbit R6 — Retention + Originality Upgrade

This is a small, reversible upgrade for the existing 2D Shorts repository.
It uses free Python standard-library code only; no paid API, new service, or new GitHub secret is required.

## What it changes

1. **Opening action:** The shopping-cart prop now moves during the first 0.72 seconds and Orbit reacts immediately. This fixes a visual/narration mismatch in the channel's best-performing story family. The existing chase timing is retained.
2. **Originality gate:** Up to 30 candidate scripts are checked before the selected story is reserved. The guard rejects repeated scenario IDs in the previous 20 episodes, repeated prop/action pairs in the previous 12, near-identical titles, and overly similar story beats. It logs why candidates were rejected.
3. **Structured history:** Future history records save hook, setup, escalation, payoff, dialogue, action, prop, and location, allowing stronger comparisons than title/voice-text matching alone.

## Deliberately unchanged

- The fixed Piper `en_US-ljspeech-medium` narrator.
- 20-second Short duration and 720x1280@24fps rendering.
- Existing two-per-day schedule.
- `PUBLISH_PRIVACY=private`.
- YouTube OAuth secrets, channel ID, upload/caption permissions, and upload logic.
- Existing GitHub workflow and free runner setup.

## Termux installation

First sync your repository and make a safety copy:

```bash
cd ~/storage/downloads/slapstick-orbit-autostudio
git status --short
git fetch origin
git pull --rebase origin main
```

Download this ZIP to your phone, then extract it to a temporary folder. Adjust the ZIP location if Android saved it in a different folder:

```bash
mkdir -p ~/orbit-r6-package
unzip -o ~/storage/downloads/Slapstick_Orbit_R6_Retention_Originality_Upgrade.zip -d ~/orbit-r6-package
```

Copy only the patch files into the repository and install:

```bash
mkdir -p scripts docs src
cp ~/orbit-r6-package/scripts/install_r6_retention_upgrade.py scripts/
cp ~/orbit-r6-package/src/originality_guard.py src/
cp ~/orbit-r6-package/docs/* docs/
python scripts/install_r6_retention_upgrade.py
```

## Validate before committing

```bash
python -m py_compile src/producer.py src/story_engine.py src/scene_engine.py src/originality_guard.py
python src/originality_guard.py --self-test
python src/self_test.py
git diff --check
git status --short
git diff --stat
```

Review the diff. The installer creates `backup-r6-retention-<UTC timestamp>/` before changing tracked source files. Do not delete that backup until the next GitHub Actions run passes.

Then commit and push:

```bash
git add src/producer.py src/story_engine.py src/scene_engine.py src/originality_guard.py scripts/install_r6_retention_upgrade.py docs/INSTALL_R6.md docs/RETENTION_EXPERIMENT_R6.md
git commit -m "Add retention-first opening and story originality gate"
git push origin main
```

If validation fails, do not push. The installer restores the source files automatically if its own install checks fail. The timestamped backup is available for manual restoration if a later validation fails.
