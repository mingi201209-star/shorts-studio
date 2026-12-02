# Long-form competitor analysis (2026-12-02)

Owner: "일단 다른 채널 롱폼도 좀 분석해서 만들어봐. 지금 엔진은 숏폼에 집중되어 있으니까" (analyse other channels' long-form and
build accordingly; the engine is built for Shorts).

## Method and data
- 15 YouTube searches (the reentry topic, and the leading animation and engineering explainer channels), parsed from the public
  results pages: 214 unique videos, 187 of them 4 minutes or longer (examples/longform/research/2026-12-02/longform-videos.json:
  title, length, views, age, channel). The search ranks popular videos first, so the sample leans to hits: read medians as "what the
  hits look like", not as averages for the channels.
- 38 thumbnails (the three most viewed per channel, and every video on our exact topic): thumbnails-sheet.jpg.
- Watch pages (captions, chapters, the "most replayed" graph) answer with YouTube's automated-traffic check; they were not fetched and
  the check was not worked around. Structure below therefore comes from what the channels are known for and from practitioner
  guides, marked as such.
- NASA's image and video library (images.nasa.gov, public API): the real Artemis I and II media.

## What the hits look like
| Channel | Long videos in sample | Median length | Median views | Look |
|---|---|---|---|---|
| Veritasium | 17 | 26.6 min | 14.2 M | presenter, real footage, experiments |
| Kurzgesagt | 16 | 11.3 min | 12.3 M | 2D animation, scale comparisons, music score |
| Mustard | 14 | 13.6 min | 6.7 M | 3D-rendered aviation history, archival photos, maps, story titles |
| Jared Owen | 12 | 15.2 min | 5.5 M | 3D cutaways in Blender, labels on every part, calm narration |
| Real Engineering | 13 | 27.4 min | 2.3 M | narration over footage, 3D, diagrams and graphs |
| Primal Space | 18 | 9.2 min | 2.2 M | 3D in Blender (EEVEE, 4K), story-led space history |
| Practical Engineering | 21 | 17.6 min | 1.8 M | presenter, models, demonstrations |
| Scott Manley | 22 | 15.7 min | 0.5 M | presenter, NASA footage, deep detail |

- Length: the 60 most viewed long videos (excluding streams) have a median of 14.0 minutes; by length band, median views were highest
  at 8-12 min (3.4 M, n=43) and 12-16 min (2.9 M, n=36). The 3D-animation channels closest to ours (Jared Owen, Mustard, Primal Space,
  Kurzgesagt) sit at 9-15 minutes.
- Our exact topic already has hits: Real Engineering "The Insane Engineering of Re-Entry" (27:26, 4.1 M), Jared Owen "How the Orion
  Spacecraft works" (14:44, 1.5 M in three weeks), Cosmicus "The 4 Minutes That Will Decide if Artemis II Astronauts Survive" (21:16,
  0.6 M), Scott Manley "The Orion Heat Shield Saga" (15:14, 0.5 M), The Space Community (13:24, 0.4 M). None tells it as the story of
  one return, from the Moon to the hangar, with the twist and the proof; that is our angle.
- Titles (top 60): half open with How/Why/What; a quarter are questions; about a fifth use a superlative or stakes word (Insane,
  Ridiculous, Most, Scariest); story titles do well ("What Happened To The Nautilus?" 20.9 M; "This Skyscraper Was Days From
  Collapsing And No One Knew" 26.5 M; "The 4 Minutes That Will Decide...").
- Thumbnails: one hero object, big and saturated, on a dark or sky ground; 2-4 words of heavy text or one number ("1650 °C",
  "40,000 KM/H", "4 MINUTES TO SURVIVE", "THIS IS IMPOSSIBLE"); fire and plasma dominate the reentry ones; the damaged-shield ones
  circle the damage in red; cutaways get "Inside ...".

## How they are built (from the channels' known formats and practitioner guides)
- Real footage and animation together: the engineering channels cut between archival or agency footage and their own animation, and
  animate only what no camera can show. On a NASA topic the agency's own footage is public domain.
- Words on the picture: labels and callouts on parts (Jared Owen), numbers and graphs (Real Engineering), maps and dates (Mustard),
  chapter titles. A Short's "only the captions" rule is not what long-form does.
- A music score under the whole film, rising at the reveals; natural sound on real footage.
- Structure: a cold open with the stakes and the strongest image in the first 30 seconds (YouTube's own "Intro" metric is the share
  still watching at 30 s; guides aim for 60 %+); the title promise answered at the end; a re-hook every 1-2 minutes (a question, a
  twist, a stakes jump, a change of format); the twist or turn near the middle (guides put the mid-video dip at 40-60 %); chapters.
- Pace: about 140-170 words a minute, a picture change every 3-6 seconds.

## Where our engine (built for Shorts) differs, and what changes for long-form
| Shorts engine | Long-form, from the analysis | Change |
|---|---|---|
| Every picture rendered by us | Agency footage plus animation | an archive layer: NASA clips and photos (pinned by hash, fetched from NASA, cropped clear of slates, timestamps and logos), slow push-ins on stills, natural sound under the narration |
| No text but captions | Labels, numbers, chapter titles | a graphics layer for long-form only: chapter cards, labels on parts, live readouts (speed, altitude) on the entry shots, the 103-vs-9 count; captions stay in the .srt |
| A drone under the voice | A score | a generated score: chords per chapter, swells at the reveals, silence before the twist |
| 30-60 s, one line per shot | 10-15 min, re-hooks, chapters | the script lengthened to about 10 minutes with re-hooks at the chapter ends and a "real footage" thread |
| 8 min (just over the mid-roll line) | 9-15 min for 3D explainers | target 10-12 min |
| Thumbnail from a frame | Hero object + 2-4 words | thumbnails with text (the picture itself keeps none but the graphics layer) |

Sources: practitioner retention guides (air.io, dev.to "open loops", lenspov, increditors), vidIQ and Uppbeat retention benchmarks,
YouTube Help "Measure key moments for audience retention", AeroTime on Mustard, Primal Nebula's about page (Blender, EEVEE, 4K),
NASA image library.
