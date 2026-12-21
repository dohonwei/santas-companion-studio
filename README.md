# Santa's Companion Studio

Hire a companion avatar agent that turns a creator's idea into a ready-to-post
short-video plan and script.

Built for **Merry Shipmas** (Fetch.ai "Hire Your Next Agent" track + Shelled AI Power-Up).

- `agent.py` — the ASI:One / Agentverse Chat Protocol agent. Give it one raw
  idea; it returns 3 hooks, a timed 30-45s voiceover script, a Live2D avatar
  cue sheet, a ready-to-paste caption with hashtags, and a posting checklist.
  It upgrades its pack with the ASI:One model and falls back to a built-in
  generator so it never returns empty-handed.
- `index.html` — public demo page mirroring the same job in the browser:
  https://dohonwei.github.io/santas-companion-studio/
  Tone/length controls, regenerate-hooks-only, copy whole pack or copy each
  section (hooks / script / caption / checklist) separately. Hooks and script
  lines are built from a short subject + topic phrase extracted from the idea,
  not by pasting the whole sentence.
