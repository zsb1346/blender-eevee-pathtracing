# Reference implementations, papers and licensing boundaries

## What to learn

### NRD and NRD-Sample

Use NRD-Sample to compare signal contracts, resource lifetime, history reset policy, motion/jitter conventions and transparent-surface strategies. Fast-motion stability is evidence that its history and disocclusion handling are coherent in that sample; it does not prove its scene/material architecture transfers directly to EEVEE.

NRD expects valid guides and correctly normalized inputs. NVIDIA's NRD documentation describes normal/roughness, viewZ and motion-vector inputs, and notes that transparency and volumetrics require separate strategies. Keep NRD as a denoiser behind a narrow adapter; avoid coupling the integrator's material ABI to one denoiser.

Source: https://github.com/NVIDIA-RTX/NRD

### RTXDI / ReSTIR PT

The public RTXDI ReSTIR PT documentation emphasizes consistent path-recording callbacks, hybrid shift mapping, replay, Jacobians/PDFs, duplication-aware history confidence and decorrelation for DLSS-RR. These details are useful audit criteria. The project should not copy the full RTXPT/NRD-Sample renderer architecture, and RPTE remains experimental until an independent unbiasedness and stability comparison passes.

Source: https://github.com/NVIDIA-RTX/RTXDI/blob/main/Doc/RestirPT.md

Related papers linked by RTXDI include Generalized Resampled Importance Sampling (Lin et al., SIGGRAPH 2022), ReSTIR PT Enhanced, and compatibility-guided neighbor selection. Paper results describe the paper's estimator and test scenes; they are not validation of this integration.

### ReGIR and resampling weights

The [RTXDI integration guide](https://github.com/NVIDIA-RTX/RTXDI/blob/main/Doc/Integration.md) distinguishes grid presampling from light sampling at a shading point. Review the stored reservoir contribution weight separately from the probability of selecting a grid slot. [Conditional Resampled Importance Sampling and ReSTIR](https://research.nvidia.com/labs/rtr/publication/kettunen2023conditional/) discusses why random contribution weights need not be pointwise reciprocal PDFs. These are audit criteria, not proof that the current estimator is unbiased.

### Blender EEVEE material lighting

Blender 5.3 documents Light Accumulation, Light Info, Light Evaluation, Shadow Raycast, light-mode Attribute and Light Space Vector Transform nodes. These nodes define an EEVEE-specific per-light workflow. Preserve it through a native fast NPR bridge and test interactive changes in the material editor.

Source: https://developer.blender.org/docs/release_notes/5.3/eevee

### Cycles comparison

Cycles is a useful reference for material and transport behavior when scene, camera, light units, color management, sampling and exposure are matched. It is not a bit-exact oracle for an intentionally real-time approximation. Reports should isolate direct lighting, indirect lighting, transmission and denoising differences.

## Integration principles

- Reuse algorithms and published contracts, not unexamined application architecture.
- Keep denoiser integration behind an adapter with explicit units, coordinate spaces and history validity.
- Keep experimental reservoirs optional and compare against a no-reuse baseline.
- Benchmark the actual Blender node and scene workflow, including material edits and cold start.
- Add a regression scene for each adopted technique.

## Licensing

Blender-derived changes in this repository follow GPL-2.0-or-later. NRD, NRI, DLSS/NGX and other SDK components have separate licenses. Do not copy third-party sample implementation code into Blender without reviewing its license and distribution terms. Keep external SDK binaries out of this repository unless their license explicitly permits redistribution.
