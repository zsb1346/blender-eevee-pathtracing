# Current EEVEE PT architecture and invariants

This document describes the Compute RayQuery test snapshot and the contracts used to review it. The contracts are requirements, not claims that each path already meets them. See [STATUS](STATUS.md) for measured results.

## Execution model

```text
Depsgraph / EEVEE G-buffer / native node evaluation
                     |
         scene and material synchronization
                     |
       maintained Compute RayQuery passes
       primary -> prepare indirect -> bounce -> resolve
                     |
 typed material evaluation + BSDF/path state
                     |
 NEE/MIS + optional ReGIR/SHaRC/RPTE proposals
                     |
       radiance and guide signal separation
                     |
          NRD or DLSS-RR, independently
                     |
              EEVEE Film/output
```

SER is retained only as a legacy setting. The renderer first tries wavefront Compute pipelines and creates a monolithic Compute fallback on failure. Experimental sampling and cache systems must be independently switchable.

### Direct-light paths to isolate

`pt_eval_direct()` chooses among explicit enumeration, local weighted reservoir sampling and NEE-AT. On primary hits with up to 16 local analytic lights, the analytic loop can bypass the grid and use one shadow test for a weighted winner. On a secondary hit requesting `multi_light_nee` with at most eight analytic lights, it enumerates them. Mesh emitters can still use NEE-AT. A scene with the ReGIR setting enabled does not guarantee its grid selected the light.

For larger sets, Global LightBVH and 3D ReGIR Onion share the final candidate selection. Verify the actual traversal probability, grid contribution weights, fallback draws and weight cap separately. The orbit regression compares equal views across passes; inspect both noise and mean brightness before concluding that a change is an improvement.

## Required contracts

### Scene and acceleration structures

- Every ray hit must map to the same instance, primitive, material slot and barycentric convention used to build the acceleration structure.
- Instance identity must remain stable across depsgraph evaluation and motion-vector history.
- Topology changes rebuild geometry; transform-only changes use a safe update path.
- Particle instances require explicit validation of birth/death identity, transforms, visibility and motion vectors.

### Material evaluation

- Node compilation has one typed socket contract shared by primary and secondary hits.
- Primary G-buffer shortcuts are legal only when they preserve all properties needed by the path integrator and denoiser.
- Continuous shader inputs remain continuous through bytecode, material records and BSDF evaluation. Keep clamping at documented semantic boundaries.
- Alpha coverage, transparent transmission, tint, IOR and roughness are distinct quantities.
- NPR nodes (`Shader to RGB` and EEVEE Material Lighting nodes) need an EEVEE-compatible fast path. Do not route parameter edits through expensive scene-wide shader recompilation.
- Unsupported nodes must be reported and have a documented fallback; silent constant substitution makes visual debugging unreliable.

### Light transport

- Each sampled proposal records its full selection PDF, conditional PDF and measure conversion.
- MIS uses PDFs in the same measure and includes all mixture components.
- BSDF value, cosine, sampling PDF, throughput and Russian Roulette probability are audited together.
- Emissive geometry and emissive particles need consistent hit-light and NEE treatment to avoid missing or double-counted energy.
- ReSTIR PT reuse requires valid shift mapping, Jacobians, path replay and temporal correlation controls. Keep it experimental until compared against an independent reference.

### Temporal reconstruction

- NRD inputs must match its expected normal/roughness encoding, view-space depth convention, motion-vector scale/direction, jitter convention and signal units.
- Camera movement is handled by valid motion and disocclusion rejection; history resets are reserved for invalid history domains (new session, incompatible resolution, cut, changed signal contract).
- Alpha changes and newly visible regions must invalidate history where surface identity/coverage is incompatible.
- DLSS-RR and NRD must be evaluated separately; do not infer one backend's correctness from the other.
- Denoisers are not substitutes for missing light transport or incorrect BSDFs.

## Render stages

1. Sync evaluated scene instances, mesh data, lights and material programs.
2. Update BLAS/TLAS only when their source data changes.
3. Prepare trace resolution, random sequence, camera transforms and history validity.
4. Unpack/resolve primary surface information and motion guides.
5. Trace primary and indirect paths; emit compact bounce jobs where wavefront scheduling is active.
6. Resolve light proposals, BSDF/MIS contributions and optional reuse systems.
7. Produce denoiser signals and guides with declared units and coordinate spaces.
8. Denoise/upscale and composite into EEVEE Film and render passes.
9. Read back output and validate all expected pixels/frames.

## Scope boundaries

The current stabilization milestone covers surface materials, alpha, glass, NPR, motion/disocclusion, emissive light and particles. Volume and hair require a separate architecture upgrade and are deferred. Shadow Catcher/Holdout remain isolated until lifecycle and render-result tests pass.

## Investigation references

- `docs/ROADMAP.md`: ownership lanes, scene corpus and release gates.
- `docs/STATUS.md`: verified snapshot and unresolved risks.
- `docs/REFERENCE_NOTES.md`: implementation and licensing boundary notes.
- `docs/HISTORICAL_FIX_NOTES.md`: Build18-era root-cause investigations, explicitly historical.
- NVIDIA RTXDI ReSTIR PT docs explain path recording, hybrid shift, Jacobian/PDF requirements, duplicate history and denoiser decorrelation: https://github.com/NVIDIA-RTX/RTXDI/blob/main/Doc/RestirPT.md
- NVIDIA NRD docs describe guide contracts and state that transparency/volumetrics need a separate strategy: https://github.com/NVIDIA-RTX/NRD
- Blender 5.3 EEVEE release notes describe Material Lighting nodes: https://developer.blender.org/docs/release_notes/5.3/eevee
