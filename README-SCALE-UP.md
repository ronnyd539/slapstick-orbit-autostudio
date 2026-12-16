# Slapstick Orbit V4 — Scalable Cartoon Studio

This upgrade is built from the existing Slapstick Orbit Premium GitHub project. It keeps the orange mascot pose artwork, YouTube OAuth uploader and two-run daily workflow, while improving framing, pose transitions, lighting grades, story variation and failure checks.

## What it does

- Uses the same orange Orbit mascot across all episodes (15 transparent pose assets).
- Uses a detailed illustrated park background with five pre-rendered lighting grades.
- Adds pose crossfades, a larger on-screen mascot, squash/stretch, motion trails, soft contact shadows, camera drift and impact camera bumps.
- Supports 12 visual gag types already drawn by the renderer: pizza drone, selfie, banana, snack, umbrella, remote, bench, balloon, skateboard, squeaky toy, hat and traffic cone.
- Generates US-English narration using offline `espeak-ng` and original synthetic music/SFX.
- Renders 18-second, 24-FPS vertical scenes at 720x1280, then encodes the final MP4 at 1080x1920.
- Validates video/audio streams, dimensions and duration before upload.
- Uses existing `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`, and `YT_CHANNEL_ID` GitHub Actions secrets.
- Preserves the existing published-video history; do not replace `state/published.json`.

## Script volume (important)

The story engine has a theoretical cross-product of **138,240,000,000 combinations** of authored hooks, park settings, moods, gag premises, setups, action beats, twists, punchlines, titles and caption choices.

That is a large combinatorial template pool, **not literally infinite original writing** and not a guarantee that every generated combination is equally funny or publishable. The code avoids recently used story signatures (the last 120 published records) and generates a new deterministic script for each run slot.

Generate a local bank of 250 scripts (no upload):

```bash
python src/story_engine.py 250 work/scripts-250.jsonl
```

Generate up to 10,000 scripts per command. Review the scripts before using them in bulk. Expand the authored gag/action/punchline pools as the channel develops.

## Upload limits and safe publishing

There is no legitimate “unlimited upload” mode. The default YouTube Data API project has a dedicated `videos.insert` bucket of 100 uploads per day, and YouTube also applies a separate channel-level daily upload limit that can vary by channel and region. These limits can stop uploads before the API bucket is used up.

The included workflow targets **two uploads per day**, not a flood of uploads:
- 18:47 India Standard Time
- 20:47 India Standard Time

Manual workflow dispatches are forced to Private. Scheduled uploads are Private unless the repository Actions variable `PUBLISH_PRIVACY` is deliberately set to `public`.

YouTube's monetization and spam rules warn against repetitive, mass-produced, low-value videos. More scripts do not automatically mean more good videos. Keep each episode's central situation, sequence, visual gag and payoff meaningfully different; check the output and analytics.

## Rendering / quality caveats

- This is illustrated 2.5D cut-out animation using 15 prepared mascot poses, animated props, camera movement, transitions, particle accents and a detailed background plate. It is not full hand-drawn animation at every frame or an AI video-generation service.
- The output is encoded at 1080x1920 after the scene is rendered at 720x1280. Upscaling does not create native 1080 source detail.
- Voice is synthetic US English from `espeak-ng`, not a human voice actor.
- The current visual library is park-focused. Gag variants can change, but the scenery is still the same core park plate with lighting/camera variation. Add more authored background plates to expand location diversity.
- Render time depends on GitHub runner availability and workload. The workflow is set for 50 minutes; GitHub-hosted jobs have a six-hour hard execution limit.
- Public GitHub repositories can use standard GitHub-hosted runners without a paid runner charge, but GitHub Actions and storage/rate limits still apply.

## Safe Android / Termux installation

### 1. Extract the upgrade ZIP

Download `Slapstick_Orbit_V4_Scalable_Studio.zip` to Android Downloads. In Termux:

```bash
cd ~/storage/downloads
unzip -o Slapstick_Orbit_V4_Scalable_Studio.zip -d orbit-v4
```

### 2. Open the existing repository and back up

```bash
cd ~/storage/downloads/slapstick-orbit-autostudio
mkdir -p backup-v4
cp -r src assets tests .github backup-v4/
```

### 3. Synchronize before copying

GitHub Actions may have updated `state/published.json`. Run:

```bash
git status
git fetch origin
git pull --rebase origin main
```

If `git status` shows uncommitted work or the rebase reports conflicts, stop and resolve those first. Never use `git push --force`.

### 4. Copy the code and artwork

```bash
cp -r ~/storage/downloads/orbit-v4/src/. src/
cp -r ~/storage/downloads/orbit-v4/assets/. assets/
cp -r ~/storage/downloads/orbit-v4/tests/. tests/
cp ~/storage/downloads/orbit-v4/requirements.txt .
cp ~/storage/downloads/orbit-v4/.github/workflows/twice-daily.yml .github/workflows/twice-daily.yml
cp ~/storage/downloads/orbit-v4/README-SCALE-UP.md .
```

**Do not copy a `state/published.json` from the ZIP.** The patch intentionally does not contain one. Keep your live one.

### 5. Commit and push

```bash
git add src assets tests requirements.txt .github/workflows/twice-daily.yml README-SCALE-UP.md
git commit -m "Upgrade Slapstick Orbit scalable illustrated studio V4"
git pull --rebase origin main
git push origin main
```

If `nothing to commit` appears, run `git status` and check that the copy paths are correct. If Git reports conflicts, stop and ask for help; do not force-push.

## Test on GitHub

1. Open repository → Actions.
2. Select **Slapstick Orbit — Premium Illustrated Shorts**.
3. Tap **Run workflow** on branch `main`.
4. Keep visibility as Private.
5. Check the `produce-and-publish` job.
6. Download the run artifact from the Artifacts section; it is retained for 3 days.
7. Review the MP4 and YouTube Studio Private upload before making scheduled uploads public.

## Public publishing (only after approval)

Open repository Settings → Secrets and variables → Actions → Variables:
- Name: `PUBLISH_PRIVACY`
- Value: `public`

This affects scheduled runs. Manual runs remain Private. Set the variable back to `private` or delete it to pause public publishing.

## Secrets

Do not change or expose the existing four GitHub Actions secrets. No credentials are included in this upgrade:
- `YT_CLIENT_ID`
- `YT_CLIENT_SECRET`
- `YT_REFRESH_TOKEN`
- `YT_CHANNEL_ID`
