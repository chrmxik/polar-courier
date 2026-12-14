#include <stdio.h>
#include <termios.h>
#include <unistd.h>

int game_main(void);

int platform_key(void)
{
    fflush(stdout);
    return getchar();
}

void platform_put(char ch)
{
    putchar((unsigned char)ch);
}

void platform_clear(void)
{
    if (isatty(STDOUT_FILENO))
        fputs("\033[2J\033[H", stdout);
}

int main(void)
{
    struct termios previous;
    int raw = 0;
    if (tcgetattr(STDIN_FILENO, &previous) == 0) {
        struct termios input = previous;
        input.c_lflag &= (tcflag_t)~(ICANON | ECHO | ISIG);
        input.c_cc[VMIN] = 1;
        input.c_cc[VTIME] = 0;
        raw = tcsetattr(STDIN_FILENO, TCSANOW, &input) == 0;
    }
    int result = game_main();
    if (raw)
        tcsetattr(STDIN_FILENO, TCSANOW, &previous);
    return result;
}
