# Lyric Video Production Rules (`@getkeyframes` + `@lokilevelup`)

All future AI lyric videos in this repository MUST follow both reference rulesets studied from:
1. `@getkeyframes` — [`https://www.instagram.com/reel/DghnZougsU3/`](https://www.instagram.com/reel/DghnZougsU3/)
2. `@lokilevelup` — [`https://www.instagram.com/reel/Dgfa1KsuqU3/`](https://www.instagram.com/reel/Dgfa1KsuqU3/)

---

## Part 1: Motion, Light & Pre-Production Rules (`@getkeyframes`)

> *"Your Claude animation looks cheap because Claude has to guess a thousand things you never said. The viral ones decide three things before a single frame exists."*

1. **No Guessing — Decide 4 Artifacts Before Rendering Any Frame (`KEY FRAMES` Pipeline)**
   - `words.json`: Word-by-word timestamps aligned directly to the audio waveform (`voice` / vocal track), not coarse sentence blocks.
   - `moves` (Motion Physics Spec): Explicit cubic-bezier easing (`arriveEase`, `leaveEase`), anticipation pullback, and secondary decay curves.
   - `audio`: Mastered audio + designed SFX accents (`"A move with no sound has no weight"` — George Lucas).
   - `check.py` (Automated QA Gate): Explicit `plan PASS` (timing/overlap/contrast/font checks) and `render PASS` (frame sampling, blackout/freeze checks, audio-video sync) before any reel can enter `projects/queue/`.

2. **Lesson 1 — Movement (*The Illusion of Life*, 1981, Frank Thomas & Ollie Johnston)**
   - **Never linear constant velocity**: Nothing real moves at one steady speed. Every entrance and exit uses deliberate `ease-in` / `ease-out`.
   - **Anticipation**: Pull back slightly (scale dip, subtle counter-tilt, or opacity pre-swell) right before a jump, transition, or kinetic impact word lands.
   - **Follow-through & Overlapping Action**: Secondary parts keep moving after the body stops (swinging pendant lamp wire lag, particle drift inertia, subtle post-impact word glow settle/overshoot).

3. **Lesson 2 — Light (Single Brightest Focal Point)**
   - *"Your eye goes to the brightest spot on the screen. Cheap videos light everything the same, so your eye has nowhere to land."*
   - Keep backgrounds dark so one intentional light source, rim edge, or luminous typography focal point commands 100% of viewer attention.

4. **Lesson 3 — Sound (Weight)**
   - Sync visual hits, clock ticks, light flickers, and cut transitions to audible transients/SFX or musical drops so every movement feels heavy and physical.

---

## Part 2: Visual Style & Lyric Staging Rules (`@lokilevelup`)

1. **Dark Minimalist Silhouette & Prop World (No Generic 3D Humans/Cars)**
   - Pitch-black / obsidian negative-space stage (`#050203`) with subtle film grain and slow floating dust motes.
   - Single warm/crimson volumetric cone or spotlight (`#C01818`–`#FF2E2E` + warm amber core `#FFE4C4`) with sharp red **rim-light contour** on minimalist vector/2.5D silhouettes (never rigid Mixamo/RPM human models or cluttered flat 3D street geometry).
   - **One Clean Symbolic Hero Visual per Musical Beat**: e.g., slumped chair silhouette under a gently swaying hanging bulb; concentric dashed red pulse rings; luminous vintage Roman-numeral clock with moving hands; lit newspaper broadsheets or floating embers synced to the exact lyric metaphor.

2. **Editorial Dual-Contrast Typography**
   - Contrast **Serif Italic** (soft off-white `#F5ECE6` for setup/emotional phrases) against **Bold Condensed All-Caps Sans** (high-contrast white or glowing crimson with floor reflection or ghost motion echo for impact punch words).
   - Compose typography *into* the illuminated scene layout rather than pinning uniform subtitle bars at the bottom edge.
