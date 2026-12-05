# 5. Rule evolution

The most expensive thing in AI video is not credits but making the same mistake twice. This pipeline turns every director note into a rule.

## What a rule looks like

Each rule in `rules/rules.json` has:

- `scope`: blockout, keyframe, generation prompt, generation workflow, image editing or finishing
- `severity`: `error` must be followed and blocks submission; `warn` is a reminder
- `title`, `reason`, `fix`: the rule in one sentence, why, and how
- `pattern` (optional): a regex; if it appears in a prompt, `wap check` reports it

## Adding a rule

```bash
python -m wap learn \
  --title "Don't describe off-screen people" \
  --scope h3_prompt --severity error \
  --reason "When an off-screen person is described, the model draws them into the frame" \
  --fix "Describe only people visible in this shot" \
  --pattern "(?i)off-?screen"
```

Adding a rule regenerates `docs/rules.md` and the must-follow list in `AGENTS.md`.

## Working with an AI assistant

`AGENTS.md` is the entry point for AI coding assistants. Have the assistant read it before each session. When the director gives a note in plain language, the assistant calls `wap learn`; the director never has to type commands.

## Writing good rules

- State checkable facts, not feelings. "The glove shatters on the very frame the fist touches the palm" is more useful than "make the hit feel stronger".
- Put the concrete failure in `reason`; it helps decide later whether the rule still applies.
- Add a `pattern` whenever a rule can be checked by regex. The more rules are automated, the less depends on memory.
