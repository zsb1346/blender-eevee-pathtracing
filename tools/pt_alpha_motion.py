"""EEVEE PT transparency regression. Use a factory-startup background process only.

blender -b --factory-startup --gpu-backend vulkan --python-exit-code 1 \
  --python tools/pt_alpha_motion.py -- --out D:/temp/alpha --scale 67 --denoiser NONE

Left: checker coverage on a second layer. Right: directly over world. Both
are behind the same translucent plane. Static frames, pan, alpha sweep.
"""
from array import array
import argparse
import math
from pathlib import Path
import sys

import bpy


def plane(name, x, z, width, color, opacity):
    bpy.ops.mesh.primitive_plane_add(size=2, location=(x, 0, z))
    obj = bpy.context.object
    obj.scale = (width / 2, 5, 1)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    obj.data.materials.append(mat)
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (0, 0, 0, 1)
    bsdf.inputs['Specular IOR Level'].default_value = 0
    bsdf.inputs['Emission Color'].default_value = (*color, 1)
    bsdf.inputs['Emission Strength'].default_value = 1
    alpha = bsdf.inputs['Alpha']
    if opacity is None:
        checker = mat.node_tree.nodes.new('ShaderNodeTexChecker')
        checker.inputs['Scale'].default_value = 12
        mat.node_tree.links.new(checker.outputs['Fac'], alpha)
    else:
        alpha.default_value = opacity
    return alpha


def validate_frames(paths):
    # Read saved pixels, not just operator status: a failed Vulkan pipeline can
    # produce a complete sequence of nearly black PNGs with one LSB of dithering.
    red = []
    previous_checker = None
    for index, path in enumerate(paths):
        image = bpy.data.images.load(str(path), check_existing=False)
        try:
            width, height = image.size
            if (width, height) != (384, 216):
                raise RuntimeError(f'Unexpected frame dimensions {width}x{height}: {path}')
            pixels = array('f', [0]) * (width * height * 4)
            image.pixels.foreach_get(pixels)
            if max(pixels[0::4]) < 0.02:
                raise RuntimeError(f'No visible front emission: {path}')
            # Frames 1-3 have no camera or material motion. The right-hand red
            # mean alone cannot detect a flickering generated checker on the left.
            # Compare pixels, not just means: parity flips can cancel in the mean.
            if index < 3:
                green = [pixels[(y * width + x) * 4 + 1]
                         for y in range(height // 16, 15 * height // 16)
                         for x in range(width // 32, 15 * width // 32)]
                center = sum(green) / len(green)
                contrast = math.sqrt(sum((v - center) ** 2 for v in green) / len(green))
                if not math.isfinite(contrast) or contrast < 0.02:
                    raise RuntimeError(f'Missing checker contrast: {path} ({contrast:.5f})')
                if previous_checker is not None:
                    delta = sum(abs(a - b) for a, b in zip(previous_checker, green)) / len(green)
                    print(f'PT_CHECKER {path.name}: green_MAD={delta:.5f} contrast={contrast:.5f}')
                    # Allow subpixel jitter at tile edges, not widespread parity changes.
                    if delta > 0.25 * contrast:
                        raise RuntimeError(f'Static checker flicker: {path} ({delta:.5f})')
                previous_checker = green
            # Right-hand interior looks directly through the plane at the world
            # for all zero-angle frames. Only compare those frames for the sweep.
            samples = [pixels[(y * width + x) * 4]
                       for y in range(height // 4, 3 * height // 4, 2)
                       for x in range(5 * width // 8, 7 * width // 8, 2)]
            mean = sum(samples) / len(samples)
            sigma = math.sqrt(sum((v - mean) ** 2 for v in samples) / len(samples))
            red.append(mean)
            print(f'PT_ALPHA {path.name}: red={mean:.5f} sigma={sigma:.5f}')
        finally:
            bpy.data.images.remove(image)
    if not red[6] < red[5] < red[7]:
        raise RuntimeError(f'Non-monotonic foreground response to Alpha: {red[5:]}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--scale', choices=('50', '67', '75', '100'), default='67')
    parser.add_argument('--denoiser', choices=('NONE', 'NRD_SH', 'DLSS_RR'), default='NONE')
    parser.add_argument('--legacy', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError('Use a background process with --factory-startup and no .blend')
    args.out.mkdir(parents=True, exist_ok=False)
    scene = bpy.context.scene
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    bpy.ops.object.camera_add(location=(0, 0, 5), rotation=(0, 0, 0))
    camera = scene.camera = bpy.context.object
    camera.data.lens = 42
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get('Background').inputs['Color'].default_value = (0.01, 0.02, 0.5, 1)
    plane('Checker', -3, -1, 6, (0.02, 0.8, 0.01), None)
    alpha = plane('Front', 0, 0, 12, (0.9, 0.01, 0.01), 0.45)
    def set_opacity(current_scene, *_):
        alpha.default_value = {7: 0.15, 8: 0.85}.get(current_scene.frame_current, 0.45)

    bpy.app.handlers.frame_change_pre.append(set_opacity)
    for frame, degrees in [(1, 0), (3, 0), (4, 17), (5, -17), (6, 0), (8, 0)]:
        camera.rotation_euler.y = math.radians(degrees)
        camera.keyframe_insert(data_path='rotation_euler', frame=frame)
    scene.frame_start, scene.frame_end = 1, 8
    scene.frame_set(1)
    render = scene.render
    render.engine = 'BLENDER_EEVEE'
    render.resolution_x, render.resolution_y, render.resolution_percentage = 384, 216, 100
    render.image_settings.file_format = 'PNG'
    render.filepath = str(args.out.resolve() / 'frame_')
    ee = scene.eevee
    ee.use_raytracing = True
    ee.ray_tracing_method = 'PATH_TRACING'
    ee.pathtracing_preset = 'BALANCED'
    ee.pathtracing_tracing_backend = 'RAYGEN_SER' if args.legacy else 'AUTO'
    ee.pathtracing_denoiser_backend = args.denoiser
    ee.pathtracing_res_scale_mode = args.scale
    ee.pathtracing_seq_enable = True
    ee.pathtracing_seq_mode = 'FAST_AI'
    ee.pathtracing_seq_samples = 1
    ee.pathtracing_seq_warmup = 0
    ee.pathtracing_seq_discard_first = 0
    ee.taa_render_samples = 1
    try:
        result = bpy.ops.render.render(animation=True)
    finally:
        bpy.app.handlers.frame_change_pre.remove(set_opacity)
    paths = sorted(args.out.glob('frame_*.png'))
    if 'FINISHED' not in result or len(paths) != 8:
        raise RuntimeError('Incomplete sequence')
    validate_frames(paths)
    print('PT_ALPHA_SEQUENCE_OK', args.out)


if __name__ == '__main__':
    main()
