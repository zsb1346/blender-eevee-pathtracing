# EEVEE PT development roadmap and acceptance matrix

## Engineering lanes

These lanes can be reviewed and developed independently, but integration occurs only through the shared material, path-state and history contracts.

### Lane A — Material semantics and VM

- Build a typed node IR with explicit socket conversion and range semantics.
- Add golden tests for Noise, Voronoi, Wave, Mapping, ColorRamp, Math, Vector Math, Mix, Bump, Normal Map, Geometry, Object Info, Light Path, Emission, Alpha, Transmission, Coat and IOR.
- Compare primary G-buffer, secondary VM and Cycles reference at fixed hit points.
- Fix continuous 0–1 behavior for roughness, transmission, coat and alpha.
- Preserve native EEVEE Material Lighting nodes and Shader to RGB as a fast NPR bridge.

**Gate:** no primary/secondary semantic mismatch above the configured tolerance on the material corpus; no UI interaction causes a full graph rebuild for a parameter-only edit.

### Lane B — Integrator and light transport

- Verify BSDF sampling/PDF, NEE, MIS, transmission, nested dielectrics and energy conservation.
- Glass roughness/noise sweep: roughness 0, .01, .05, .1, .25, .5, .75, 1; constant, Noise, animated Noise and ColorRamp inputs.
- Compare direct light, reflected light, refracted light, caustic-disabled and caustic-enabled modes.
- Keep ReGIR/SHaRC/RPTE independently switchable.

**Gate:** monotonic material sweeps, no systematic brightness discontinuity, no temporal flicker in a static scene, and measured energy error against Cycles within the scene-class budget.

### Lane C — Temporal reconstruction

- Treat disocclusion as a first-class state: MV, viewZ, normal, primitive/barycentric identity, alpha coverage and history age.
- Validate NRD and DLSS-RR separately and in combination with SHaRC/ReGIR/RPTE.
- Reset or decay histories on light/material/denoiser/resolution changes.
- Add new-area tests under camera rotation, translation, object motion and alpha changes.

**Gate:** new regions do not inherit stale history; no persistent ghost, flashing light, or denoiser color blob in the motion corpus.

### Lane D — Shadow Catcher / Holdout / render passes

- Validate buffer allocation, binding lifetime, image extent changes and render-result readback.
- Test catcher alone, holdout alone, both, Film Transparent, NRD, DLSS-RR, scaled tracing and animation.
- Run shutdown and canceled-render tests under a live Vulkan context.

**Gate:** zero GPU validation errors, zero VMA leaks/assertions, correct channel dimensions and no crash on normal, canceled or repeated renders.

### Lane E — Particles and emissive particles

- Add particle instances to scene synchronization and acceleration structures.
- Preserve particle motion vectors and stable instance identity.
- Promote emissive particle surfaces into the light representation with bounded update cost.
- Test thousands of particles, animated birth/death, motion blur, alpha, additive emission and indirect illumination.

**Gate:** particles render correctly in primary/secondary paths; emissive particles contribute to the world without flicker or unbounded light-list rebuilds.

### Lane F — Performance and cold start

- Cache static shader modules and pipeline layouts independently of material parameters.
- Move material specialization to compact runtime data where possible.
- Avoid default `GPU_finish`; profiling is opt-in.
- Measure cold start, first material edit, first frame, steady-state frame time, VRAM and pipeline cache hit rate.

**Gate:** no regression against the current approved performance budget; first frame and interactive material edits remain usable on the target RTX class.

### Lane G — QA, documentation and release hygiene

- Maintain deterministic scene generators and machine-readable reports.
- Keep only current docs and tests in the repository; archive historical notes outside the active README.
- Every bug fix adds a regression case or explains why one is impossible.
- Git checkpoint before each lane integration.

## Feature combination matrix

Every surface-scene release candidate runs these combinations:

| Tracing | SHaRC | ReGIR/NEE | RPTE | Denoiser | Scale |
|---|---:|---:|---:|---|---:|
| baseline | off | off | off | none | 100 |
| baseline | off | off | off | NRD | 100 |
| baseline | on | on | off | NRD | 100 |
| baseline | on | on | off | DLSS-RR | 67 |
| baseline | on | on | on | NRD | 100 |
| baseline | on | on | on | DLSS-RR | 67 |
| baseline | off | off | on | NRD | 100 |
| baseline | off | off | on | DLSS-RR | 67 |

RPTE remains experimental until all rows pass glass, disocclusion and unbiasedness checks. It must not be silently enabled by a preset during certification.

## Acceptance scene families

1. **Material sweep:** principled parameters driven by constants, Noise, Wave, Voronoi, ColorRamp, Mapping and animated values.
2. **Glass room:** rough glass, clear glass, nested panes, colored transmission, alpha blend and area lights behind glass.
3. **Fast motion:** camera pan/rotation, moving objects, thin geometry, new areas and light changes.
4. **NPR:** Shader to RGB, Material Lighting nodes, Light Evaluation, Light Accumulation and stylized ramps.
5. **Large scene:** many instances, linked assets, many lights and particle emitters.
6. **Shadow catcher:** catcher/holdout/film transparent and animation cancellation.
7. **Particles:** opaque, alpha, additive, emissive and rapidly changing particle populations.

## Definition of done

A release candidate is mature only when:

- the build is from the intended Git worktree and records its commit and dirty-file manifest;
- the full matrix renders without crash, black-frame false success or GPU validation failure;
- material sweeps are continuous and documented;
- Cycles comparisons meet the declared error budget;
- interactive edits remain responsive;
- cold-start and steady-state budgets are recorded;
- README, STATUS and DOCX changelog describe verified facts only.
