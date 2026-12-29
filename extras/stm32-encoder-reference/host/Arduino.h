#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
using std::abs;
using std::max;
using std::min;
#define _STM32_DEF_
using PinName = int;
constexpr int PA0 = 0, PA1 = 1, NC = -1, RISING = 1;
inline int digitalPinToPinName(int pin) { return pin; }
inline void delayMicroseconds(unsigned) {}
inline void delay(unsigned long) {}
