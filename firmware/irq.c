#define UART_TX    (*(volatile unsigned *)0x10000000)
#define UART_BUSY  (*(volatile unsigned *)0x10000004)
#define MTIME      (*(volatile unsigned *)0x1000000C)
#define MTIMECMP   (*(volatile unsigned *)0x10000010)

#define PERIOD 300

volatile unsigned ticks;

static void putc_(char c) { while (UART_BUSY & 1) { } UART_TX = c; }
static void puts_(const char *s) { while (*s) putc_(*s++); }

/* the compiler saves/restores the registers and ends with mret */
void __attribute__((interrupt("machine"), aligned(4))) timer_isr(void) {
    ticks = ticks + 1;
    MTIMECMP = MTIME + PERIOD;      /* re-arm: this also drops the irq line */
}

int main(void) {
    unsigned seen = 0;
    puts_("timer demo\n");
    asm volatile("csrw mtvec, %0" :: "r"(timer_isr));
    MTIMECMP = MTIME + PERIOD;
    asm volatile("csrw mie, %0" :: "r"(1 << 7));      /* MTIE */
    asm volatile("csrsi mstatus, 8");                  /* MIE  */
    while (seen < 4) {
        asm volatile("wfi");
        if (ticks != seen) {
            seen = ticks;
            puts_("tick ");
            putc_('0' + seen);
            putc_('\n');
        }
    }
    return 7;
}
