"""Regression for a discontinuous rough glass lobe and unstable lighting behind glass.

Run inside Blender with -b --factory-startup --gpu-backend vulkan --python-exit-code 1.
A narrow luminous card must not disappear when roughness crosses 0.35. The NEE
case uses a diffuse receiver and small lights; it reports variance rather than
requiring every Monte Carlo sample to have identical brightness. With --orbit,
compare two identical camera passes, not adjacent views with moving highlights.
Use --lights 20 to cross both small-set thresholds; --no-glass isolates hit 0.
"""
import argparse
from array import array
import json
import math
from pathlib import Path
import statistics
import sys

import bpy


def surface(name, z, half_width):
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, z))
    obj = bpy.context.object
    obj.scale = (half_width, 6, 1)
    mat = bpy.data.materials.new(name)
    obj.data.materials.append(mat)
    if mat.node_tree is None:
        mat.use_nodes = True
    return mat


def make_glass(args):
    mat = surface('Dielectric', 0, 5)
    mat.thickness_mode = 'SPHERE'
    tree = mat.node_tree
    bsdf = tree.nodes.get('Principled BSDF')
    if args.shader == 'glass':
        bsdf = tree.nodes.new('ShaderNodeBsdfGlass')
        bsdf.inputs['Color'].default_value = (1, 1, 1, 1)
        tree.links.new(bsdf.outputs[0], tree.nodes.get('Material Output').inputs['Surface'])
    else:
        bsdf.inputs['Base Color'].default_value = (1, 1, 1, 1)
        bsdf.inputs['Transmission Weight'].default_value = 1
    bsdf.inputs['IOR'].default_value = args.ior
    control = bsdf.inputs['Roughness']
    if args.noise:
        noise = tree.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 14
        scale = tree.nodes.new('ShaderNodeMath')
        scale.operation = 'MULTIPLY'
        scale.inputs[1].default_value = .20
        tree.links.new(noise.outputs['Fac'], scale.inputs[0])
        bias = tree.nodes.new('ShaderNodeMath')
        bias.operation = 'ADD'
        tree.links.new(scale.outputs[0], bias.inputs[0])
        tree.links.new(bias.outputs[0], control)
        control = bias.inputs[1]
    return control


def make_receiver(args):
    card = surface('Receiver', -2, 5 if args.lights else .48)
    bsdf = card.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (.65, .65, .65, 1) if args.lights else (0, 0, 0, 1)
    bsdf.inputs['Roughness'].default_value = .7
    bsdf.inputs['Specular IOR Level'].default_value = 0
    if args.glossy:
        bsdf.inputs['Metallic'].default_value = .65
        bsdf.inputs['Roughness'].default_value = .32
        bsdf.inputs['Specular IOR Level'].default_value = .5
    if not args.lights:
        bsdf.inputs['Emission Color'].default_value = (1, .8, .5, 1)
        bsdf.inputs['Emission Strength'].default_value = 1.5
    for i in range(args.lights):
        angle = math.tau * i / args.lights
        bpy.ops.object.light_add(type='POINT', location=(1.2 * math.cos(angle), 1.2 * math.sin(angle), -.45))
        light = bpy.context.object.data
        light.energy = 120 / args.lights
        light.shadow_soft_size = 0
        light.color = ((1, .22, .06), (.2, 1, .18), (.11, .33, 1))[i % 3]


