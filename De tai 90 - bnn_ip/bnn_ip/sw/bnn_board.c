/* Chuong trinh bare-metal chay tren vi xu ly noi voi bnn_ip qua AXI4-Lite.
 * (tuy chon, chi can khi dung MicroBlaze; test bang UART thi dung python/test_kit.py)
 * CHUA CHAY TREN BO MACH THAT: sua BNN_BASE theo Address Editor truoc khi dung. */
#include <stdio.h>
#include "bnn_sw.h"

#ifndef BNN_BASE
#define BNN_BASE 0x44A00000U
#endif
#define REG(o) (*(volatile uint32_t *)(uintptr_t)(BNN_BASE + (o)))
enum { CTRL = 0x00, STATUS = 0x04, IMG_LO = 0x08, IMG_HI = 0x0C, RESULT = 0x10, CYCLES = 0x18, ID = 0x1C };

static int bnn_hw(uint64_t x) {
    uint32_t guard = 1000000U;
    REG(IMG_LO) = (uint32_t)x;
    REG(IMG_HI) = (uint32_t)(x >> 32);
    REG(CTRL)   = 1U;
    while (!(REG(STATUS) & 2U)) if (--guard == 0U) return -1;
    return (int)(REG(RESULT) & 0xFU);
}

int main(void) {
    int i, ok = 0, same = 0;
    if (REG(ID) != 0x424E4E31U) { printf("Khong thay bnn_ip, ID = 0x%08lx\r\n", (unsigned long)REG(ID)); return 1; }
    for (i = 0; i < N_IMG; i++) {
        int hw = bnn_hw(IMG[i]), sw = bnn_sw(IMG[i]);
        printf("Anh %2d: nhan %d  HW %d  SW %d  %lu chu ky\r\n", i, LABEL[i], hw, sw, (unsigned long)REG(CYCLES));
        ok += hw == LABEL[i]; same += hw == sw;
    }
    printf("Dung %d/%d, HW trung SW %d/%d\r\n", ok, N_IMG, same, N_IMG);
    return 0;
}
