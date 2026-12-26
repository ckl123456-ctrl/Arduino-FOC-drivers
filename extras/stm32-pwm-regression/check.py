"""Compare pinned STM32 PWM revisions without editing either checkout."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
FOC = "ae7b3add93b7ddb863cbb21ed31aae44330ae216"
DRIVERS = {
    "baseline": "1f67e02e685118fff8442669157e21a4aee13b5c",
    "angle": "2ba12d3540bc377ba7cb9b244eac250244a6008d",
    "frequency": "42719f256a5d104f883517c0468a15149e5c3cf7",
    "combined": "8853ca0b52e7dc82ca44b9667acc5728f31c94c3",
}


def export(repo, commit, dest):
    archive = dest.with_suffix(".zip")
    subprocess.run(["git", "-C", str(repo), "-c", "core.autocrlf=false",
                    "archive", "--format=zip", "-o", str(archive), commit,
                    "--", "src", "library.properties"], check=True)
    with zipfile.ZipFile(archive) as z:
        z.extractall(dest)


def host(work, variant):
    exe = work / "check.exe"
    subprocess.run(["g++", "-std=gnu++17", "-O2", "-Ihost", "-Ilibs/drivers/src",
                    "-Ilibs/core/src", "host/check.cpp",
                    "libs/drivers/src/encoders/stm32pwmsensor/STM32MagneticSensorPWM.cpp",
                    "libs/core/src/common/base_classes/Sensor.cpp", "-o", str(exe)],
                   cwd=work, check=True)
    result = subprocess.run([str(exe)], cwd=work, stdout=subprocess.PIPE, text=True)
    print(result.stdout, end="")
    code, marker = (1, "FAIL") if variant == "baseline" else (0, "PASS")
    if result.returncode != code or result.stdout.strip().splitlines()[-1:] != [marker]:
        raise SystemExit(f"Unexpected result for {variant}")
    if variant == "baseline" and "low_errors=412 high_errors=58618" not in result.stdout:
        raise SystemExit("Did not reproduce the original out-of-range error counts")


def arm(work, variant):
    from run_arm import run
    build = work / "build"
    subprocess.run(["arduino-cli", "compile", "--jobs", "4", "--fqbn",
                    "STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8",
                    "--build-path", str(build), "--libraries", str(work / "libs"),
                    str(work / "arm_probe")], check=True)
    run(build, variant)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core", type=Path, help="local Git clone of simplefoc/Arduino-FOC")
    parser.add_argument("--arm", action="store_true", help="build and emulate all four F103 variants")
    args = parser.parse_args()
    for label, revision in DRIVERS.items():
        if not args.arm and label not in ("baseline", "angle"):
            continue
        print(f"--- {label}: {revision[:7]} ---", flush=True)
        with tempfile.TemporaryDirectory(prefix="pwm_") as tmp:
            work = Path(tmp)
            (work / "libs").mkdir()
            export(args.core, FOC, work / "libs" / "core")
            export(HERE.parents[1], revision, work / "libs" / "drivers")
            folder = "arm_probe" if args.arm else "host"
            shutil.copytree(HERE / folder, work / folder)
            (arm if args.arm else host)(work, label)
    print("OK: all selected revisions matched their expected behaviour.")
