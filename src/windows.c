/* Native Windows builds use the system SDK. Cross-builds use the PE import table. */
#if defined(_WIN32) && !defined(WIN_CONSOLE_TEST)
#include <windows.h>
typedef HANDLE Handle;
typedef DWORD Dword;
#define win_GetStdHandle GetStdHandle
#define win_GetConsoleMode GetConsoleMode
#define win_SetConsoleMode SetConsoleMode
#define win_ReadFile ReadFile
#define win_WriteFile WriteFile
#define win_ExitProcess ExitProcess
#else
#ifdef __i386__
#define WINAPI __attribute__((stdcall))
#else
#define WINAPI
#endif

typedef void *Handle;
typedef unsigned int Dword;

extern Handle (WINAPI *win_GetStdHandle)(Dword);
extern int (WINAPI *win_GetConsoleMode)(Handle, Dword *);
extern int (WINAPI *win_SetConsoleMode)(Handle, Dword);
extern int (WINAPI *win_ReadFile)(Handle, void *, Dword, Dword *, void *);
extern int (WINAPI *win_WriteFile)(Handle, const void *, Dword, Dword *, void *);
extern void (WINAPI *win_ExitProcess)(Dword);


enum {
    STD_INPUT_HANDLE = -10, STD_OUTPUT_HANDLE = -11
};
#endif

int game_main(void);

enum {
    PROCESSED_INPUT = 1, LINE_INPUT = 2, ECHO_INPUT = 4,
    PROCESSED_OUTPUT = 1, VIRTUAL_TERMINAL_PROCESSING = 4
};

static Handle input, output;
static int ansi_output;
static char buffer[1024];
static Dword buffered;

static void flush_output(void)
{
    Dword offset = 0;
    while (offset < buffered) {
        Dword written;
        if (!win_WriteFile(output, buffer + offset, buffered - offset, &written, 0) || !written)
            break;
        offset += written;
    }
    buffered = 0;
}

int platform_key(void)
{
    unsigned char key;
    Dword count;
    flush_output();
    if (!win_ReadFile(input, &key, 1, &count, 0) || count != 1)
        return -1;
    return key;
}

void platform_put(char ch)
{
    buffer[buffered++] = ch;
    if (buffered == sizeof buffer)
        flush_output();
}

void platform_clear(void)
{
    if (ansi_output)
        for (const char *ch = "\033[2J\033[H"; *ch; ++ch)
            platform_put(*ch);
}

void win_start(void)
{
    Dword old_input, old_output;
    input = win_GetStdHandle((Dword)STD_INPUT_HANDLE);
    output = win_GetStdHandle((Dword)STD_OUTPUT_HANDLE);
    int restore_input = win_GetConsoleMode(input, &old_input) &&
        win_SetConsoleMode(input, old_input & ~(Dword)(PROCESSED_INPUT | LINE_INPUT | ECHO_INPUT));
    ansi_output = win_GetConsoleMode(output, &old_output) &&
        win_SetConsoleMode(output, old_output | PROCESSED_OUTPUT | VIRTUAL_TERMINAL_PROCESSING);

    int result = game_main();
    flush_output();
    if (restore_input)
        win_SetConsoleMode(input, old_input);
    if (ansi_output)
        win_SetConsoleMode(output, old_output);
    win_ExitProcess((Dword)result);
}

#if defined(_WIN32) && !defined(WIN_CONSOLE_TEST)
int main(void)
{
    win_start();
    return 0;
}
#endif
