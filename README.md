# Slapstick Orbit AutoStudio (zero-subscription starter)

This repository creates **one original, procedurally animated stickman Short per workflow run**, adds a locally generated voiceover, and uploads it to YouTube through the official YouTube Data API.

## Important limitations
- This is a working **starter production pipeline**, not a guarantee of studio-quality animation or unlimited rendering.
- Blender renders a simple stylized 3D stick figure with a procedurally animated gag. The story engine uses original combinatorial templates; review quality and variety regularly.
- The GitHub Actions workflow is scheduled twice daily (13:00 and 15:00 UTC = 18:30 and 20:30 India time). GitHub scheduled runs can be delayed.
- GitHub-hosted runners have finite execution time and resource limits. If a render times out, reduce `FPS`, `SECONDS`, or resolution in `src/config.py`.
- Public repositories expose source code. **Never commit credentials.** Add them only as GitHub Actions secrets.
- GitHub Actions on public repositories is free for standard hosted runners, subject to GitHub policies and fair-use limits.
- YouTube API uploads require OAuth consent and a refresh token. YouTube API behavior and quotas can change. Two uploads/day are within the documented default upload quota.
- Uploading as `public` is requested by the workflow. Your channel/account settings or YouTube enforcement may still affect visibility.
- Do not use this to spam. Review analytics and pause the workflow if quality, originality, or audience feedback declines.

## Repository layout
- `src/producer.py`: creates a unique episode, runs Blender, generates voice, assembles MP4, uploads.
- `src/blender_scene.py`: Blender Python scene builder and animation.
- `src/youtube_upload.py`: official YouTube Data API upload.
- `.github/workflows/twice-daily.yml`: scheduled runs.
- `requirements.txt`: Python dependencies.

## Mobile-only setup

### A. Create the repository
1. Open https://github.com in Chrome on your phone and sign in.
2. Create a **public** repository named `slapstick-orbit-autostudio`.
3. Upload the files from this ZIP preserving the folder structure, or use GitHub's web editor to add them.
4. Open **Settings → Secrets and variables → Actions → New repository secret**.

### B. Create Google/YouTube API credentials
1. Open https://console.cloud.google.com/ and create a project named `Slapstick Orbit AutoStudio`.
2. Enable **YouTube Data API v3**.
3. Configure the OAuth consent screen. Use External if this is a personal Gmail account; add your Google account as a test user while the app is in Testing.
4. Create an OAuth Client ID of type **Web application**.
5. Add this authorized redirect URI: `https://developers.google.com/oauthplayground`.
6. Open https://developers.google.com/oauthplayground/
7. Click the gear icon. Enable **Use your own OAuth credentials**, then enter the OAuth Client ID and Client Secret.
8. In Step 1, enter this scope:
   `https://www.googleapis.com/auth/youtube.upload`
   Authorize the API and sign in to the channel that owns Slapstick Orbit.
9. Click **Exchange authorization code for tokens**. Copy the **refresh_token**. Keep it private.
10. Add these four GitHub repository secrets:
   - `YT_CLIENT_ID` = OAuth client ID
   - `YT_CLIENT_SECRET` = OAuth client secret
   - `YT_REFRESH_TOKEN` = refresh token
   - `YT_CHANNEL_ID` = your channel ID (optional safety check; see below)

OAuth consent/testing status can cause refresh-token expiry or reauthorization. In particular, an External OAuth app left in Testing can issue refresh tokens that expire after seven days for these scopes. For ongoing automation, configure the consent screen appropriately and complete any verification Google requires; otherwise be prepared to reauthorize. If uploads fail with `invalid_grant`, repeat the OAuth flow and replace the refresh token secret. Never paste tokens into chat or source files.

### C. Add GitHub Actions secrets
Repository → Settings → Secrets and variables → Actions:
- `YT_CLIENT_ID`
- `YT_CLIENT_SECRET`
- `YT_REFRESH_TOKEN`
- `YT_CHANNEL_ID` (optional; if set, the script verifies the authenticated channel matches)

### D. Enable scheduled workflow
1. Open the **Actions** tab.
2. Enable workflows if GitHub asks.
3. Open **Slapstick Orbit — twice daily**.
4. Choose **Run workflow** once for a test.
5. Check the run logs and the YouTube Studio app.
6. If successful, leave the workflow enabled. It runs at 18:30 and 20:30 India time (UTC 13:00 and 15:00).

## Manual run
Actions → Slapstick Orbit — twice daily → Run workflow.
The manual workflow defaults to Private for safe testing. Scheduled runs are always Public. The workflow creates one episode per run to avoid accidental bulk uploads.

## Safety and duplicate prevention
The workflow uses a date/slot-derived episode ID and stores published IDs in `state/published.json`. The workflow commits state after a successful upload. If an upload succeeds but the state commit fails, YouTube may contain the video while the state does not; check YouTube Studio before rerunning that same slot. The current story engine is a deterministic starter with a small library of original premises; expand the story library and add editorial review before treating it as a long-term channel studio.

## Customization
Edit `src/config.py`:
- `WIDTH`, `HEIGHT`, `FPS`, `SECONDS`
- `CHANNEL_NAME`
- `PUBLISH_PRIVACY` (default `public`)
- `CATEGORY_ID` (Entertainment = 24)

## Mobile editing
You do not need to edit on the phone for routine runs. Use GitHub Actions logs to monitor and YouTube Studio to review results. To stop automation, disable the workflow in Actions or remove its schedule.

## License
Starter source code: MIT. Blender, FFmpeg, espeak-ng and their dependencies retain their own licenses. Check each tool's license and attribution requirements before redistribution.
