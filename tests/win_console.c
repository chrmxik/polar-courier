/* Exercise the Windows adapter on the development host with Win32 API doubles. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>

typedef void *Handle;
typedef unsigned int Dword;
static int input, output;
static Dword in_mode = 7, out_mode = 1;

void win_start(void);

static Handle std_handle(Dword id)
{
    assert(id == (Dword)-10 || id == (Dword)-11);
    return id == (Dword)-10 ? &input : &output;
}

static int get_mode(Handle handle, Dword *mode)
{
    assert(handle == &input || handle == &output);
    *mode = handle == &input ? in_mode : out_mode;
    return 1;
}

static int set_mode(Handle handle, Dword mode)
{
    assert(handle == &input || handle == &output);
    if (handle == &input)
        in_mode = mode;
    else
        out_mode = mode;
    return 1;
}

static int read_file(Handle handle, void *buffer, Dword capacity, Dword *read, void *overlapped)
{
    assert(handle == &input && capacity == 1 && !overlapped);
    assert(in_mode == 0 && out_mode == 5);
    *read = (Dword)fread(buffer, 1, capacity, stdin);
    return !ferror(stdin);
}

static int write_file(Handle handle, const void *buffer, Dword length, Dword *written, void *overlapped)
{
    assert(handle == &output && !overlapped);
    *written = (Dword)fwrite(buffer, 1, length > 73 ? 73 : length, stdout);
    return !ferror(stdout);
}

static void exit_process(Dword result)
{
    assert(in_mode == 7 && out_mode == 1);
    exit((int)result);
}

Handle (*win_GetStdHandle)(Dword) = std_handle;
int (*win_GetConsoleMode)(Handle, Dword *) = get_mode;
int (*win_SetConsoleMode)(Handle, Dword) = set_mode;
int (*win_ReadFile)(Handle, void *, Dword, Dword *, void *) = read_file;
int (*win_WriteFile)(Handle, const void *, Dword, Dword *, void *) = write_file;
void (*win_ExitProcess)(Dword) = exit_process;

int main(void)
{
    win_start();
    return 1;
}
