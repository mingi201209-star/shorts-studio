# EP.70 publish kit: why your hood has two latches (the secondary hood latch)

**Upload this one: `ep05-review/EP70-hood-latch.mp4`** (local, not in git; the same file is the artifact `latch-film-final` of
CI run 50478483757): 48.71 s, 1080x1920, 24 fps, H.264 + AAC, 211,088,349 bytes, sha256
`3b11bd17d664bcce9dbfc27240fb135ac57d1a7fd73dc26657121ad9579a46d5`.

Rules this episode follows (owner): a curious part inside a car (2026-12-18); frame 1 is the event's peak; the last shot loops
into frame 1; 45-55 s; problem → fix → new problem; edited like a person would; no parts through each other; nothing crude.
First episode made with the shared realism module (`benchmarks/realism/`): bevels and wear, workshop light and rim, depth of
field and motion blur, AgX, bloom and vignette, from the first still check on.

- 8 lines, 48.7 s, 197 wpm; 27.1 cuts a minute (22 shots); 19 cards.
- The chain: a blue car at highway speed with its own hood flung flat against the windshield; from the driver's seat all you
  see is paint (the problem, frame 1) → every hood is held by one latch: a steel loop on the hood, gripped by a sprung hook up
  front → the lever by your knee pulls a cable, the hook lets go, the hood pops → at speed the wind pushes under the front edge;
  with only one latch, a slip and it flies → so engineers add a second catch that grabs the loop a few inches up (the fix, the
  reveal) → federal rules require it on front-opening hoods that could block the view → it's the little lever you fumble for
  under the front edge, on purpose → but it sits in rain and road salt; recalls found them rusted stuck open, and with the main
  latch loose the hood flew up (new problem, loops into frame 1).

## Title

**Why Your Hood Has Two Latches 🤔**

Alternatives:
- The Hidden Second Hood Latch ⚙️
- Why You Can't Just Lift Your Hood 🤔

(The first names the surprise; the second leads with the part; the third with the moment every driver has had at the front of
the car.)

## Description

```
That's a hood that flew open at highway speed: now the whole windshield is paint.

Every hood is held down by a latch: a steel loop on the hood, gripped by a spring-loaded hook up front. Pull the release lever inside the car and a cable drags that hook open, and the hood pops up. But at speed, wind pushes up under the front edge. With only one latch, one slip and it flies open.

So engineers add a second catch: a small hook that grabs the loop after the hood rises just a few inches. US federal rules (FMVSS 113) require a second latch on front-opening hoods that could block the driver's view. On most cars, that's the little lever you feel for under the front edge, by hand, on purpose.

But it sits out in the rain and road salt. Recalls have found secondary latches rusted stuck open, and with the main latch also loose, the hood could fly up.

Sources: 49 CFR 571.113 (FMVSS No. 113, hood latch system); an NHTSA interpretation letter; Kia, Toyota and Hyundai owner's manuals (opening the hood); NHTSA recalls 14V593 and 22V640 (Chevrolet Spark) and 22V420 (Nissan Pathfinder); Transport Canada recall 2020242. The 3D scenes are a simple model of a hood latch (not any maker's parts).

#shorts #cars #carparts #carfacts #howitworks #engineering #mechanic
```

## Pinned comment

Ever fumbled around under the hood looking for that little lever? 🙋 Now you know why it's there. Which car part should we
explain next? 👇 Subscribe for a new curious car part every few days 🔔

## Thumbnail

`EP70-thumb-1080x1920.png` (use this one): frame 0 (the blue car on the highway, its hood flung up flat against the windshield),
"HOOD" in white and "FLEW UP" in yellow over the top. `EP70-thumb-photo-1080x1920.png` is the same frame without text. Made with
`benchmarks/hood_latch/thumb_text.py`. **Unlike EP.69's, the photo is not cut from the CI final**: it is a local 1080x1920,
16-sample render of frame 0 from the same code (renderer sha256 `5881f5f5…`, the one the final used), so it matches the video's
first frame but is not byte-for-byte from it.

## Claims check

See `examples/episodes/ep70-facts/README.md`: every line with the text it rests on (FMVSS 113 S4.1 and S4.2, the NHTSA letter,
the Kia / Toyota / Hyundai manuals, the Spark and Pathfinder recalls, Transport Canada). **Those were read from web-search
extracts of the pages, not the pages themselves**: open the FMVSS 113 page and the Spark recall once before upload. Line 4 (wind
lifting the front edge) is qualitative: no source gives a speed or force, and the film gives none. The loop-and-hook latch, the
lever's look and the rust are drawn, not any maker's part; the highway scene is staging.

## Gates

From the full render's `latch-film-report.json` (run 50478483757): all 18 PASS.

- part_closeup, part_visible, visible_action, telemetry_matches_timeline, scene_alignment: PASS.
- no_clipping: PASS, 0 problem frames out of 1169 checked (every frame).
- pace: 27.1 cuts a minute, 197 wpm, 48.71 s (inside 45-55 s).
- opening_hook: 2.84 s opening shot, subject in frame 1.0, width ≥0.52. first_second, voice_onset: card "HOOD UP", first word
  at 0.06 s.
- reveal_sting: at 23.49 s (E1-reveal, on "second"). text_on_screen: 19 cards. captions_visible, black_opening, smoothness
  (0 frozen frames): PASS.
- audio_mix: -15.2 LUFS, true peak -1.7 dBFS, speech over effects ≥17.4 dB (32 sound events). voice_over_words: PASS; the
  softest word is the last "up" (47.1 s, 4.8 dB mean over the slam). loop: PASS (seam step 3.99 vs median 1.61; the hood steps
  0.55° across the seam; loop level jump 0.7 dB).
- Before it: still check runs 50469189596 and 50472006421 PASS (no_clipping, opening_hook, part_visible, realism); preview 1 at
  540x960 (run 50472505098) all 18 PASS.

Not done by anyone yet: watching the whole video through, and listening to the voice and the sound mix (wind, latch clicks and
the slam are synthesized). The seam's frame step (3.99) is about 2.5 times the film's median; the last shot is the same highway view as
frame 1, so check that it reads as a loop, not a jump.
