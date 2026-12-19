# shorts-studio

This repository makes the "Curious Mechanics" YouTube Shorts: Blender scenes, an Andrew narration, an edit layer and gates in
code, rendered in CI.

Before any work, read:

1. `docs/claude-working-method.md`: how to talk to the owner, the order of work, how things get checked, mistakes already paid
   for.
2. `docs/episode-production-guide.md`: every production step in order, with commands. Follow it step by step.
3. `docs/episode-playbook.md`: the episode rules and checklists.
4. The current episode's handoff note in `docs/episodes/` (now `docs/episodes/ep65-handoff.md`).

The rules that matter most:

- Talk to the owner in short Korean messages, conclusion first, times in KST.
- Every topic is a curious part inside a car (owner, 2026-12-18: "자동차 속 신기한 부품"): one real part of a car or truck,
  what it does and why it is built that way. Not road hardware, not driving advice, not a crash on its own.
- Frame 1 is the event's peak, and the last shot loops into it.
- 45-55 s, never over 60 s. Problem → fix → new problem. From EP.71 (owner, 2026-12-19): the title's payoff lands in the last 30 %
  after the chain builds to it, each explained part gets a short "That's the <part>." line, and a domino-chain episode may run
  1-2 min with the owner's go-ahead (`hook_gate.script_rule`, `length_rule(extended=True)`; docs/episode-playbook.md section 2).
- No parts clipping through each other; nothing crude.
- No floating parts (owner, 2026-12-19): every part touches its parent, support or neighbour's contact face; only a declared moving
  clearance is allowed. From EP.71 the renderer has `contact_check` (benchmarks/part_contact.py) and the no_floating gate passes.
- Never say "fixed" without a render that shows it.
- Say what was checked and what nobody has done yet (full playback, listening).
- The owner uploads; never upload or post.
- Keep the owner's personal details out of outside requests.
