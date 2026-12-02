"""Long-form 2's real footage and photos: NASA's own media of Artemis I and II (public domain; credited "NASA"), pinned by hash and
fetched on demand (benchmarks/longform/archive.py). Each clip names its asset, where it starts (video) or how it pushes in (photo),
and a crop that keeps NASA's slates, burned-in camera timestamps and insignia out of the picture.

- window: Orion's own camera looking out of a cabin window through the whole entry (NASA video art001m1203451716): the glow building
  over the Earth from about 4:18, the white-hot streaks from about 5:18, the two drogues at about 20:00, the three mains opening at
  about 21:02, the water over the window at about 24:00;
- splashdown: the capsule under its three mains coming down to the Pacific (NASA KSC video, the splash at about 1:39);
- recovery: divers in small boats at the capsule, its five red uprighting bags, the USS Portland's stern, the flooded well deck, the
  winch to the cradle (NASA KSC video);
- g3: NASA's Gulfstream III preparing to film Artemis II's heat shield during entry (NASA Armstrong video);
- photos: Artemis I's crew module back at Kennedy, its heat shield on a stand after flight (the char loss), Artemis II's after flight,
  the manikin "Commander Moonikin Campos" in his suit, Orion's own pictures of its solar wing with the Earth and the Moon."""
from __future__ import annotations

from pathlib import Path

CACHE = Path(__file__).resolve().parents[2] / ".cache/nasa"

