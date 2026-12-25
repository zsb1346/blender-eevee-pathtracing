# Current regression checklist

The previous checklist described Build18 and contained stale build paths. Its useful root-cause investigations are preserved in `HISTORICAL_FIX_NOTES.md` and must not be treated as current validation.

## Per-change evidence

- [ ] Identify source revision and dirty state.
- [ ] Confirm build directory CMake source root points to the intended worktree.
- [ ] Build and launch the resulting executable.
- [ ] Render all expected frames; validate dimensions and reject black/incomplete output.
- [ ] Compare raw output before judging a denoiser.
- [ ] Record GPU, driver, denoiser, resolution, scale, samples and feature toggles.
- [ ] Add or update a deterministic regression scene for the bug family.

## Release blockers: visible boiling

- [ ] Rotate the view over a glossy/part-metallic receiver. Repeat the same camera poses; compare direct and through-glass views.
- [ ] Compare NEE-AT off, LightBVH and 3D ReGIR Onion with more than 16 local lights, not just the eight-light enumeration path.
- [ ] Verify static and moving lights behind clear and rough glass. Cover point, area and emissive mesh lighting.
- [ ] Compare against a converged reference for mean brightness and highlights; do not trade flicker for darkening, blur or frozen noise.
- [ ] Repeat in the interactive viewport and animation, with and without denoisers. See [measured baseline](STATUS.md).

## Current priority corpus

- [ ] Alpha/cutout sweep from 0 to 1, static and animated.
- [ ] Glass roughness driven by constants, Noise, ColorRamp and animation.
- [ ] Primary versus reflected/refracted secondary material evaluation.
- [ ] Fast camera rotation and newly revealed regions.
- [ ] NRD, DLSS-RR and no-denoiser paths.
- [ ] Shader to RGB and EEVEE Material Lighting interactive edits.
- [ ] Particle visibility and emissive particle contribution to indirect lighting.
- [ ] Shadow Catcher/Holdout, cancel, repeat and shutdown.
- [ ] Large scene cold start and steady-state performance.

Passing compilation does not satisfy image or temporal checks. See `ROADMAP.md` for release gates.
