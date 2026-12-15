# EP.59 publish kit: why a brake disc is hollow (vented discs)

**v3 (upload this one): `ep05-review/EP59-brake-vanes-v3.mp4`**, a problem -> fix -> new problem chain (owner, 2026-12-10):
heat -> hollow disc (COOLING) -> more heat (MORE HEAT) -> curved vanes -> they spin one way (ONE WAY) -> mirror pairs -> why not
every disc? -> solid rears. 53.8 s, 191 wpm, 27 shots; full CI render run 48429495322, all 14 gates PASS, 0 clips in 1291 frames.
Claims for the new lines are in `examples/episodes/ep59-facts/README.md`. The sections below describe v1/v2 where they differ.

Format: an everyday thing's secret, with the hook rules from EP.56's numbers: a card ("WHY HOLLOW?") and the voice from the first
frame, line 1 states the surprise ("This brake disc isn't solid. It's hollow, and the vanes inside turn it into a fan."). Keyword
cards (HEAT, 80%, BRAKE FADE, 2 PLATES, VANES, CURVED, MIRROR IMAGES, SOLID), Andrew's narrator voice, captions big and a little
below the middle, glowing lines for the brake pressure, the pads' force, the grip and the traced sections. No mascot, no teaser.

Owner notes that still apply: fewer parts passing through each other, nothing crude or AI-looking.

- No clipping: every frame is rendered with a BVH check that no two parts cross (the disc's plates, vanes and hat; the hub and its
  studs; the caliper body, piston and pads; the bracket and its slide pins; the knuckle, strut and spring; the wheel arch, its
  liner and the wheel house behind it). One crossing in any frame fails the film (the no_clipping gate). Before the render the check
  found the slide pins running through the bracket's solid arms (the arms are now drilled for them) and the coil spring's top coil
  touching the strut tower's cap (the cap is now past the last coil).
