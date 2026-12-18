# Slapstick Orbit Gemini Long-form Studio

Generates original 10–15 minute Orbit scripts and detailed 2D storyboards. It is a script generator, **not** a 10–15 minute video renderer or YouTube uploader.

## Output
- 12–16 scenes, 600–900 seconds total
- 1,250–1,950 spoken words
- Cold open, three escalations, midpoint reversal, climax, punchline
- US-English narration and Orbit dialogue
- Action beats, props, backgrounds, camera, SFX and continuity notes
- Markdown and JSON outputs
- Recent-episode history and near-duplicate title/logline rejection

## Gemini limits
Gemini is not unlimited. Gemini Apps have compute-based usage caps; Gemini API projects have model-specific rate quotas. This tool uses retries for transient 429/503 errors, but cannot bypass quotas. See:
- https://support.google.com/gemini/answer/16275805
- https://ai.google.dev/gemini-api/docs/rate-limits

## Setup
1. Merge this package into the root of your existing repository. Do not replace your Shorts workflow, `src/`, existing `requirements.txt`, current state files or YouTube secrets.
2. Create a Gemini API key at https://aistudio.google.com/app/apikey
3. GitHub repo → Settings → Secrets and variables → Actions → New repository secret.
4. Name it `GEMINI_API_KEY` and add your key. Never commit the key or paste it into chat.
5. Open Actions → Gemini Long-form Orbit Script Studio → Run workflow.
6. Choose a theme or leave blank, select a model available to your API project, and run.
7. Scripts are saved in `longform/episodes/` as Markdown and JSON. History is saved in `longform/episode_history.json`.

## Model
Default is `gemini-3.5-flash-lite` as a cost-conscious choice. `gemini-3.8-flash` is an optional selection only if it appears as available to your API project. Check https://aistudio.google.com/rate-limit and the current official model list.

## Video production
These scripts include an animation-ready storyboard, but the current short-form renderer does not automatically render 10–15 minute episodes. A separate long-form renderer must consume the scene JSON and assemble shots, narration, sound effects and music. Do not point the Shorts workflow at these scripts.
