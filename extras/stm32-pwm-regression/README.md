# STM32 PWM input regression checks

This fork keeps the test code for [angle conversion #110](https://github.com/simplefoc/Arduino-FOC-drivers/pull/110) and [frequency forwarding #111](https://github.com/simplefoc/Arduino-FOC-drivers/pull/111) together. The two upstream pull requests are independent. These are local software checks and require no board.

## Reproduce the angle regression

Use Python 3, Git and a C++17-capable `g++` on your PATH. Run from a directory where you can create two local clones.

```sh
git clone --branch test/stm32-pwm-regression --single-branch https://github.com/ckl123456-ctrl/Arduino-FOC-drivers.git pwm-drivers
git clone --branch dev --no-checkout https://github.com/simplefoc/Arduino-FOC.git foc-core
python pwm-drivers/extras/stm32-pwm-regression/check.py foc-core
```

The runner reads pinned Git objects from both clones, including [SimpleFOC ae7b3ad](https://github.com/simplefoc/Arduino-FOC/commit/ae7b3add93b7ddb863cbb21ed31aae44330ae216). A source ZIP or shallow clone may be missing those objects. Builds run in temporary directories.

The **baseline must fail** on the out-of-range inputs. The runner checks the failure counts, then requires the patched driver to pass. The final line should start with `OK`.

- The host build links the actual driver and SimpleFOC's `Sensor.cpp`. The clock and PWM input are simulated.
- For each calibration (412 through 6917, and 0 through 4095), it checks all 65,536 16-bit samples for endpoint saturation, unchanged in-range values, monotonicity and one capture read per sample.
- It also checks both directions across zero and steps just outside the endpoints. With the README calibration, the 412 to 152 step originally counted a spurious reverse turn. The patched result is zero turns and zero velocity.

The clamp follows the [discussion of #89](https://github.com/simplefoc/Arduino-FOC-drivers/issues/89). The check assumes a valid calibration with `min_ticks < max_ticks`. Interpreting a sensor's error flags needs a device-specific policy.

## Run the four-revision Cortex-M3 comparison

In addition to Git and Python, install Arduino CLI, the [STM32 board package](https://github.com/stm32duino/Arduino_Core_STM32/releases/tag/2.12.0) at **2.12.0**, and Arm GNU Binutils. Ensure `arduino-cli`, `arm-none-eabi-nm` and `arm-none-eabi-objcopy` are on PATH. In a Python environment with `unicorn==2.1.4`, run the following from the same parent directory.

```sh
python -B pwm-drivers/extras/stm32-pwm-regression/check.py foc-core --arm
```

This compiles the sketch four times for Blue Pill F103C8. It runs only `setup()` in Unicorn, with flash and SRAM mapped. A RAM-backed timer structure supplies the capture register. The zero-frequency check calls the base initializer and expects an early return before any peripheral access. The runner never uploads a sketch.

The following observations are for a 152-tick sample with 412 to 6917 calibration, and a separate 250 Hz request to each constructor.

| Driver revision | Angle (rad) | Sensor frequency (Hz) | Speed input frequency (Hz) |
| --- | ---: | ---: | ---: |
| [Baseline](https://github.com/simplefoc/Arduino-FOC-drivers/commit/1f67e02e685118fff8442669157e21a4aee13b5c) | 4,148,512.5 | 1000 | 0¹ |
| [Angle only](https://github.com/ckl123456-ctrl/Arduino-FOC-drivers/commit/2ba12d3540bc377ba7cb9b244eac250244a6008d) | 0 | 1000 | 0¹ |
| [Frequency only](https://github.com/ckl123456-ctrl/Arduino-FOC-drivers/commit/42719f256a5d104f883517c0468a15149e5c3cf7) | 4,148,512.5 | 250 | 250 |
| [Combined](https://github.com/ckl123456-ctrl/Arduino-FOC-drivers/commit/8853ca0b52e7dc82ca44b9667acc5728f31c94c3) | 0 | 250 | 250 |

¹ Observed for static objects in this build. The old speed input constructor reads a base member before initialization, so the test does not require a specific value there. With the frequency change, the test requires both constructors to preserve the default 1000 Hz, 250 Hz and 2000 Hz. Zero Hz must return `-11` from `STM32PWMInput::initialize()`.

**Limits.** The emulator verifies parameter passing and conversion. It does not model real PWM timing, interrupt delivery or the motor. With STM32duino 3.1.0, the baseline and combined snapshots both hit existing `STM32HWEncoder.cpp` compilation errors on F103C8 and F411RE. See [upstream #104](https://github.com/simplefoc/Arduino-FOC-drivers/pull/104) for that separate compatibility work.

As a separate compatibility check, applying Moddingear's #104 patch at `5e63f16` to a temporary copy of the combined snapshot allowed both targets to compile with 3.1.0. The F103 emulation also passed. That third-party patch is outside the two PWM changes and this test branch.

Prepared with OpenAI Codex. The test code is covered by the repository's [MIT license](../../LICENSE).
