# Firmware used by the co-simulation lessons (cosim-fw, cosim-irq).
# Needs a RISC-V bare-metal GCC, e.g. `apt install gcc-riscv64-unknown-elf`.
CC      = riscv64-unknown-elf-gcc
OBJCOPY = riscv64-unknown-elf-objcopy
CFLAGS  = -march=rv32i_zicsr -mabi=ilp32 -Os -nostdlib -ffreestanding -T link.ld

all: hello.words irq.words

%.elf: start.S %.c link.ld
	$(CC) $(CFLAGS) start.S $*.c -o $@ -lgcc

%.bin: %.elf
	$(OBJCOPY) -O binary $< $@

# the Scala array literal pasted into the lessons (`Firmware.hello`, `Firmware.timer`)
%.words: %.bin
	python3 -c "import struct,sys; d=open('$<','rb').read(); d+=b'\0'*(-len(d)%4); w=struct.unpack('<%dI'%(len(d)//4),d); print(',\n'.join('    '+', '.join('0x%08x'%x for x in w[i:i+6]) for i in range(0,len(w),6)))" > $@

clean:
	rm -f *.elf *.bin *.words
.PHONY: all clean
