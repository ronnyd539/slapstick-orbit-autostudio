# Slapstick Orbit — Godot Cartoon Studio (free, cloud-rendered)

This is a **manual private-test upgrade** for the existing `ronnyd539/slapstick-orbit-autostudio` repository. It is designed for Android/Termux control, while the actual rendering runs on a GitHub-hosted Linux runner.

## What this adds

- Godot 4.7.2 Movie Maker renderer, using a real X11 window under Xvfb (not `--headless` for the actual capture).
- The existing V4 orange mascot artwork: 15 transparent pose images.
- A detailed illustrated park background.
- Gag-specific props and camera movement in a Godot 2D/2.5D scene.
- The existing large combinatorial story engine from V4, kept in `studio/story_engine.py`.
- US English Piper TTS (`en_US-ljspeech-medium`) with a local eSpeak NG fallback.
- Procedurally synthesized music and original foley tones; no third-party sound samples.
- FFmpeg audio mix, MP4 encoding and strict output validation.
- Existing `src/youtube_upload.py`, YouTube OAuth secrets, and `state/published.json` are reused, not overwritten.
- Manual workflow only; first upload is always Private.

## Honest limits

- This is illustrated 2D/2.5D cut-out animation using 15 mascot poses, camera movement and layered scene effects. It is not frame-by-frame hand-drawn animation or an unlimited AI video model.
- Godot and this project are free/open-source, but GitHub Actions capacity, YouTube API quotas, channel upload limits, and free cloud-runner policies still apply.
- `--write-movie` uses Godot's built-in AVI MovieWriter. The workflow then uses FFmpeg to encode a web-ready MP4. Godot documents Movie Maker mode and its AVI/OGV writers here: https://docs.godotengine.org/en/stable/tutorials/animation/creating_movies.html
- The engine uses the public-domain en_US-ljspeech voice model. Piper's own documentation says voice model licenses are separate from the Piper engine license; the model card is downloaded and saved with the voice. Review voice rights if you use another model.
- The included workflow has not been run against your live GitHub/YouTube account. Its Python tests are local; the first cloud render is the integration test.

## Install from Android / Termux

### 1. Download and extract this ZIP

Save the ZIP in Android Downloads, then run:

```bash
cd ~/storage/downloads
unzip -o Slapstick_Orbit_Godot_Studio.zip -d godot-studio-upgrade
```

### 2. Open your existing repository and synchronize

```bash
cd ~/storage/downloads/slapstick-orbit-autostudio
git status
git fetch origin
git pull --rebase origin main
```

If `git status` shows uncommitted changes or `git pull --rebase` reports a conflict, stop and resolve that first. Do not force-push.

### 3. Back up current production files

```bash
mkdir -p backup-godot-studio
cp -r src .github state assets backup-godot-studio/
```

### 4. Copy the new studio files

```bash
cp -r ~/storage/downloads/godot-studio-upgrade/godot_studio .
cp -r ~/storage/downloads/godot-studio-upgrade/studio .
cp -r ~/storage/downloads/godot-studio-upgrade/tests .
cp ~/storage/downloads/godot-studio-upgrade/.github/workflows/godot-studio-test.yml .github/workflows/
cp ~/storage/downloads/godot-studio-upgrade/README-GODOT-STUDIO.md .
```

The package intentionally does **not** replace `src/youtube_upload.py`, `src/story_engine.py`, `requirements.txt`, or `state/published.json`.

### 5. Commit and push

```bash
git add godot_studio studio tests .github/workflows/godot-studio-test.yml README-GODOT-STUDIO.md .gitignore
git commit -m "Add Godot cartoon studio private test"
git pull --rebase origin main
git push origin main
```

If there is a conflict, stop and share the error output. Do not run `git push --force`.

## Run the first private test

1. Open `https://github.com/ronnyd539/slapstick-orbit-autostudio/actions`.
2. Select **Slapstick Orbit — Godot Studio (Private Test)**.
3. Tap **Run workflow** on branch `main`.
4. The workflow installs Godot 4.7.2, Xvfb, Mesa, FFmpeg, Piper and eSpeak NG.
5. It renders one 18-second episode, creates voice and sound, validates the MP4, and uploads it as **Private** using the existing secrets.
6. It saves the new video ID in `state/published.json` and attaches the MP4 as a seven-day Actions artifact.

Required existing GitHub Actions secrets:

- `YT_CLIENT_ID`
- `YT_CLIENT_SECRET`
- `YT_REFRESH_TOKEN` (must include `youtube.upload` and `youtube.readonly`)
- `YT_CHANNEL_ID`

No new secrets are required.

## Important: do not enable two schedules yet

Your repository may still have an older scheduled workflow. Keep it from publishing while we validate the new Godot render. This package adds a **manual-only** workflow. After the private test looks good, retire/disable the old scheduled workflow and then add a single schedule for this new workflow. Never run two publishing schedules in parallel.

## Make a batch of scripts

The included story engine can create a large bank of original template-based scripts without a paid AI API:

```bash
python studio/story_engine.py 250 work/scripts-250.jsonl
```

The combinations are built from authored hooks, locations, gags, setups, actions, twists, punchlines and titles. This is large variety, not literally infinite or automatically human-quality writing.

## Voice license

The workflow downloads `en_US-ljspeech-medium` and its `MODEL_CARD` from the Piper voice repository. Piper's voice documentation lists the LJSpeech English voice as public domain; keep the `MODEL_CARD` with the model and re-check the model card if changing voices:
https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md

## References

- Godot official Movie Maker documentation: https://docs.godotengine.org/en/stable/tutorials/animation/creating_movies.html
- Godot 4.7.2 release: https://github.com/godotengine/godot/releases/tag/4.7.2-stable
- Piper voice licensing: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md
- Piper commercial-use voice list: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md
- YouTube `videos.insert`: https://developers.google.com/youtube/v3/docs/videos/insert

## Optional: switch to twice-daily scheduling after approval

The ZIP also contains `templates/godot-studio-schedule.yml`. Do not place it in `.github/workflows` yet. After the manual private render succeeds and the output is approved:

1. Disable the old `Slapstick Orbit — twice daily` workflow so two schedules cannot publish simultaneously.
2. Copy `templates/godot-studio-schedule.yml` to `.github/workflows/godot-studio-schedule.yml`.
3. Commit and push that file.
4. Keep the repository Actions variable `PUBLISH_PRIVACY` unset or set to `private` until you're ready. To make scheduled uploads public, set `PUBLISH_PRIVACY=public` in Settings → Secrets and variables → Actions → Variables.

The schedule runs at 18:30 and 20:30 India time (13:00 and 15:00 UTC). GitHub may delay scheduled workflow starts.
