# SPDX-License-Identifier: GPL-2.0-or-later
"""Read-only Geo27t package and arithmetic checks, not a Blender or driver test."""

import argparse
import hashlib
import math
from pathlib import Path
from random import Random


ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / 'patches' / '0001-eevee-pathtracing.patch'
DIGEST = '1a2fb8c02f9589c8c98037d6066a0157c8e11e6f35edfaa969ce7ce17205b88f'


def check_source(source):
    eevee = source / 'source/blender/draw/engines/eevee'

    def read(name):
        return (eevee / name).read_text(encoding='utf-8')

    cpp = read('eevee_pathtracing.cc')
    core = read('shaders/pt_trace_core.slangh')
    header = read('eevee_pt_streaming.hh')
    assert 'std::min<size_t>(524288, GPU_max_storage_buffer_size() / 192u)' in cpp
    assert cpp.index('if (needed_aux > GPU_max_storage_buffer_size()') < cpp.index(
        'gpu_->aux_buf.resize(needed_aux)')
    assert 'gpu_->job_counter_buf.resize(8)' in cpp
    assert 'out_job_counter_buf[6] = uint(srt.wave_rows)' in read(
        'shaders/eevee_pathtracing_gbuf_unpack.bsl.hh')
    assert 'pt_job_counter_buf[4]' in read('shaders/pt_primary.slang')
    prepare = read('shaders/pt_prepare_indirect.slang')
    assert 'pt_job_counter_buf[5] = y;' in prepare
    assert 'pt_job_counter_buf[4] = y + rows;' in prepare
    resolve = read('shaders/pt_resolve.slang')
    assert 'pt_job_counter_buf[5]' in resolve and 'pt_job_counter_buf[0] = 0u' in resolve
    assert 'pt_queue_index(px_idx)' in core
    assert 'uint global_idx = px_idx + pt_job_counter_buf[5] * res.x' in core
    assert 'rpte_res_curr[global_idx]' in core and 'rpte_res_curr[px_idx]' not in core
    assert 'InterlockedMax(prof_buf[256u + idx]' in core
    assert 'uint32_t prof_raw[256 + PT_MAX_MAT_TEXTURES]' in cpp
    assert 'GPU_storagebuf_sync_to_host(gpu_->prof_buf)' in cpp
    assert 'job.sync == gpu_->sync_id' in cpp and 'entry.packed_token == job.token' in cpp
    assert 'BKE_image_packed_decode_is_current(ima, job.token)' in cpp
    assert 'gpu_->retired_textures.append({entry.gpu_tx, 4})' in cpp
    assert cpp.index('stream.select(') < cpp.index('last_sync_skipped_ = gpu_->skip_sync')
    assert 'meshopt_SimplifyLockBorder' in cpp and 'meshopt_spatialSortRemap' in cpp
    assert 'pages->models.append(object_to_world)' in cpp
    assert 'live + delta > detail_budget' in header
    print('Source markers: OK (not compilation)')


def check_bands(rng):
    cases = [(1, 1), (2560, 1600), (1920, 1080), (2560, 1440), (3840, 2160),
             (4097, 1111), (8192, 4095), (16383, 24), (777, 9), (1280, 720)]
    cases.extend((rng.randrange(1, 8193), rng.randrange(1, 5000)) for _ in range(1200))
    for width, height in cases:
        rows = min(height, 524288 // width // 8 * 8)
        capacity = width * rows
        assert rows > 0 and capacity <= 524288 and capacity * 3 <= 65535 * 64
        count = 0
        for y in range(0, height, rows):
            assert count == y * width
            length = min(rows, height - y)
            count += length * width
            assert (length + 7) // 8 * 8 <= rows or y + length == height
            for local in (0, length * width - 1, rng.randrange(length * width)):
                absolute = local + y * width
                py, px = divmod(absolute, width)
                assert y <= py < y + length
                assert ((py * width + px - y * width) & 0xffffff) == local
                assert local * 3 + 2 < capacity * 3
        assert count == width * height
        if (width, height) in cases[1:5]:
            print(f'{width}x{height}: {math.ceil(height / rows)} bands; '
                  f'scratch {count * 464 / 2**20:.2f} -> {capacity * 464 / 2**20:.2f} MiB')


def check_mips(rng):
    # Power-of-two source: pre-clamp footprint must not lock us to the coarse mip.
    for _ in range(20000):
        edge = 2 ** rng.randrange(7, 15)
        level = rng.randint(0, int(math.log2(edge)) - 7)
        lod = rng.uniform(-9, 15)

        def requested(shift):
            exponent = math.ceil(math.log2(edge >> shift) - (lod - shift))
            return 1 << min(15, max(0, exponent))

        demand = requested(level)
        assert demand == requested(0)
        goal = 0
        while edge >> (goal + 1) >= max(128, demand):
            goal += 1
        assert edge >> goal >= max(128, min(edge, demand))


def check_pages(rng):
    for size in (1024, 4095, 8192, 8193, 10000, 100000, 7960991):
        groups = math.ceil(size / 8192)
        spans = [(size * i // groups, size * (i + 1) // groups) for i in range(groups)]
        assert spans[0][0] == 0 and spans[-1][1] == size
        assert all(1024 <= end - start <= 8192 for start, end in spans)
        assert all(a[1] == b[0] for a, b in zip(spans, spans[1:]))
    for _ in range(1000):
        budget = rng.randrange(20000, 524289)
        pages = sorted(((rng.random() * 3, rng.randint(1, 8192)) for _ in range(200)), reverse=True)
        fine = set()
        used = 0
        for i, (_, delta) in enumerate(pages):
            if rng.getrandbits(1) and used + delta <= budget:
                fine.add(i)
                used += delta
        wanted = cut = 0
        for priority, delta in pages:
            if priority < 1 or wanted + delta > budget:
                break
            wanted += delta
            cut += 1
        # Fixed priorities, worst-case 8192 source triangles per affected page.
        for _ in range(20):
            work = 0
            for enable in (False, True):
                for i, (_, delta) in enumerate(pages):
                    if work >= 131072:
                        break
                    if (i < cut) != enable or (i in fine) == enable:
                        continue
                    if enable and used + delta > budget:
                        continue
                    if enable:
                        fine.add(i)
                        used += delta
                    else:
                        fine.remove(i)
                        used -= delta
                    work += 8192
                    assert 0 <= used <= budget
            if not work:
                break
        assert fine == set(range(cut)) and used == wanted


def main():
    if not __debug__:
        raise SystemExit('Run without -O; these checks use assertions.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, help='Blender root with the Geo27t patch applied')
    args = parser.parse_args()
    assert hashlib.sha256(PATCH.read_bytes()).hexdigest() == DIGEST, 'Geo27t patch mismatch'
    print('Patch SHA-256:', DIGEST)
    if args.source:
        check_source(args.source)
    rng = Random(27)
    check_bands(rng)
    check_mips(rng)
    check_pages(rng)
    print('CPU models only: 1210 shapes, 20000 mip requests, 7 partitions, 1000 budget transitions OK')


if __name__ == '__main__':
    main()
