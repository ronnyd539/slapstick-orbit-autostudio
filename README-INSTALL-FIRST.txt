SLAPSTICK ORBIT — LONG-FORM 2D STUDIO ADD-ON

This ZIP adds a separate 10–15 minute 16:9 YouTube production workflow to your existing Slapstick Orbit repository.

IMPORTANT:
- It does not replace or edit your current Shorts producer or twice-daily workflow.
- It reuses the existing src/story_engine.py, src/scene_engine.py, src/audio_engine.py and src/youtube_upload.py files from your current project.
- It needs the same YouTube GitHub Actions secrets already used by your Shorts workflow.
- It does not call Gemini or any paid generation API. Use the included longform/GEMINI-LONGFORM-PROMPT.txt manually to create new stories.
- The included starter story is 30 scenes (10 minutes), with all 15 existing actions used twice.
- First upload should be PRIVATE so you can review it.

START HERE:
1. Read longform/README-2D-LONGFORM.md.
2. Follow its Android/Termux installation commands exactly.
3. Keep your existing longform scripts/skills; the instructions use non-overwriting copy commands.
4. Run the two self-tests.
5. Push the add-on, then run the new workflow from GitHub Actions.

The package is an add-on, not a full replacement repository. Do not replace your whole project with this ZIP.
