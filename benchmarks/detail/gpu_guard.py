"""The graphics card's rule for a renderer (EP.81+): take the card, take it again after every reset, and end the run when there is none.

EP.74's film was traced on the CPU of a rented machine: build() starts with bpy.ops.wm.read_factory_settings(), which puts Cycles'
preferences back to "no card", and what had been chosen before was gone without a word. Since then a renderer
- calls guard_after_reset(sc) as the last thing in build(), after everything that sets the CPU (wheel_set.render_setup does);
- calls force_gpu(sc) again in main(), whatever the profile, and
- with --require-gpu gives what that found to require_gpu(), before the first frame.
check_renderer_gpu_order(source) reads a renderer's source and says where it breaks this; a test can run it without Blender.

force_gpu, require_gpu and device_record are EP.79's (benchmarks/synchronizer/render_sync_film.py), so that the next film need not copy
them again. Importable without Blender: bpy is only touched inside a function, and only when no preferences are given."""

from __future__ import annotations

import ast

from benchmarks.detail.params import pick_device, require_cards

KINDS = ("OPTIX", "CUDA")


def _cycles(preferences):
    if preferences is None:
        import bpy

        preferences = bpy.context.preferences
    return preferences.addons["cycles"].preferences


def force_gpu(sc, preferences=None, prefer=KINDS) -> list[str]:
    """Traces the scene on the graphics card, OptiX first, then CUDA; the CPU's own cores stay out of it. Returns the cards' names; none
    (and the scene as it was) on a machine without one. Call it again after anything that reads Blender's settings anew."""
    addon, found = _cycles(preferences), {}
    for kind in prefer:
        try:
            found[kind] = [d for d in addon.get_devices_for_type(kind) if d.type == kind]
        except (TypeError, ValueError):  # (a Blender built without it)
            continue
    kind = pick_device([(d.name, d.type) for cards in found.values() for d in cards], prefer)
    if kind is None:
        return []
    addon.compute_device_type = kind
    for d in addon.devices:
        d.use = d.type == kind
    sc.cycles.device = "GPU"
    return [d.name for d in found[kind]]


def require_gpu(cards) -> list[str]:
    """--require-gpu: the cards force_gpu found, or the end of the run (SystemExit, exit code 1), before the first frame."""
    return require_cards(cards)


def card_problems(sc, preferences=None) -> list[str]:
    """Why the next frame would not be traced on a card, read back from Blender itself (empty: it will be)."""
    addon, out = _cycles(preferences), []
    if sc.cycles.device != "GPU":
        out.append(f"the scene's device is {sc.cycles.device}")
    if addon.compute_device_type not in KINDS:
        out.append(f"Cycles' preferences say {addon.compute_device_type}")
    if not any(d.use and d.type == addon.compute_device_type for d in addon.devices):
        out.append("no card is switched on")
    return out


def guard_after_reset(sc, preferences=None, require: bool = False) -> list[str]:
    """The last line of a build() that began with read_factory_settings(): takes the card again and reads back that it stuck. Returns the
    cards; [] on a machine without one (require=True: the end of the run)."""
    cards = force_gpu(sc, preferences)
    if cards and (wrong := card_problems(sc, preferences)):
        raise RuntimeError("a card was found and not kept: " + "; ".join(wrong))
    return require_gpu(cards) if require else cards


def device_record(ctx) -> dict:
    """What the frames of this run were traced on, for the render's report."""
    cy = ctx["sc"].cycles
    return dict(profile=ctx.get("profile", "quality"), device=cy.device, cards=ctx["cards"], denoiser=cy.denoiser, noise_threshold=round(cy.adaptive_threshold, 5),
                adaptive_min_samples=cy.adaptive_min_samples)


# ---------------------------------------------------------------- reading a renderer's source

RESETS = ("read_factory_settings", "read_homefile", "open_mainfile")  # they put Cycles' preferences back
FORCES = ("force_gpu", "guard_after_reset")
REQUIRES = ("require_gpu", "require_cards")
SETS_CPU = ("render_setup",)  # wheel_set.render_setup: sc.cycles.device = "CPU"
DRAWS = ("render_frame",)  # realism/look.render_frame; bpy.ops.render.render is found by itself


def _name(call: ast.Call) -> str:
    f = call.func
    return f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")


