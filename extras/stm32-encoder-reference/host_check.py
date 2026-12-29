"""Pass SimpleFOC and Drivers source roots. This checks a single revision."""
from pathlib import Path
import argparse
import os
import shutil
import subprocess
import tempfile


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("core", type=Path)
    cli.add_argument("drivers", type=Path)
    cli.add_argument("--cxx", default="g++")
    args = cli.parse_args()
    cxx = shutil.which(args.cxx)
    if not cxx:
        cli.error("g++ not found")
    os.environ["PATH"] = str(Path(cxx).parent) + os.pathsep + os.environ["PATH"]
    here = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix="hwenc-") as directory:
        work = Path(directory)
        for name in ("encoder_probe", "host"):
            shutil.copytree(here / name, work / name)
        for name in ("base_classes/Sensor.h", "base_classes/Sensor.cpp", "foc_utils.h", "foc_utils.cpp", "time_utils.h"):
            f = work / "common" / name
            f.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(args.core / "src/common" / name, f)
        if os.name == "nt":
            # MinGW COFF cannot resolve this GCC weak symbol. Keep the function body intact.
            utils = work / "common/foc_utils.cpp"
            utils.write_bytes(utils.read_bytes().replace(b"__attribute__((weak)) ", b""))
        encoder = Path("encoders/stm32hwencoder")
        shutil.copytree(args.drivers / "src" / encoder, work / encoder)
        subprocess.run([cxx, "-std=gnu++17", "-O2", "-Ihost", "-I.", "host/test.cpp",
                        str(encoder / "STM32HWEncoder.cpp"), "common/base_classes/Sensor.cpp",
                        "common/foc_utils.cpp", "-o", "probe.exe"], cwd=work, check=True)
        return subprocess.run([str(work / "probe.exe")], cwd=work).returncode


if __name__ == "__main__":
    raise SystemExit(main())