ASSETS = {
    "window": {"file": "art001m1203451716~medium.mp4", "size": 446626820,
        "url": "https://images-assets.nasa.gov/video/art001m1203451716/art001m1203451716~medium.mp4",
        "sha256": "be1d9b6c52b58eb27f9e1718fdad928de63e8ec1596e1c826071a4905a62a949"},
    "splashdown": {"file": "KSC-20221211-VP-MWC01-001-ARTEMIS-SPLASHDOWN-3296595~medium.mp4", "size": 41106396,
        "url": "https://images-assets.nasa.gov/video/KSC-20221211-VP-MWC01-001-ARTEMIS-SPLASHDOWN-3296595/KSC-20221211-VP-MWC01-001-ARTEMIS-SPLASHDOWN-3296595~medium.mp4",
        "sha256": "31887d293d195efd5514e8921b6b145456c96cf76ac9aa2fb61e1cda3fd1a251"},
    "recovery": {"file": "KSC-20221211-VP-MWC01-001-ARTEMIS-SPLASHDOWN-RECOVERY-3312491~medium.mp4", "size": 28101106,
        "url": "https://images-assets.nasa.gov/video/KSC-20221211-VP-MWC01-001-ARTEMIS-SPLASHDOWN-RECOVERY-3312491/KSC-20221211-VP-MWC01-001-ARTEMIS-SPLASHDOWN-RECOVERY-3312491~medium.mp4",
        "sha256": "e7905bae11e098f9a324fdcf0197d832c7d05a27e0dfe01572b820a7fe8405ae"},
    "g3": {"file": "AFRC-2026-14584-01__NASA_G-III_Captures_Heat_Shield_Data_for_Artemis_II_Mission~medium.mp4", "size": 57908475,
        "url": "https://images-assets.nasa.gov/video/AFRC-2026-14584-01_%20NASA%20G-III%20Captures%20Heat%20Shield%20Data%20for%20Artemis%20II%20Mission/AFRC-2026-14584-01_%20NASA%20G-III%20Captures%20Heat%20Shield%20Data%20for%20Artemis%20II%20Mission~medium.mp4",
        "sha256": "091cf0ead298309648ec67563f72fc981dd5ac895999713c3ac75c3d0b8f9e94"},
    "a1_capsule_hangar": {"file": "KSC-20230102-PH-NAS01_0001~large.jpg", "size": 375232,
        "url": "https://images-assets.nasa.gov/image/KSC-20230102-PH-NAS01_0001/KSC-20230102-PH-NAS01_0001~large.jpg",
        "sha256": "3c7e087b70671cb2869609a45efba9d30622d5f61a8fa6655a83c064f10bacf1"},
    "a1_shield": {"file": "KSC-20240203-EM1_CM_320_0-0001_1~large.jpg", "size": 477569,
        "url": "https://images-assets.nasa.gov/image/KSC-20240203-EM1_CM_320_0-0001%201/KSC-20240203-EM1_CM_320_0-0001%201~large.jpg",
        "sha256": "3ec2a0c3f422fd3d01c023e6a22146cf37dd6e08e9f84e312133faff5d3f8c99"},
    "a2_inspection": {"file": "KSC-20260430-PH_KED01-0629~large.jpg", "size": 336395,
        "url": "https://images-assets.nasa.gov/image/KSC-20260430-PH_KED01-0629/KSC-20260430-PH_KED01-0629~large.jpg",
        "sha256": "2951aca44f1b8ff9184b3cea8243cf61108fd43599306e2d999b974cdf1cfeee"},
    "a2_shield": {"file": "KSC-20260608-EM2_CM_320_0-101-0002~large.jpg", "size": 347377,
        "url": "https://images-assets.nasa.gov/image/KSC-20260608-EM2_CM_320_0-101-0002/KSC-20260608-EM2_CM_320_0-101-0002~large.jpg",
        "sha256": "27b865baff4c1fcbd5336c70c42f8e4aa0c1ba12338aa81e91793a5492d17293"},
    "campos_patch": {"file": "KSC-20211109-PH-JBS01_0104~large.jpg", "size": 236786,
        "url": "https://images-assets.nasa.gov/image/KSC-20211109-PH-JBS01_0104/KSC-20211109-PH-JBS01_0104~large.jpg",
        "sha256": "0853ffdc61a6e9a88388d531bc2e357a98282284cfd53896dc2e9ba464219581"},
    "campos_helmet": {"file": "KSC-20211109-PH-JBS01_0151~large.jpg", "size": 279664,
        "url": "https://images-assets.nasa.gov/image/KSC-20211109-PH-JBS01_0151/KSC-20211109-PH-JBS01_0151~large.jpg",
        "sha256": "78bd041355c2fce3bc96a1505d23bfce43e917eea878a7dd55cdd9c862ee84ab"},
    "selfie_moon": {"file": "art001e001713~large.jpg", "size": 244562,
        "url": "https://images-assets.nasa.gov/image/art001e001713/art001e001713~large.jpg",
        "sha256": "4acfd0dd4417c6894223ea4edb2ae10c601e6df7978807d82c967fe16b21465d"},
    "selfie_earth": {"file": "art001e000666~large.jpg", "size": 158321,
        "url": "https://images-assets.nasa.gov/image/art001e000666/art001e000666~large.jpg",
        "sha256": "8088a1f03ef0e2011140b921ccb19e380763c6f2686958bb5347571ba7236d85"},
    "ship_flag": {"file": "KSC-20221211-PH-KLS04-0052~large.jpg", "size": 159338,
        "url": "https://images-assets.nasa.gov/image/KSC-20221211-PH-KLS04-0052/KSC-20221211-PH-KLS04-0052~large.jpg",
        "sha256": "da41507392f82fcb6e136b198491b9cf59165360364b1b0085e1f42e5e6541b1"},
    "ship_flag2": {"file": "KSC-20221211-PH-KLS04-0011~large.jpg", "size": 225315,
        "url": "https://images-assets.nasa.gov/image/KSC-20221211-PH-KLS04-0011/KSC-20221211-PH-KLS04-0011~large.jpg",
        "sha256": "8c0e68ab72d62e12dffa87b4d74868b869db7d1b6b80e2657574021aa404e23d"},
}