def _steps(body, sure=True):
    """What a function does, in order: (node, whether it is done every time). A function inside it is only written there, not done."""
    for s in body:
        if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        blocks = [getattr(s, k) for k in ("body", "orelse", "finalbody") if getattr(s, k, None)] + [h.body for h in getattr(s, "handlers", [])]
        heads = [s] if not blocks else [n for n in ast.iter_child_nodes(s) if isinstance(n, (ast.expr, ast.withitem))]
        for h in heads:
            for n in sorted((n for n in ast.walk(h) if isinstance(n, (ast.Call, ast.Assign))), key=lambda n: (n.end_lineno, n.end_col_offset)):
                yield n, sure
        for k, b in enumerate(blocks):
            always = isinstance(s, ast.With) or (isinstance(s, ast.Try) and k == 0)
            yield from _steps(b, sure and always)


def _sets_cpu(n) -> bool:
    if isinstance(n, ast.Call):
        return _name(n) in SETS_CPU
    return isinstance(n.value, ast.Constant) and n.value.value == "CPU" and any(isinstance(t, ast.Attribute) and t.attr == "device" for t in n.targets)


def _reach(functions, first) -> set:
    """The functions that do something themselves (first) or through another one of this source."""
    out = {f for f, steps in functions.items() if any(first(n) for n, _ in steps)}
    while True:
        more = {f for f, steps in functions.items() if any(isinstance(n, ast.Call) and _name(n) in out for n, _ in steps)} - out
        if not more:
            return out
        out |= more


def check_renderer_gpu_order(source_text: str) -> list[str]:
    """Where a renderer's source would lose the graphics card, or go on without one (empty: nowhere).

    - a function that resets Blender's settings takes the card again after that, after everything that sets the CPU, and every time;
    - main() takes it again after the build, every time, and keeps what it found;
    - there is a --require-gpu, and main() acts on it after the last taking and before the first frame.
    It reads the order of the lines, not what they do at run time: card_problems() and the render's own record are for that."""
    tree = ast.parse(source_text)
    functions = {n.name: list(_steps(n.body)) for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    is_ = lambda names: lambda n: isinstance(n, ast.Call) and _name(n) in names  # noqa: E731
    force, out = is_(FORCES), []
    resets = _reach(functions, is_(RESETS))
    draws = _reach(functions, lambda n: is_(DRAWS)(n) or (isinstance(n, ast.Call) and ast.unparse(n.func).endswith("ops.render.render")))
    for name, steps in functions.items():
        off = [i for i, (n, _) in enumerate(steps) if is_(RESETS)(n) or _sets_cpu(n)]
        if name == "main" or not any(is_(RESETS)(n) for n, _ in steps):
            continue
        last = steps[off[-1]][0]
        again = [sure for n, sure in steps[off[-1] + 1:] if force(n)]
        what = _name(last) if isinstance(last, ast.Call) else "the CPU is set"
        if not again:
            out.append(f"{name}(), line {last.lineno}: after {what} nothing takes the card again")
        elif not any(again):
            out.append(f"{name}(), line {last.lineno}: after {what} the card is only taken again under a condition")
    if not any(isinstance(n, ast.Call) and _name(n) == "add_argument" and any(isinstance(a, ast.Constant) and a.value == "--require-gpu" for a in n.args) for n in ast.walk(tree)):
        out.append("there is no --require-gpu")
    if "main" not in functions:
        return out + ["there is no main()"]
    steps = functions["main"]
    at = lambda want: [i for i, (n, _) in enumerate(steps) if want(n)]  # noqa: E731
    off = at(lambda n: is_(RESETS)(n) or _sets_cpu(n) or (isinstance(n, ast.Call) and _name(n) in resets))
    start = off[-1] if off else -1
    taken, first = [i for i in at(force) if i > start], next(iter(at(lambda n: isinstance(n, ast.Call) and (is_(DRAWS)(n) or _name(n) in draws - resets or ast.unparse(n.func).endswith("ops.render.render")))), len(steps))
    if not taken:
        out.append("main() does not take the card again after the build")
    elif not any(steps[i][1] for i in taken):
        out.append(f"main(), line {steps[taken[0]][0].lineno}: the card is only taken again under a condition")
    elif taken[0] > first:
        out.append(f"main(), line {steps[first][0].lineno}: the first frame is drawn before the card is taken again")
    kept = {id(n) for s in ast.walk(tree) if isinstance(s, ast.Expr) for n in [s.value] if isinstance(n, ast.Call) and force(n)}
    out += [f"main(), line {steps[i][0].lineno}: what {_name(steps[i][0])} found is thrown away" for i in taken if id(steps[i][0]) in kept]
    asked = at(is_(REQUIRES))
    if not asked:
        out.append("main() never calls require_gpu: --require-gpu does nothing")
    else:
        if taken and asked[-1] < taken[-1]:
            out.append(f"main(), line {steps[asked[-1]][0].lineno}: require_gpu is asked before the card is taken for the last time")
        if asked[0] > first:
            out.append(f"main(), line {steps[asked[0]][0].lineno}: require_gpu comes after the first frame")
    return out
