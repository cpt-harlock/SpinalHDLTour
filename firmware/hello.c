#define UART_TX    (*(volatile unsigned *)0x10000000)
#define UART_BUSY  (*(volatile unsigned *)0x10000004)

static void putc_(char c) {
    while (UART_BUSY & 1) { }
    UART_TX = c;
}
static void puts_(const char *s) {
    while (*s) putc_(*s++);
}
static void putdec(unsigned v) {
    char buf[10]; int n = 0;
    do { buf[n++] = '0' + v % 10; v /= 10; } while (v);   /* % and / on constants only */
    while (n) putc_(buf[--n]);
}
int main(void) {
    unsigned a = 0, b = 1;
    puts_("Hello from RV32I firmware\n");
    puts_("fib: ");
    for (int i = 0; i < 10; i++) {
        putdec(a); putc_(' ');
        unsigned t = a + b; a = b; b = t;
    }
    putc_('\n');
    return 0;
}