def metrics(path):
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        width, height = image.size
        assert (width, height) == (384, 216)
        data = array('f', [0]) * (width * height * 4)
        image.pixels.foreach_get(data)
        signal = [data[(y * width + x) * 4 + 1] for y in range(45, 171) for x in range(173, 211)]
        if not all(math.isfinite(v) for v in signal):
            raise RuntimeError(f'Invalid pixels: {path}')
        return statistics.mean(signal), statistics.pstdev(signal), signal
    finally:
        bpy.data.images.remove(image)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--scale', choices=('50', '67', '75', '100'), default='100')
    parser.add_argument('--denoiser', choices=('NONE', 'NRD_SH', 'DLSS_RR'), default='NONE')
    parser.add_argument('--shader', choices=('glass', 'principled'), default='glass')
    parser.add_argument('--ior', default=1.45, type=float)
    parser.add_argument('--lights', default=0, type=int, choices=(0, 1, 3, 8, 20))
    parser.add_argument('--sampling', choices=('OFF', 'LIGHT_BVH', 'REGIR'), default='OFF')
    parser.add_argument('--sharc', action='store_true')
    parser.add_argument('--restir', action='store_true')
    parser.add_argument('--noise', action='store_true')
    parser.add_argument('--sweep', action='store_true')
    parser.add_argument('--orbit', action='store_true', help='Repeat an eight-frame camera move twice')
    parser.add_argument('--no-glass', action='store_true', help='View the lit surface directly')
    parser.add_argument('--glossy', action='store_true', help='Use a partially metallic receiver')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if (args.orbit or args.no_glass or args.glossy) and not args.lights:
        parser.error('--orbit, --no-glass and --glossy require --lights > 0')
    if args.lights and args.sweep:
        parser.error('Use a fixed roughness for the light variance test, not --sweep')
    if args.no_glass and args.noise:
        parser.error('--noise drives glass roughness and requires glass')
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError('Start a new background process with no input .blend')
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=False)
    scene = bpy.context.scene
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    bpy.ops.object.camera_add(location=(0, 0, 5), rotation=(0, 0, 0))
    scene.camera = bpy.context.object
    scene.camera.data.lens = 42
    scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0
    control = None if args.no_glass else make_glass(args)
    make_receiver(args)
    values = ([0.0, .01, .019, .021, .035, .039, .041, .075, .1, .149, .151,
               .2, .3, .349, .351, .5, .8, 1.0] if args.sweep else
              ([.04] * 10 if args.lights else [0, .1, .149, .151, .3, .349, .351, .4, .6, .8, 1]))

    if args.orbit:
        # Orbit the center of the receiver at z=-2. Discard three lead-in frames.
        cycle = (0, 2, 4, 2, 0, -2, -4, -2)
        angles = (0, 0, 0) + cycle * 2
        values = [.04] * len(angles)
        for frame, degrees in enumerate(angles, 1):
            theta = math.radians(degrees)
            scene.camera.location = (7 * math.sin(theta), 0, 7 * math.cos(theta) - 2)
            scene.camera.rotation_euler = (0, theta, 0)
            scene.camera.keyframe_insert(data_path='location', frame=frame)
            scene.camera.keyframe_insert(data_path='rotation_euler', frame=frame)

    def set_input(s, *_):
        if control is not None:
            control.default_value = values[s.frame_current - 1] - (.1 if args.noise else 0)

    scene.frame_start, scene.frame_end = 1, len(values)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x, scene.render.resolution_y = 384, 216
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = str(args.out / 'frame_')
    ee = scene.eevee
    ee.use_raytracing = True
    ee.ray_tracing_method = 'PATH_TRACING'
    ee.pathtracing_preset = 'BALANCED'
    ee.pathtracing_denoiser_backend = args.denoiser
    ee.pathtracing_res_scale_mode = args.scale
    ee.pathtracing_use_sharc = args.sharc
    ee.pathtracing_use_neeat = args.sampling != 'OFF'
    ee.pathtracing_light_sampling = 'REGIR' if args.sampling == 'REGIR' else 'LIGHT_BVH'
    ee.pathtracing_use_restir_gi = args.restir
    ee.pathtracing_use_volume = False
    ee.pathtracing_max_bounces = 4
    ee.pathtracing_seq_enable = True
    ee.pathtracing_seq_mode = 'FAST_AI'
    ee.pathtracing_seq_samples = 1
    ee.pathtracing_seq_warmup = 0
    ee.pathtracing_seq_discard_first = 0
    ee.taa_render_samples = 1
    bpy.app.handlers.frame_change_pre.append(set_input)
    try:
        scene.frame_set(1)
        if 'FINISHED' not in bpy.ops.render.render(animation=True):
            raise RuntimeError('Render interrupted')
    finally:
        bpy.app.handlers.frame_change_pre.remove(set_input)
    rows = []
    previous = None
    first_pass = []
    for frame, value in enumerate(values, 1):
        mean, std, signal = metrics(args.out / f'frame_{frame:04d}.png')
        mad = statistics.mean(abs(a-b) for a, b in zip(previous, signal)) if previous else 0
        row = dict(roughness=None if args.no_glass else value, green=mean, sigma=std, mad=mad)
        if args.orbit:
            row['degrees'] = angles[frame - 1]
            phase = frame - 4
            if 0 <= phase < len(cycle):
                first_pass.append(signal)
            elif phase >= len(cycle):
                ref = first_pass[phase - len(cycle)]
                row['reference_frame'] = frame - len(cycle)
                row['repeat_mad'] = statistics.mean(abs(a - b) for a, b in zip(ref, signal))
        rows.append(row)
        previous = signal
    report = {'settings': vars(args), 'frames': rows}
    if args.orbit:
        report['repeat_mad'] = statistics.mean(r['repeat_mad'] for r in rows[-len(cycle):])
    elif args.lights:
        report['static_mad'] = statistics.mean(r['mad'] for r in rows[3:])
    else:
        report['roughness_jumps'] = [
            dict(from_value=a['roughness'], to_value=b['roughness'], delta=round(b['green'] - a['green'], 6))
            for a, b in zip(rows, rows[1:]) if abs(b['green'] - a['green']) > .08]
        pair = values.index(.349)
        assert values[pair + 1] == .351
        report['jump035'] = abs(rows[pair]['green'] - rows[pair + 1]['green'])
    (args.out / 'metrics.json').write_text(json.dumps(report, default=str, indent=2), encoding='utf8')
    print('PT_GLASS', [round(r['green'], 4) for r in rows], 'jump035', report.get('jump035'),
          'static_mad', report.get('static_mad'), 'repeat_mad', report.get('repeat_mad'))
    if min(r['green'] for r in rows) < .015:
        raise RuntimeError('Unexpected dark receiver')
    if report.get('jump035', 0) > .10:
        raise RuntimeError('Discontinuity at 0.35 roughness')
    if not args.lights and args.ior > 1.2 and rows[0]['green'] - rows[-1]['green'] < .08:
        raise RuntimeError('Roughness did not broaden the transmission lobe')
    print('PT_LIGHT_MEASURED' if args.lights else 'PT_GLASS_OK')


if __name__ == '__main__':
    main()
