# STM32HWEncoder angle reset regression

This fork branch contains a test fixture for the upstream driver change. Only the driver change is proposed upstream. The test sets CNT in RAM and controls the microsecond clock. It never calls hardware init. Do not flash this sketch.

## Host run

Use Git, Python 3.10+ and g++ with C++17. In a fresh clone of this fork on the test/stm32-encoder-reference branch, run the following from its root. Use a full clone or fetch the two driver commits first.

    git clone https://github.com/simplefoc/Arduino-FOC.git ../simplefoc-core
    git -C ../simplefoc-core checkout --detach ae7b3add93b7ddb863cbb21ed31aae44330ae216
    git worktree add --detach ../drivers-before 1f67e02e685118fff8442669157e21a4aee13b5c
    git worktree add --detach ../drivers-after 6bbf8ace45d355c7d07f66ba49398f3cddd9aca2
    python extras/stm32-encoder-reference/host_check.py ../simplefoc-core ../drivers-before
    python extras/stm32-encoder-reference/host_check.py ../simplefoc-core ../drivers-after

The baseline should exit 1 after printing the counters. The patched run should exit 0. Pass --cxx with the path to g++ if needed. The host fixture compiles the real encoder, Sensor and normalization code with minimal Arduino/HAL declarations. On Windows only, it removes the GCC weak attribute in a temporary copy of foc_utils.cpp to allow MinGW linking. This workaround is not used for the ARM build.

The first eight rows list previous speed, CNT, immediate angle, immediate speed, angle and speed after one stationary update, angle and speed after one count, and final turn count. Angles are in radians and speeds in rad/s. The sweep covers four PPR values (250, 1024, 4096 and 16384) and 4097 requested angles per PPR. The separate early-motion test moves one count across zero in either direction before the first reading, polls after 20 µs and samples again after 1 ms.

## Optional ARM check

Use Arduino CLI with STM32duino 2.12.0, GNU Arm objcopy and nm in PATH, and Python with Unicorn 2.1.4. Use an isolated sketchbook with no conflicting library versions. From the same directory as above, run each command on a single line.

    arduino-cli compile --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 --library ../simplefoc-core --library ../drivers-before --build-path ../before-f103 extras/stm32-encoder-reference/encoder_probe
    python extras/stm32-encoder-reference/run_arm.py ../before-f103/encoder_probe.ino.elf
    arduino-cli compile --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 --library ../simplefoc-core --library ../drivers-after --build-path ../after-f103 extras/stm32-encoder-reference/encoder_probe
    python extras/stm32-encoder-reference/run_arm.py ../after-f103/encoder_probe.ino.elf --fixed

The emulator initializes .data, provides zeroed RAM, intercepts the clock function and executes setup() on a Cortex-M3. Both runs should exit 0, the first after reproducing the original behavior. The eight cases exercise positive, negative, multi-turn, stale-speed and wrap inputs. No STM32 peripherals are mapped. The host-only sweep and the early-motion test are additional checks. This cannot verify electrical behavior, index interrupts, concurrent timer updates or shaft motion.

OpenAI Codex assisted with the investigation, test code and driver patch.
