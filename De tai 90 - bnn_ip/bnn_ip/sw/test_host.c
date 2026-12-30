/* Chay tren PC: gcc -O2 sw/test_host.c -o build/test_host && ./build/test_host */
#include <stdio.h>
#include "bnn_sw.h"
int main(void) {
    int i, bad = 0;
    for (i = 0; i < N_IMG; i++) bad += bnn_sw(IMG[i]) != GOLDEN[i];
    printf("%d anh, lech %d\n", N_IMG, bad);
    return bad != 0;
}
