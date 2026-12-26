// Run setup() in a Cortex-M emulator only. The capture register lives in RAM.
#include <SimpleFOC.h>
#include <SimpleFOCDrivers.h>
#include <comms/stm32speeddir/STM32SpeedDirInput.h>
#include <encoders/stm32pwmsensor/STM32MagneticSensorPWM.h>

volatile uint32_t observed_hz[6];
volatile float observed_rad[5];
volatile uint32_t probe_zero;
volatile int zero_status;
static TIM_TypeDef memory_timer;

struct CaptureProbe : STM32MagneticSensorPWM {
    using STM32MagneticSensorPWM::STM32MagneticSensorPWM;
    float sample(uint32_t ticks) {
        timer.Instance = &memory_timer;
        memory_timer.CCR2 = ticks;
        return getSensorAngle();
    }
};

void setup() {
    static CaptureProbe sensor(PB7, 412, 6917);
    static STM32MagneticSensorPWM slow_sensor(PB7, 412, 6917, 250);
    static STM32MagneticSensorPWM fast_sensor(PB7, 412, 6917, 2000);
    static STM32SpeedDirInput speed_default(PB7, PB6);
    static STM32SpeedDirInput speed_slow(PB7, PB6, 250);
    static STM32SpeedDirInput speed_fast(PB7, PB6, 2000);
    observed_hz[0] = sensor._pwm_freq;
    observed_hz[1] = slow_sensor._pwm_freq;
    observed_hz[2] = fast_sensor._pwm_freq;
    observed_hz[3] = speed_default._pwm_freq;
    observed_hz[4] = speed_slow._pwm_freq;
    observed_hz[5] = speed_fast._pwm_freq;
    const uint32_t ticks[] = {152, 412, 3664, 6917, 6918};
    for (unsigned i = 0; i < 5; ++i)
        observed_rad[i] = sensor.sample(ticks[i]);

    // The emulator sets this flag only when testing the early rejection of 0 Hz.
    if (probe_zero) {
        STM32PWMInput invalid(PB7, 0);
        zero_status = invalid.initialize();
    }
}

void loop() {}
