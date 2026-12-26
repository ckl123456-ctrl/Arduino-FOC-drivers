// Link to STM32MagneticSensorPWM.cpp and SimpleFOC's Sensor.cpp.
// Only the hardware input and the clock are simulated.
#include "encoders/stm32pwmsensor/STM32MagneticSensorPWM.h"
#include "common/foc_utils.h"
#include "common/time_utils.h"
#include <cstdio>

static uint32_t capture;
static unsigned reads;
static unsigned long now_us;
unsigned long _micros() { return now_us; }
void delay(unsigned long ms) { now_us += 1000 * ms; }
void delayMicroseconds(unsigned int us) { now_us += us; }

STM32PWMInput::STM32PWMInput(int pin, uint32_t hz) : _pin(pin), _pwm_freq(hz) {}
STM32PWMInput::~STM32PWMInput() = default;
int STM32PWMInput::initialize() { return 0; }
uint32_t STM32PWMInput::getDutyCycleTicks() { ++reads; return capture; }

struct Probe : STM32MagneticSensorPWM {
    using STM32MagneticSensorPWM::STM32MagneticSensorPWM;
    using STM32MagneticSensorPWM::getSensorAngle;
};

static int sweep(Probe &sensor) {
    const uint32_t low = sensor.min_ticks, high = sensor.max_ticks;
    unsigned below = 0, above = 0, changed = 0, extra_reads = 0, drops = 0;
    float previous = 0;
    for (capture = 0; capture <= UINT16_MAX; ++capture) {
        reads = 0;
        const float angle = sensor.getSensorAngle();
        extra_reads += reads != 1;
        drops += !(angle >= previous);
        previous = angle;
        if (capture < low)
            below += angle != 0;
        else if (capture > high)
            above += !(std::abs(angle - _2PI) <= 1e-6f);
        else
            // The original expression is valid only inside the calibration.
            changed += angle != (capture - low) * _2PI / (high - low);
    }
    std::printf("[%lu,%lu] 65536 samples: low_errors=%u high_errors=%u "
                "in_range_mismatches=%u read_errors=%u monotonicity_errors=%u\n",
                (unsigned long)low, (unsigned long)high, below, above, changed, extra_reads, drops);
    return below || above || changed || extra_reads || drops;
}

static int check_step(uint32_t from, uint32_t to, int turns, float expected_speed) {
    Probe sensor(0, 412, 6917);
    capture = from;
    sensor.init();
    sensor.update();
    sensor.getVelocity(); // set the reference time
    delay(1);
    capture = to;
    sensor.update();
    const float speed = sensor.getVelocity();
    std::printf("%lu -> %lu in 1 ms: angle=%.9g rad, turns=%ld, velocity=%.9g rad/s\n",
                (unsigned long)from, (unsigned long)to, sensor.getMechanicalAngle(),
                (long)sensor.getFullRotations(), speed);
    return sensor.getFullRotations() != turns || !(std::abs(speed - expected_speed) < 0.001f);
}

int main() {
    Probe example(0, 412, 6917), defaults(0);
    int errors = sweep(example) + sweep(defaults);
    const uint32_t samples[] = {0, 152, 411, 412, 413, 3664, 6916, 6917, 6918, 65535, UINT32_MAX};
    for (uint32_t tick : samples) {
        capture = tick;
        const float angle = example.getSensorAngle();
        std::printf("ticks=%lu angle=%.9g rad\n", (unsigned long)tick, angle);
        errors += !(angle >= 0 && angle <= _2PI + 1e-6f);
    }
    errors += check_step(412, 152, 0, 0);
    errors += check_step(6917, 6918, 0, 0);
    const float two_ticks_per_ms = 2000 * _2PI / (6917 - 412);
    errors += check_step(6916, 413, 1, two_ticks_per_ms);
    errors += check_step(413, 6916, -1, -two_ticks_per_ms);
    std::puts(errors ? "FAIL" : "PASS");
    return errors ? 1 : 0;
}
