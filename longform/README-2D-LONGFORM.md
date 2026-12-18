# Slapstick Orbit — Long-form 2D Studio Add-on

This is an **add-on**, not a replacement. It leaves the existing Shorts files and the `twice-daily.yml` workflow alone. It reuses the 15 action-led scenes, Orbit design, procedural sound effects, Pillow renderer, eSpeak voice and existing YouTube uploader.

## What this add-on does

- Produces a 10–15 minute episode from 30–45 story beats. Each beat is a 20-second animation using one existing action scenario.
- Renders a **1920×1080, 24 FPS, H.264 MP4** for standard YouTube long-form viewing.
- Preserves the existing 9:16 scene as a full-height centre stage and builds a deliberate widescreen composition around it: scene-matched blurred backdrop, story/chapter panels, scene number and captions.
- Adds US-English synthetic narration, scenario-matched procedural sound effects and one continuous original procedural music bed per episode.
- Checks story length, narration word count, all 15 visual scenarios, chapter order, repeated scenes, final resolution and audio before upload.
- Starts uploads as **private** by default. The workflow lets you choose private, unlisted or public for each manual run.
- Stores long-form upload history separately in `state/longform_published.json`. It does not alter the Shorts history.

## Honest quality boundary

This is a procedural 2D cartoon studio built around your existing engine. It is not hand-drawn frame-by-frame animation, a human voice actor, or a paid studio renderer. Orbit remains the only visible character. The long-form format makes the existing portrait action scenes work in a designed 16:9 layout; it does not magically turn the 15 existing action rigs into 45 brand-new hand-drawn scenes. A stronger visual library can be added later without changing the Shorts pipeline.

## Required existing files and secrets

The repository must already contain the source files from your current working ZIP, especially:

- `src/story_engine.py`
- `src/scene_engine.py`
- `src/audio_engine.py`
- `src/youtube_upload.py`
- `src/self_test.py`
- `requirements.txt`

The workflow reuses these existing GitHub repository secrets:

- `YT_CLIENT_ID`
- `YT_CLIENT_SECRET`
- `YT_REFRESH_TOKEN`
- `YT_CHANNEL_ID`

Do not paste credentials into `story.json`, source code, Termux commands, or Git commits.

## Android / Termux installation

First download `Slapstick_Orbit_Longform_Upgrade.zip` to your Android Downloads folder. In Termux:

```bash
cd ~/storage/downloads
ls -lh Slapstick_Orbit_Longform_Upgrade.zip
unzip -o Slapstick_Orbit_Longform_Upgrade.zip -d orbit-longform-addon
cd ~/storage/downloads/slapstick-orbit-autostudio
```

Sync before adding files. If Git reports conflicts, stop and resolve them before continuing:

```bash
git fetch origin
git pull --rebase origin main
```

Make a local backup of the files that are already working before copying anything:

```bash
BACKUP="../slapstick-orbit-backup-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP"
cp -a src "$BACKUP/src"
cp -a .github/workflows "$BACKUP/workflows"
echo "Backup saved at: $BACKUP"
```

Copy only the new files. The `cp -n` and `[ -f ... ]` checks avoid overwriting existing long-form scripts, skills, or a story you have already created:

```bash
cp -n ~/storage/downloads/orbit-longform-addon/src/longform_producer.py src/
mkdir -p .github/workflows longform state
cp -n ~/storage/downloads/orbit-longform-addon/.github/workflows/longform-studio.yml .github/workflows/
cp -n ~/storage/downloads/orbit-longform-addon/longform/GEMINI-LONGFORM-PROMPT.txt longform/
cp -n ~/storage/downloads/orbit-longform-addon/longform/README-2D-LONGFORM.md longform/
[ -f longform/story.json ] || cp ~/storage/downloads/orbit-longform-addon/longform/story.json longform/story.json
[ -f state/longform_published.json ] || printf '{"episodes": {}, "fingerprints": []}\n' > state/longform_published.json
```

Check the new files and the unchanged Shorts files:

```bash
python src/self_test.py
python src/longform_self_test.py
git status --short
git diff --check
```

The existing self-test should still report 1,000 unique story fingerprints, 15/15 scenarios and 15/15 scene renders. Then commit and push only the new add-on files (do not stage unrelated deletions or backup changes):

```bash
git add src/longform_producer.py .github/workflows/longform-studio.yml longform/GEMINI-LONGFORM-PROMPT.txt longform/README-2D-LONGFORM.md longform/story.json state/longform_published.json
git diff --cached --stat
git commit -m "Add separate Slapstick Orbit long-form 2D studio"
git push origin main
```

If you already have your own `longform/story.json`, the copy command preserves it. Make sure it follows the JSON schema and checks in the Gemini prompt.

## Create a fresh episode with Gemini manually

This workflow does **not** call Gemini or any paid text-generation API. That avoids the earlier API-capacity problem and keeps the production workflow free.

1. Open `longform/GEMINI-LONGFORM-PROMPT.txt` in your editor and copy its complete contents.
2. Paste it into Gemini and ask it to create a new episode with a fresh central idea. Gemini must return JSON only.
3. Check that it returned 30–45 scenes, all 15 scenario IDs, 28–42 narration words per scene, and exactly three chapters.
4. Replace the contents of `longform/story.json` with the generated JSON. Keep `episode_id` unique, for example `orbit-mystery-package-002`.
5. Save, then commit and push the changed story file:

```bash
git add longform/story.json
git diff --cached --check
git commit -m "Add next Orbit long-form story"
git push origin main
```

A starter story is included so you can test the pipeline before writing your own.

## Run from GitHub Actions

1. Open your GitHub repository in a browser.
2. Tap **Actions**.
3. Select **Slapstick Orbit — Long-form 2D Studio**.
4. Tap **Run workflow**.
5. For the first run, keep visibility set to **private**.
6. Start the run and open its job log to follow each scene render and quality gate.
7. When complete, open the uploaded private video in YouTube Studio and review the full result before changing visibility.

The workflow also saves the rendered MP4 as a GitHub Actions artifact for seven days. A long-form render is heavier than a Short, so it can take considerably longer and uses more runner time.

## Make the video public

After watching the full private result and checking narration, sync, sound levels, title and video framing, change that existing video's visibility to **Public** in YouTube Studio. Do not rerun the same `episode_id` just to change visibility: the duplicate-prevention check will correctly stop it. Choose `public` in Actions only for a new episode you have already reviewed and intend to publish immediately. A failed workflow after a successful YouTube upload must not be blindly rerun: check the channel first, because a network failure can occur after YouTube has accepted the video but before the Git history commit completes.

## Quality rules for every story

- 30–45 scenes = 10–15 minutes.
- Each scene is exactly 20 seconds.
- Every scene narration is 28–42 words; optional Orbit line is 12 words or fewer.
- Include all 15 supported `scenario_id` values at least once; no one scenario more than three times; no same scenario back-to-back.
- Exactly three ordered chapters: 1, 2 and 3. Keep each chapter title consistent.
- A scene's narration must fit its actual visual action. Do not ask the existing renderer to show props or characters it does not have.
- Keep Orbit as the only character.

## Important notes

- The current renderer is 24 FPS, so this add-on keeps 24 FPS for visual consistency and render cost.
- Do not change the existing `src/config.py`, `src/producer.py`, `src/scene_engine.py`, or `twice-daily.yml` just to make long videos.
- The long-form upload history is separate from Shorts. Exact repeated story JSON is rejected; each new episode also needs a new `episode_id`.
- The upload visibility default is private. The choice in Actions is explicit for every run.
