"""Run only the test sketch's setup() in emulated F103 flash and RAM."""
import argparse
import math
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_MCLASS, UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP, UC_CPU_ARM_CORTEX_M3


def run(build, variant):
    # Relative filenames also work on Windows toolchains that cannot open
    # non-ASCII pathnames. Never write a flash image to the user's project.
    with tempfile.TemporaryDirectory(prefix="pwm_arm_") as tmp:
        shutil.copyfile(build / "arm_probe.ino.elf", Path(tmp) / "probe.elf")
        subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", "probe.elf", "probe.bin"],
                       cwd=tmp, check=True)
        image = (Path(tmp) / "probe.bin").read_bytes()
        nm = subprocess.check_output(["arm-none-eabi-nm", "--defined-only", "probe.elf"],
                                     cwd=tmp, text=True)
    sym = {}
    for line in nm.splitlines():
        parts = line.split()
        if len(parts) == 3:
            sym[parts[2]] = int(parts[0], 16)

    # No STM32 peripherals are mapped. A hardware access fails the run.
    cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    cpu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M3)
    cpu.mem_map(0x08000000, 64 * 1024)
    cpu.mem_map(0x20000000, 20 * 1024)
    cpu.mem_write(0x08000000, image)
    size = sym["_edata"] - sym["_sdata"]
    cpu.mem_write(sym["_sdata"], bytes(cpu.mem_read(sym["_sidata"], size)))
    stop = 0x0800FFF0
    cpu.reg_write(UC_ARM_REG_SP, sym["_estack"])
    cpu.reg_write(UC_ARM_REG_LR, stop | 1)
    if variant in ("frequency", "combined"):
        cpu.mem_write(sym["probe_zero"], struct.pack("<I", 1))
    cpu.emu_start(sym["setup"] | 1, stop, count=200000)
    if cpu.reg_read(UC_ARM_REG_PC) != stop:
        raise RuntimeError("setup() failed to return within the instruction budget")

    hz = struct.unpack("<6I", cpu.mem_read(sym["observed_hz"], 24))
    rad = struct.unpack("<5f", cpu.mem_read(sym["observed_rad"], 20))
    zero_status, = struct.unpack("<i", cpu.mem_read(sym["zero_status"], 4))
    print(f"F103 {variant} | requested Hz = default, 250, 2000")
    print(f"STM32MagneticSensorPWM = {hz[:3]} | STM32SpeedDirInput = {hz[3:]}")
    print("ticks [152, 412, 3664, 6917, 6918] in rad =", [f"{x:.9g}" for x in rad])
    if variant in ("frequency", "combined"):
        print("STM32PWMInput::initialize() for 0 Hz =", zero_status)
        if hz != (1000, 250, 2000) * 2 or zero_status != -11:
            raise RuntimeError("incorrect frequency forwarding or 0 Hz guard")
    elif hz[:3] != (1000, 1000, 1000):
        raise RuntimeError("unexpected reference sensor frequencies")
    # The unfixed speed constructor reads an uninitialised member. Never
    # require any particular value for those three samples in a baseline.
    if not (rad[1] == 0 and abs(rad[2] - (3664 - 412) * math.tau / (6917 - 412)) < 1e-6
            and abs(rad[3] - math.tau) < 1e-6):
        raise RuntimeError("in-range angle mismatch")
    if variant in ("angle", "combined"):
        if rad[0] != 0 or rad[4] != rad[3]:
            raise RuntimeError("angle did not saturate at the endpoints")
    elif not (rad[0] > 1e6 and rad[4] > rad[3]):
        raise RuntimeError("original out-of-range behaviour not reproduced")
    print("PASS: observations matched this revision's expected behaviour")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("variant", choices=["baseline", "angle", "frequency", "combined"])
    args = parser.parse_args()
    run(args.build, args.variant)
