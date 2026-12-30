/* Suy luan BNN bang phan mem, cung ket qua voi IP. Dung de doi chieu va do toc do. */
#ifndef BNN_SW_H
#define BNN_SW_H
#include "bnn_data.h"

static int popc32(uint32_t v) {
    v = v - ((v >> 1) & 0x55555555U);
    v = (v & 0x33333333U) + ((v >> 2) & 0x33333333U);
    return (int)((((v + (v >> 4)) & 0x0F0F0F0FU) * 0x01010101U) >> 24);
}

static int bnn_sw(uint64_t x) {
    uint32_t h = 0;
    int j, k, best = -1000, digit = 0;
    for (j = 0; j < 32; j++) {
        uint64_t m = ~(x ^ W1[j]);
        if (popc32((uint32_t)m) + popc32((uint32_t)(m >> 32)) >= TH[j]) h |= 1U << j;
    }
    for (k = 0; k < 10; k++) {
        int s = popc32(~(h ^ W2[k])) + B2[k];
        if (s > best) { best = s; digit = k; }
    }
    return digit;
}
#endif
