"""Run encoder_probe.ino setup() from a Blue Pill F103C8 ELF in Unicorn 2.1.4."""
from pathlib import Path
import argparse
import math
import shutil
import struct
import subprocess
import tempfile

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP, UC_CPU_ARM_CORTEX_M3


def run(elf, fixed):
    with tempfile.TemporaryDirectory(prefix="enc-") as d:
        shutil.copyfile(elf, Path(d) / "encoder.elf")
        subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", "encoder.elf", "image.bin"], cwd=d, check=True)
        image = (Path(d) / "image.bin").read_bytes()
        output = subprocess.check_output(["arm-none-eabi-nm", "--defined-only", "encoder.elf"], cwd=d, text=True)
    sym = {}
    for line in output.splitlines():
        parts = line.split()
        if len(parts) == 3:
            sym[parts[2]] = int(parts[0], 16)
    cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    cpu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M3)
    cpu.mem_map(0x08000000, 64 * 1024)
    cpu.mem_map(0x20000000, 20 * 1024)
    cpu.mem_write(0x08000000, image)
    cpu.mem_write(sym["_sdata"], bytes(cpu.mem_read(sym["_sidata"], sym["_edata"] - sym["_sdata"])))
    times = []

    def clock(uc, address, size, data):
        now, = struct.unpack("<I", uc.mem_read(sym["probe_time"], 4))
        times.append(now)
        uc.reg_write(UC_ARM_REG_R0, now)
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

    entry = sym.get("_Z7_microsv", sym.get("micros"))
    if not entry:
        raise RuntimeError("No clock symbol in this build")
    cpu.hook_add(UC_HOOK_CODE, clock, begin=entry, end=entry)
    stop = 0x0800FFF0
    cpu.reg_write(UC_ARM_REG_SP, sym["_estack"])
    cpu.reg_write(UC_ARM_REG_LR, stop | 1)
    cpu.emu_start(sym["setup"] | 1, stop, count=500000)
    if cpu.reg_read(UC_ARM_REG_PC) != stop or not times:
        raise RuntimeError("The test did not return normally or the clock hook was missed")
    rows = list(struct.iter_unpack("<9f", cpu.mem_read(sym["observed"], 8*9*4)))
    for row in rows:
        print(",".join(f"{x:.9g}" for x in row))
    for k, row in enumerate(rows):
        previous, cnt, immediate, cached, stationary, speed, moved, tick_speed, turns = row
        direction = -1 if k == 4 else 1
        tick = math.tau / 4096
        if not all(math.isfinite(x) for x in row):
            raise RuntimeError(f"Non-finite data in case {k}")
        if abs(tick_speed - direction*tick*1000) > 0.002 or abs((moved-stationary)-direction*tick) > 5e-6:
            raise RuntimeError(f"One-tick motion mismatch in case {k}")
        if fixed and (not 0 <= cnt < 4096 or speed != 0 or cached != 0):
            raise RuntimeError(f"Bad counter or stale velocity in case {k}")
    if not fixed and not (rows[0][5] > 630 and rows[1][5] < -630 and rows[6][1] == 4096):
        raise RuntimeError("Original behavior was not reproduced")
    print("PASS", "patched" if fixed else "original reproduced", "clock calls", len(times))


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("elf", type=Path)
    cli.add_argument("--fixed", action="store_true")
    args = cli.parse_args()
    run(args.elf, args.fixed)
