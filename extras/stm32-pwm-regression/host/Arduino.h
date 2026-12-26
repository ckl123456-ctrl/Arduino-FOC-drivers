#pragma once

// Host replacements for the Arduino types and clock used by the real driver.
#include <cmath>
#include <stdint.h>
#define _STM32_DEF_
using std::abs;
using PinName = int;
struct TIM_HandleTypeDef {};
void delay(unsigned long ms);
void delayMicroseconds(unsigned int us);