# clip: asset, kind, start (s, video), speed, crop (x0, y0, x1, y1 fractions), zoom (from, to), focus (photo push-in target)
CLIPS = {
    "window_earth": {"asset": "window", "kind": "video", "start": 236.0, "crop": (0.0, 0.08, 1.0, 1.0)},
    "window_glow": {"asset": "window", "kind": "video", "start": 258.0, "crop": (0.0, 0.08, 1.0, 1.0)},
    "window_streaks": {"asset": "window", "kind": "video", "start": 316.0, "crop": (0.0, 0.08, 1.0, 1.0)},
    "window_inside": {"asset": "window", "kind": "video", "start": 376.0, "crop": (0.0, 0.08, 1.0, 1.0)},
    "window_drogues": {"asset": "window", "kind": "video", "start": 1198.0, "crop": (0.0, 0.08, 1.0, 1.0)},
    "window_mains": {"asset": "window", "kind": "video", "start": 1264.0, "crop": (0.0, 0.08, 1.0, 1.0)},
    "window_splash": {"asset": "window", "kind": "video", "start": 1436.0, "crop": (0.0, 0.08, 1.0, 1.0)},
    "splash_mains": {"asset": "splashdown", "kind": "video", "start": 40.0, "crop": (0.2, 0.0, 0.8, 0.75)},
    "splash_hit": {"asset": "splashdown", "kind": "video", "start": 94.0, "crop": (0.22, 0.35, 0.78, 1.0)},
    "rec_divers": {"asset": "recovery", "kind": "video", "start": 11.6, "crop": (0.05, 0.08, 1.0, 1.0)},
    "rec_tow": {"asset": "recovery", "kind": "video", "start": 16.5, "crop": (0.05, 0.08, 1.0, 1.0)},
    "rec_stern": {"asset": "recovery", "kind": "video", "start": 34.5, "crop": (0.05, 0.08, 1.0, 1.0)},
    "rec_welldeck": {"asset": "recovery", "kind": "video", "start": 55.5, "crop": (0.08, 0.1, 1.0, 1.0)},
    "rec_cradle": {"asset": "recovery", "kind": "video", "start": 79.5, "crop": (0.08, 0.1, 1.0, 1.0)},
    "g3_jet": {"asset": "g3", "kind": "video", "start": 75.0, "crop": (0.0, 0.0, 1.0, 1.0)},
    "a1_capsule": {"asset": "a1_capsule_hangar", "kind": "photo", "crop": (0.0, 0.05, 1.0, 1.0), "zoom": (1.0, 1.1), "focus": (0.55, 0.6)},
    "a1_shield": {"asset": "a1_shield", "kind": "photo", "crop": (0.0, 0.0, 1.0, 1.0), "zoom": (1.0, 1.35), "focus": (0.48, 0.5)},
    "a1_shield_close": {"asset": "a1_shield", "kind": "photo", "crop": (0.25, 0.2, 0.75, 0.8), "zoom": (1.0, 1.2), "focus": (0.5, 0.45)},
    "a2_shield": {"asset": "a2_shield", "kind": "photo", "crop": (0.0, 0.0, 1.0, 1.0), "zoom": (1.0, 1.3), "focus": (0.5, 0.5)},
    "a2_inspection": {"asset": "a2_inspection", "kind": "photo", "crop": (0.0, 0.0, 1.0, 1.0), "zoom": (1.0, 1.12), "focus": (0.5, 0.5)},
    "campos": {"asset": "campos_helmet", "kind": "photo", "crop": (0.0, 0.4, 1.0, 1.0), "zoom": (1.0, 1.12), "focus": (0.35, 0.7)},
    "campos_close": {"asset": "campos_helmet", "kind": "photo", "crop": (0.0, 0.45, 0.62, 1.0), "zoom": (1.05, 1.2), "focus": (0.4, 0.5)},
    "selfie_moon": {"asset": "selfie_moon", "kind": "photo", "crop": (0.0, 0.0, 1.0, 1.0), "zoom": (1.0, 1.1), "focus": (0.6, 0.4)},
    "selfie_earth": {"asset": "selfie_earth", "kind": "photo", "crop": (0.0, 0.0, 1.0, 1.0), "zoom": (1.0, 1.15), "focus": (0.55, 0.55)},
}
