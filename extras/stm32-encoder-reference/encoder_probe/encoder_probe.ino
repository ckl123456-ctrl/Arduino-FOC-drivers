// For instruction emulation only. The counter lives in RAM, micros is controlled by the runner.
#include <Arduino.h>
#if defined(ARDUINO)
#include <SimpleFOC.h>
#include <SimpleFOCDrivers.h>
#endif
#include <encoders/stm32hwencoder/STM32HWEncoder.h>

volatile unsigned long probe_time;
volatile float observed[8][9];

class Probe : public STM32HWEncoder {
 public:
    TIM_TypeDef timer = {};
    explicit Probe(unsigned ppr) : STM32HWEncoder(ppr, PA0, PA1) {
        encoder_handle.Instance = &timer;
        initialized = true;
    }
};

void setup() {
    const float targets[] = {1.28f, -1.28f, 2*_2PI + 1.28f, -3*_2PI + 1.28f,
                             0.0f, _2PI, -1e-8f, _2PI - 0.0001f};
    for (unsigned k = 0; k < 8; ++k) {
        Probe enc(1024);
        probe_time = 1000;
        enc.update();
        enc.getVelocity();
        probe_time = 2000;
        if (k == 3) enc.timer.CNT = 7;
        enc.update();
        observed[k][0] = enc.getVelocity();
        probe_time = 3000;
        enc.setCurrentAngle(targets[k]);
        observed[k][1] = enc.timer.CNT;
        observed[k][2] = enc.getAngle();
        observed[k][3] = enc.getVelocity();
        probe_time = 4000;
        enc.update();
        observed[k][4] = enc.getAngle();
        observed[k][5] = enc.getVelocity();
        const int direction = k == 4 ? -1 : 1;
        enc.timer.CNT = (enc.timer.CNT + 4096 + direction) % 4096;
        probe_time = 5000;
        enc.update();
        observed[k][6] = enc.getAngle();
        observed[k][7] = enc.getVelocity();
        observed[k][8] = enc.getFullRotations();
    }
}

void loop() {}
