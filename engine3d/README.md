# Vynox Dual-3D Cinema Studio (`engine3d/`)

Zero-cost ($0 forever), local 3D animation & spatial cinema engine combining:
- **Engine A (`vfx_mesh/`)**: Headless Three.js WebGL renderer (`puppeteer-core` + local `three` ESM + `/usr/bin/google-chrome`) supporting rigged `.glb` skeletal animations, ACES Filmic tone mapping, soft directional shadows, shadow-catcher floors, and 3D volumetric particles.
- **Engine B (`spatial_parallax/`)**: Depth Anything V2 Small (`ONNX Runtime` CPU) monocular Z-depth extraction + multi-layer disocclusion-aware 3D spatial camera parallax & shallow Z-bokeh.

## Quick Commands

```bash
# 1. Extract neural 3D Z-depth map
python3 engine3d/studio.py depth input.jpg --out depth.png

# 2. Engine B: Standalone fast 3D spatial parallax video
python3 engine3d/studio.py parallax input.jpg --motion orbit_dolly --duration 5 --bokeh 0.4 --out out.mp4

# 3. Engine A + B: Combined Three.js 3D displaced depth-mesh + skeletal .glb VFX + 3D particles
python3 engine3d/studio.py vfx --bg scene.jpg --depth auto --model Soldier.glb --anim Walk --duration 5 --out vfx.mp4
```