- Look: the car's corner in a real workshop (HDRI), the wheel off: the disc in a dark wheel house under a deep-blue wing, the strut
  rising into its tower. Machined friction faces (fine turning marks, the pads' darker track), plain dark cast iron for the vanes and
  the hat's inside, black-painted caliper over a sand-cast texture. Hot, the iron darkens and glows from a dull red to orange,
  hottest in uneven rings mid-track and in spots that turn with the disc, the hotter spots further along in colour. The glow stays
  under the level where the tone curve turns orange pale (it read as orange paint in the first storyboard); instead the lights come
  down as the disc heats, the way a camera exposes for a hot brake, so the glow is the brightest thing in the shot. The cutaways are
  cut like a workshop's sectioned display part, each cut face showing its material: machined grey iron (disc, caliper), the pads'
  dark compound, bright steel (backing plates, shims, piston), black rubber (the boot).

- 8 lines, 49.0 s, 193 wpm; 26 shots, 31.8 cuts/min. Frame 0 (v2): the car's front corner with the wheel off, the disc glowing from
  hard stops, turning, hot air leaving its edge, "WHY HOLLOW?" (v1 opened on the same disc cold; changed after EP.57's numbers, see
  examples/episodes/ep57-publish-kit/README.md).
- Sets: the front corner (vented disc on its hub, floating caliper and bracket, knuckle, strut, wheel arch); the cutaway studio
  (the disc with a piece of its outboard plate lifted off, a quarter cut out, the disc and caliper cut through the caliper's middle,
  a solid rear disc); the bench with the curved-vane left and right discs.

## Thumbnail

`EP59-thumb-1080x1920.png`: the disc glowing red-orange on its hub under the caliper, the wheel house dark around it (a frame of
C4 from the CI film), with "WHY IS YOUR / DISC HOLLOW?". `EP59-thumb-photo-1080x1920.png` without words.

## Title

**Why Your Brake Discs Are Hollow 🤔**

Alternatives:
- Your Brake Disc Has a Fan Inside 🤯
- The Hidden Fan in Your Brakes 🌀

## Description

```
This brake disc isn't solid. It's hollow, because brakes can get hot enough to glow.

When you brake, the pads squeeze the disc and your car's speed turns into heat, and more than 80% of that heat goes into the disc. Brake hard again and again and the heat builds until the pads lose their grip: that's brake fade.

So the disc is hollow: two iron plates held apart by rows of vanes. As it spins, the vanes fling hot air out of its edge while cool air rushes in near the center, carrying the heat away.

But stopping a fast car makes even more heat, so some discs get curved vanes that pump more air, like a fan's blades. But curved vanes are made to spin one way, and seen from outside, your left and right wheels spin opposite ways. So those discs come in pairs: a left and a right, mirror images.

Then why not make every disc hollow? The rear brakes do less of the stopping, so many cars use plain, solid discs back there.

The 3D scenes come from a simple model of a brake corner, a vented disc and a solid disc (not any carmaker's parts).

#shorts #cars #brakes #engineering #howitworks #carfacts
```

## Pinned comment

Did you know your brakes had a fan inside? 👀 Which car part should we explain next? 👇
Subscribe for a new everyday car secret every few days 🔔

## Claims check

See `examples/episodes/ep59-facts/README.md` (Brembo, US patents 6119820, 6796405, 5878848, 7950505, Wikipedia on brake fade and
brake bias, The Autopian, buybrakes.com, Optima).

| Claim in the narration | Source |
|---|---|
| a vented disc is two plates held apart by vanes, with air channels between | US 6119820, 6796405; Brembo |
| braking turns the car's speed (energy) into heat; over 80% of it goes into the disc | Brembo ("more than 80% of the heat generated is absorbed by the brake rotor") |
| too hot, the pads lose friction: brake fade | Wikipedia, Brake fade; Jalopnik |
| spinning, the vanes pump air out of the edge, in near the centre | US 6119820 / 7950505; US 6796405; Brembo |
| on some fast cars the vanes curve to pump more air | US 6796405; US 5878848; buybrakes.com / Optima |
| seen from outside, left and right wheels turn opposite ways; curved-vane discs come as a left and a right (mirror images) | Brembo; US 6796405 |
| the rear brakes do less of the stopping; many cars use solid rear discs | Brembo; The Autopian; Wikipedia, Brake bias |

Not claimed: that a disc on the wrong side cools worse, any disc temperature, that most cars have curved vanes.

## Gates

v2 (superseded by v3): all 14 gates PASS on the CI film (1080x1920, 1176 frames, 49.0 s; mp4 sha256 d87c157fa8c400fb...):
part_closeup, pace (31.8 cuts/min, 193 wpm), opening_hook (held 2.26 s, the disc 66% of the width), first_second ("WHY HOLLOW?" from
frame 0, the voice at 0.06 s), no_clipping (all 1176 frames checked with the BVH test, none crossed), scene_alignment,
telemetry_matches_timeline, visible_action (A0 now has to show the disc hot with hot air leaving it), reveal_sting (38.98 s, the
mirror-image discs in G3), text_on_screen (the 8 keyword cards), smoothness, black_opening, captions_visible, audio_mix (-15.2
LUFS, speech 22.7 dB over effects). Full report: film-report.json.

How it was rendered: run 48338543723 rendered every frame in one pass (147 jobs of 8 frames, 32 samples, the clip check on each
frame) and assembled v1 (mp4 sha256 bb0144f76a4533f1..., the same gates passed). For v2, run 48402148899 re-rendered frames 0-55
(the opening, A0, as the hot brake; frame 55 is A1's first) with the same settings and assembled the film with run 48338543723's
other frames. The report names both renderer versions, and each matches the committed renderer at its commit.

Known weak spots: the caliper is simpler and more angular than a real one, and up close (B3) its cast texture's grey patches read
more like dust; the section faces in D1 and H3 are plain grey slabs (the yellow outlines say which plate is which); the curved-vane
discs on the bench (G2, G3) are lit bright; the cut from the hot opening to the cold cutaway (A0 to A1) is a jump in time. Only
still frames were checked: nobody has watched the film through or listened to the mix yet.

## Audience data

- Owner's Studio, 2026-12-10 19:16 KST (v3, about 3 h after posting): 65.0 % viewed rather than swiped away (35.0 % swiped);
  average view duration 0:33 of 53.8 s (61 %), 0:05 above the channel's usual; no Hype yet.
- Owner's Studio, 2026-12-11 05:52 KST (v3, about 13.5 h after posting): 69.0 % viewed rather than swiped away (31.0 % swiped);
  average view duration 0:37 of 53.8 s (69 %), 0:07 above the channel's usual; no Hype. The 3 h sign held and grew: level with
  EP.13 (69.2 %), the channel's second-best, 4 points under EP.21 (73 %). Watch time is the gap left: EP.13 and EP.21, 30-35 s
  films, were watched to 90-93 %; this 54 s film to 69 %. EP.60 (32 s, the same kind of opening) tests the length.
- Owner, 2026-12-11 05:57 KST (about 14 h): 2,400 views and still rising, about 170 an hour on average. For scale: EP.21 reached
  21,000 and EP.13 9,000 (at 500-1,300 an hour when it broke out); EP.15 stalled at 173.
- Owner's Studio, 2026-12-11 16:28 KST (about 24 h): 68.6 % viewed (31.4 % swiped); average view duration 0:41 of 53.8 s (76 %),
  0:11 above the channel's usual; no Hype.
- Against EP.57 (52.7 %, 0:31 of 50.3 s, 62 %) and EP.56 (48.2 %, 0:45 of 51.2 s, 88 %): v3's frame 1 is the problem already
  happening (the disc glowing after hard stops, hot air leaving its edge), not a part at rest, and 12.3 points more of the feed
  stayed, close to the best uploads (EP.13 69.2 %, EP.21 73 %). Those who stayed still left around 0:33, as in EP.57: the chain
  made the film 54 s, and a 30-36 s film would have been watched nearly through. One episode, 3 hours, a different topic: a strong
  sign, not proof.
- Owner's Studio, 2026-12-15 11:05 KST, about 5 days after the upload: 3.8K views, 44 likes, 0 comments (the Shorts list).
