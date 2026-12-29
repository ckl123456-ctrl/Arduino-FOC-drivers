#include <cstdio>
#include "../encoder_probe/encoder_probe.ino"

unsigned long _micros() { return probe_time; }

int main() {
    setup();
    for (const auto &row : observed) {
        for (int j = 0; j < 9; ++j)
            std::printf("%.9g%c", row[j], j == 8 ? '\n' : ',');
    }
    unsigned total = 0, spikes = 0, bad_count = 0, bad_angle = 0, motion = 0, stale = 0;
    for (unsigned ppr : {250u, 1024u, 4096u, 16384u}) {
        Probe enc(ppr);
        const float pitch = _2PI / enc.cpr;
        probe_time = 10000;
        enc.update();
        enc.getVelocity();
        for (int i = -2048; i <= 2048; ++i) {
            const float target = i * 0.01234f;
            probe_time += 1000;
            enc.setCurrentAngle(target);
            ++total;
            bad_count += enc.timer.CNT >= enc.cpr;
            stale += enc.getVelocity() != 0;
            probe_time += 1000;
            enc.update();
            bad_angle += std::abs(enc.getPreciseAngle() - target) > pitch + 5e-6;
            spikes += enc.getVelocity() != 0;
            int step = (i % 2) ? -1 : 1;
            enc.timer.CNT = (enc.timer.CNT + enc.cpr + step) % enc.cpr;
            probe_time += 1000;
            enc.update();
            motion += std::abs(enc.getVelocity() - step * pitch * 1000) > 0.002f;
        }
    }
    std::printf("total=%u stale=%u spikes=%u invalid_count=%u angle_error=%u motion_error=%u\n",
                total, stale, spikes, bad_count, bad_angle, motion);
    // Start moving before the next reading. The first actual tick must not be discarded.
    unsigned first_motion = 0;
    for (int sign : {-1, 1}) {
        Probe enc(1024);
        probe_time = 1000;
        enc.update();
        enc.getVelocity();
        probe_time = 3000;
        enc.setCurrentAngle(sign < 0 ? 0.0f : _2PI - 0.0001f);
        enc.timer.CNT = sign > 0 ? 0 : 4095;
        probe_time += 20;
        enc.update();
        first_motion += enc.getVelocity() != 0.0f;  // below minimum sample interval
        probe_time += 980;
        enc.update();
        first_motion += std::abs(enc.getVelocity() - sign * _2PI * 1000 / 4096) > 0.002f;
        first_motion += enc.getFullRotations() != sign;
    }
    std::printf("first_motion_errors=%u\n", first_motion);
    for (unsigned k = 0; k < 8; ++k) {
        const float tick = _2PI * 1000 / 4096;
        if (observed[k][1] >= 4096 || observed[k][3] != 0 || observed[k][5] != 0 ||
            std::abs(observed[k][7] - (k == 4 ? -tick : tick)) > 0.002f)
            return 1;
    }
    return (spikes || bad_count || bad_angle || motion || stale || first_motion) ? 1 : 0;
}
