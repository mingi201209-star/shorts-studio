# Shared detail assets for EP.81+ (`benchmarks/detail/`)

Written 2026-12-29. Parts, materials, garage props and the graphics card's rule that every episode has been drawing again for itself.
Nothing here changes an existing episode: no existing file was edited, and no existing renderer imports it.

## 1. Why the metal stays at "close, not there": the diagnosis

The level C reviews of EP.77, 78 and 79 end with most items at 근접 ("close") and few at 도달 ("there"): EP.77 4 / 8, EP.78 4 / 8,
EP.79 1 / 11 (there / close). The same things come back. Read in the code, these are the causes:

| # | what the review said | cause | where |
|---|---|---|---|
| 1 | "세로로 늘어진 얼룩만 있고 톱자국이 없어 회색 판 느낌" (EP.79 1st) | One recipe draws every milled, turned and sawn face: a noise stretched along the object's own x, y, z. On a face across the axis that gives smears that run straight over it. A lathe leaves rings round the axis; a saw leaves one even set of strokes. Neither can come out of it. | `turbo_set.py:121-129` `machined()`, `:49-53` `stretched()`; the sawn faces use it at `sync_set.py:196-212` |
| 2 | "곱슬 머리카락 같은 긁힘(f1101·1171)" (EP.79 1st) | The wear layer's scratches are the places where a noise crosses its middle (`abs(n - 0.5) < 0.012`). Such a contour line closes on itself, so it is a curl by nature, however far the noise is stretched. | `realism/look.py:121-138` |
| 3 | the same curls on cut faces, which should be clean | `classify()` leaves out "section face", "cut face" and "cutaway", but the films call theirs "Sawn hub", "Sawn iron" ...: they count as metal and get scratches, oil and grime. | `realism/params.py:118-125`, names at `sync_set.py:196-212` |
| 4 | "보라 띠가 (살짝) 테이프 같음" (EP.79 2nd and 4th) | Three even ramps on a smooth field: every colour's edge is a ruled line of the same softness, one after the other, violet last and widest. Real films wander, because heat, oil and scale differ from place to place; and after violet come blue and pale grey, which are missing. | `sync_set.py:71-86` `temper()`, colours at `:68` (`turbo_set.py:178-186` `scorched()` does put a noise in) |
| 5 | "표면이 조금 매끈함" (EP.79 4th, castings) | One 2 K scan stretched over 16 cm plus one noise in the relief. No gas pits, no edge rubbed bright, no dirt in the corners: nothing that tells the eye how big the casting is, and nothing where a hand or a tool has been. | `turbo_set.py:107-118` `cast()` |
| 6 | fasteners as plain prisms (seen here in EP.79's stills) | `hexagon()` is six corners pushed along an axis: no chamfer to catch the light, no washer face, no dish, no thread. It is called 15 times for flywheel, clutch cover, housing and stand bolts. | `turbo_geom.py:94-97`; `torque_geom.py:266-274` |
| 7 | "상자·드럼이 민무늬(f801·995)", "배경 상자는 단순함" (EP.79 1st and 4th) | The chest, the cans, the crates and the cartons are boxes and lathed outlines; one paint recipe with noise-shaped chips anywhere on the face, not where things knock against each other. | `sync_set.py:274` `_box`, `:308-315` `_drum`, `:330-331` `_can`, `:334-447` `garage()`, `:159-165` `worn_paint()` |
| 8 | (cost, not a review) | Every episode winds its own springs and bearings, so a better one never reaches the next film: springs at `sync_geom.py:134, 562, 630`, `torque_geom.py:163`, `turbo_geom.py:352, 553`, `wheel_section.py:502`; bearings at `sync_geom.py:653-663`, `torque_geom.py:154`, `turbo_geom.py:200`; clamps at `cv_boot_geom.py:548`, `muffler_geom.py:420`. | those lines |

Found on the way: `muffler_geom.lathe()` and `ring()` return bodies that are inside out, and `lathe()`'s end caps disagree with its
sides. The films never showed it, because `turbo_set.obj()` recalculates every normal. A mesh that is used without `obj()` (an export, a
boolean, a volume) would be wrong. Not changed here (existing file); `benchmarks/detail` builds its own rings and checks them.
