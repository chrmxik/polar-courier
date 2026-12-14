/* BIOS keyboard and text mode for DOS on a 386 or newer. */
int platform_key(void)
{
    unsigned short ax = 0;
    __asm__ volatile ("int $0x16" : "+a"(ax) : : "cc", "memory");
    switch (ax) {
    case 0x4800: return 'w';
    case 0x5000: return 's';
    case 0x4b00: return 'a';
    case 0x4d00: return 'd';
    default: return ax & 255;
    }
}

void platform_put(char ch)
{
    unsigned short dx = (unsigned char)ch;
    unsigned short ax = 0x0200;
    __asm__ volatile ("int $0x21" : "+a"(ax), "+d"(dx) : : "cc", "memory");
}

void platform_clear(void)
{
    unsigned short ax = 0x0003;
    __asm__ volatile ("int $0x10" : "+a"(ax) : : "cc", "memory");
}
