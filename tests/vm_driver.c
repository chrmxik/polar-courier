#include <stdio.h>

int vm_run(int *memory, const int *program, int instruction_count);

int main(void)
{
    enum { words = 79, max_program_words = 1024 };
    int program[max_program_words], memory[words], instructions;
    if (scanf("%d", &instructions) != 1 || instructions < 1 ||
        instructions > max_program_words / 4)
        return 1;
    for (int i = 0; i < instructions * 4; ++i)
        if (scanf("%d", &program[i]) != 1)
            return 1;
    for (;;) {
        int count = scanf("%d", &memory[0]);
        if (count == EOF)
            return 0;
        if (count != 1)
            return 1;
        for (int i = 1; i < words; ++i)
            if (scanf("%d", &memory[i]) != 1)
                return 1;
        printf("%d", vm_run(memory, program, instructions));
        for (int i = 0; i < words; ++i)
            printf(" %d", memory[i]);
        putchar('\n');
    }
}
