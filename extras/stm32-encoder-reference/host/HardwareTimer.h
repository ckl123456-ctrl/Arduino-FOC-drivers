#pragma once
// Compile the driver unchanged. init() and its HAL calls are never run.
struct TIM_TypeDef { volatile uint32_t CNT; };
struct TIM_HandleTypeDef {
    TIM_TypeDef* Instance;
    struct { uint32_t Period, Prescaler, ClockDivision, CounterMode, RepetitionCounter, AutoReloadPreload; } Init;
};
struct TIM_Encoder_InitTypeDef {
    uint32_t EncoderMode, IC1Polarity, IC1Selection, IC1Prescaler, IC1Filter;
    uint32_t IC2Polarity, IC2Selection, IC2Prescaler, IC2Filter;
};
enum { TIM_ENCODERMODE_TI12, TIM_COUNTERMODE_UP, TIM_AUTORELOAD_PRELOAD_DISABLE, TIM_ICPOLARITY_RISING,
       TIM_ICSELECTION_DIRECTTI, TIM_ICPSC_DIV1, TIM_CHANNEL_1, HAL_OK, PinMap_TIM };
#define SIMPLEFOC_DEBUG(...)
#define IS_TIM_ENCODER_INTERFACE_INSTANCE(x) ((x) != nullptr)
inline TIM_TypeDef* pinmap_peripheral(int, int) { return nullptr; }
inline void pinmap_pinout(int, int) {}
inline void enableTimerClock(TIM_HandleTypeDef*) {}
inline int HAL_TIM_Encoder_Init(TIM_HandleTypeDef*, TIM_Encoder_InitTypeDef*) { return HAL_OK; }
inline int HAL_TIM_Encoder_Start(TIM_HandleTypeDef*, int) { return HAL_OK; }
inline void stm32_reserveTimer(TIM_TypeDef*) {}
inline int pinNametoDigitalPin(int pin) { return pin; }
inline int digitalPinToInterrupt(int pin) { return pin; }
template <typename F> void attachInterrupt(int, F, int) {}
