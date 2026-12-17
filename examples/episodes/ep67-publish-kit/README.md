# EP.67 publish kit: why trucks swing wide on right turns

**Upload this one: `ep05-review/EP67-wide-turn.mp4`** (local, not in git: 1080x1920, 24 fps, 49.292 s, 256.5 MB, sha256
6efe76d110cdfdf82e86e46f851c023aaef9f050a2878987e2ba007e1aabf04d; CI run 50043439579, the final assembly of the full render 50016999186's frames with the new sound mix).
Thumbnail `EP67-thumb-1080x1920.png` (below).

Rules this episode follows (owner: a chain Short of 45-55 s, never over 60 s; car topics only; frame 1 is the event's peak; the
last shot loops into frame 1; edited like a person would; no parts through each other; nothing crude or AI-looking).

- 9 lines, 49.27 s, 196 wpm; 23 shots, 28.0 cuts/min; 9 cards.
- The chain: a car tried to slip past a turning truck on the right, and the trailer's wheels just rolled onto its hood (problem)
  → a trailer's back wheels don't follow the front ones: they cut inside the corner, more the longer the trailer → off-tracking,
  enough to roll them over the curb → so the driver swings wide (fix) → but swing left first, the "jug handle", and the gap on the
  right looks just like a lane (new problem) → a car slips in and the trailer cuts straight across the gap → truckers are taught
  the opposite, the "button hook": the trailer tight to the curb, wide only as the turn finishes (fix) → that is what the "wide
  right turns" sign means: the gap is the truck's room; never pass a turning truck on the right → squeeze in anyway and your car
  becomes the curb (loops into frame 1: the car under the trailer's wheels).

## Title

**Why Trucks Swing Wide to Turn Right 🤔**

Alternatives:
- Never Pass a Turning Truck on the Right 😳
- What "Wide Right Turns" Really Means 🚛

## Description

```
This car tried to slip past a turning truck on the right, and the trailer's wheels just rolled onto its hood.

When a truck turns, its back wheels don't follow the front ones. They cut inside the corner, and the longer the trailer, the more they cut. It's called off-tracking: about 19 feet in our model of a 53-foot trailer, enough to roll those wheels right over the curb.

So the driver swings wide. But swing left first (the "jug handle") and you leave a gap on the right that looks just like a lane. A car slips in, the truck turns, and the trailer cuts straight across that gap.

That's why commercial driver's manuals teach the opposite, the "button hook": keep the trailer tight to the curb and swing wide only as you finish the turn. And that's what the "This vehicle makes wide right turns" signs mean: that gap is the truck's room. Never pass a turning truck on the right.

The 3D scenes are a simple model of a tractor-trailer, a sedan and an intersection (not any maker's parts).

#shorts #trucks #cars #driving #carfacts #roadsafety #howitworks
```

## Pinned comment

Ever had a truck swing wide right next to you? 👀 Which car topic should we explain next? 👇
Subscribe for a new everyday car secret every few days 🔔

## Thumbnail

`EP67-thumb-1080x1920.png` (and `EP67-thumb-photo-1080x1920.png` without words): frame 0 of the full render's hook without the
edit layer (the trailer's tandem up on the hood of the car that tried to pass on the right), "ON THE" in white and "RIGHT" in
yellow over the sky at the top (one picture, three words; line 1 says it).

```bash
PYTHONPATH=$PWD python3 -m benchmarks.wide_turn.thumb_text frame_00000.png examples/episodes/ep67-publish-kit
```

## Claims check

See `examples/episodes/ep67-facts/README.md` (the Colorado 2023 CDL Manual's sections 2.7.6 and 6.1.6, the AAMVA/FMCSA model text
the state CDL manuals follow, with the Georgia DDS manual's same sentences; the California DMV handbook; Utah's Truck Smart page):
every claim with the source text it rests on, and the model's numbers worked out (off-tracking 19.3 ft on the tight turn, the
tandem 1.36 m over the curb; 19.1 ft on the jug handle). The description's "about 19 feet in our model" is that model; the
narration gives no number. The "jug handle" and "button hook" are the manual's figure labels, not road-law terms; the sign is a
warning, and the film never says a state requires it.

## Gates

All 18 gates PASS on the CI film (run 50043439579; 1183 frames, 49.292 s; report `film-report.json`, problems none). Its frames
are the full render's (run 50016999186: 119 shards of 10 frames at 1080x1920, 16 samples; the renderer sources' sha256 ea8b5b53…
= commit ca15e72, where every gate also passed with the earlier sound). This run's final job only (`frames_run`) re-mixed the sound
with commit d6e375d's changes and ran every gate again on the new film.

part_closeup (3 shots; the smallest part H1's sign at 43.3 % of the picture, A3's tyres on the hood 79.2 %, C2's on the curb
81.1 %), part_visible (the lowest median A3 at 68.9 %), subject_clear (nothing in front of the subject in 22 of 23 shots, C1 2.7 %),
pace (28.0 cuts/min, 196 wpm), opening_hook (held 3.07 s; the subject 90.1 % in frame, its whole width), first_second ("ON THE
RIGHT" from frame 0, the first word at 0.06 s), voice_onset (the voice heard at 0.055 s), no_clipping (all 1183 frames checked,
none crossed), scene_alignment (9 lines), telemetry_matches_timeline, visible_action, reveal_sting (on "opposite" at 32.22 s),
text_on_screen (9 cards; scene text ELM ST, MAIN ST and the CAUTION / THIS VEHICLE MAKES / WIDE RIGHT TURNS sign), smoothness
(0 frozen frames, median step 2.65), black_opening, captions_visible (each sample in its band; the widest line 856 px), audio_mix
(57 events; speech over effects at least 13.0 dB by line; -15.1 LUFS, true peak -1.6 dBFS), loop (the last frame runs into the
first: seam step 0.19, the median step 0.59).

The voice over the effects, word by word (sfx.wav at its -4 dB in the mix against narration.wav, over each word's voiced 50 ms
windows): every word's mean at least 16.9 dB over the effects in the speech band (300-3400 Hz) and 20.6 dB broadband; the softest
50 ms of any word 5.8 dB ("gap" at 30.30 s, the end of line 6 over the onboard shot's rig). The full render's own mix had "the
curb" at 8.4 dB (mean) under the replayed hit's tail and "So" at 9.2 dB under F3's: each hit's dip had been pulled down over the
impact by the word just before it. Now each hit lands at full level and only its tail rides 20 dB under the words after it.

Looked at: 19 stills from the full-res film from 0 to 49.2 s (cards, captions, the drawn loop, the tracks, the OFF-TRACKING band,
THE GAP's green lane, the CAUTION sign readable, TRUCK'S ROOM's red lane, the white flash at each hit), the frames either side of
both hits (731-736 and 1106-1111: the mud flap swings clear of the car, no part through another), the last frame beside the first,
and raw frame 0 for the thumbnail. The re-mixed film's picture matches the full render's (frame 0 identical, the rest differ only in
the grain). The decode of the whole mp4 ran clean. Known and left: the car models are simple; the cab crosses the centre line for
a moment in the button hook (the manual's own figure does; no oncoming traffic is shown). Nobody has yet: played the whole film
start to finish at full size, or listened to it with sound.

## Audience data

(none yet: the owner's Studio numbers go here after posting)
