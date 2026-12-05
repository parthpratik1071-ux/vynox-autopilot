# Dopamine Addiction Loop + Dual-Engine Production Spec (`@many.talks.biz`)

Extracted from reference reel [`Dgh0T2_KxNa`](https://www.instagram.com/reel/Dgh0T2_KxNa/) and integrated with [LYRIC_VIDEO_RULES.md](LYRIC_VIDEO_RULES.md) + `engine3d/studio.py`.

---

## 1. The 4-Step Dopamine Addiction Loop (Narrative & Pacing Theory)

1. **Stakes (0–3s Hook)**:
   - Show a character or situation to root for, what is at risk, and real urgency right away.
2. **The Big Question**:
   - Reveal enough context that an unresolved question forms in the viewer's mind immediately (e.g. an active progress marker `STEP 3 ?`).
3. **The Head Fake (Art of Contrast)**:
   - Lead the viewer cleanly to expect outcome **A**, then snap abruptly to contrasting outcome **B** at the beat drop / midpoint.
4. **The Re-Hook (Cascading Loops)**:
   - Open the next loop/question the instant the current loop closes — run cascading loops back-to-back instead of a single flat arc.

---

## 2. Visual System (Dual-Engine Architecture via `engine3d/studio.py`)

- **Engine A (`engine3d/vfx_mesh`)**: Three.js WebGL 3D camera, PBR/rim lighting, volumetric shadows, 3D objects/tokens, and floating dust particles on obsidian `#050506` grid depth.
- **Engine B (`engine3d/spatial_parallax`)**: Depth Anything V2 ONNX Z-depth displacement & parallax camera motion (`orbit_dolly` / `dolly_in`) for dimensional plates.
- **2D Kinetic & Loop HUD Compositor**: Glowing progress tracker bar with loop flags (`PROOF`, `1`, `2`, `STEP 3?`), word-highlight capsule captions, and dual-contrast Serif/Condensed impact typography with Disney `arriveEase` + anticipation/follow-through physics.

---

## 3. Safe Publishing Limits (Anti-Ban Guardrail)

- **Hard Platform Reality**: Posting **50 Reels/day** to a single Instagram account will trigger spam checkpoints, shadowbans, or account suspension (especially on `instagrapi` session auth).
- **Safe Single-Account Cadence**: Keep `scripts/daily_dispatcher.py` at **2–3 Reels/day max** during peak IST slots (`MIN_SAFE_MINUTES = 60`, `48h Ban Shield`), preferring Meta Official Graph API (`INSTA_GRAPH_ACCESS_TOKEN` + `INSTA_IG_USER_ID`).
- **High-Volume Production**: Batch rendering `N` videos into `projects/queue/` is safe locally, provided **publishing stays capped** at 2–3/day per Instagram handle (or split across separate accounts/channels).
