#include "data.h"

int vm_run(int *memory, const int *program, int instruction_count);
int platform_key(void);
void platform_put(char ch);
void platform_clear(void);

static void print(const char *string)
{
    for (; *string; ++string) {
        if (*string == '\n')
            platform_put('\r');
        platform_put(*string);
    }
}

static void number(int value)
{
    if (value >= 10)
        platform_put((char)('0' + value / 10));
    platform_put((char)('0' + value % 10));
}

static void load(int *memory, int index)
{
    const struct Level *level = &levels[index];
    for (int i = 0; i < BOARD_BASE; ++i)
        memory[i] = 0;
    for (int i = 0; i < WIDTH * HEIGHT; ++i)
        memory[BOARD_BASE + i] = level->board[i];
    memory[R_PLAYER] = level->start;
    memory[R_ENERGY] = level->energy;
    memory[R_REMAINING] = level->cells;
}

static void draw(const int *memory, int level)
{
    static const char *const messages[] = {
        "", "Wall.", "Flip polarity to cross this gate.",
        "Collect every battery to unlock the exit.", "Battery collected.",
        "Polarity switched."
    };

    platform_clear();
    print("=== POLAR COURIER ===\n\n");
    number(level + 1);
    print(" / ");
    number(LEVEL_COUNT);
    print("   ");
    print(levels[level].title);
    print("\n\n  ");

    for (int i = 0; i < WIDTH * HEIGHT; ++i) {
        platform_put(i == memory[R_PLAYER] ? '@' : (char)memory[BOARD_BASE + i]);
        platform_put(' ');
        if (i % WIDTH == WIDTH - 1)
            print("\n  ");
    }

    print("\nEnergy: ");
    number(memory[R_ENERGY]);
    print("   Batteries left: ");
    number(memory[R_REMAINING]);
    print("   Polarity: ");
    print(memory[R_POLARITY] ? "-\n" : "+\n");
    print("\n@ Drone   * Battery   + / - Gates   E Exit\n");
    print("WASD Move   F Flip   R Restart   Q Quit\n\n");
    if (memory[R_STATUS] == 1)
        print(level + 1 == LEVEL_COUNT ? "All routes complete! R: play again\n"
                                      : "Route complete! N: next route\n");
    else if (memory[R_STATUS] == 2)
        print("Energy depleted. R: retry\n");
    else {
        print(messages[memory[R_MESSAGE]]);
        print("\n");
    }
}

static int action_for_key(int key)
{
    switch (key) {
    case 'w': return 1;
    case 's': return 2;
    case 'a': return 3;
    case 'd': return 4;
    case 'f': return 5;
    default: return 0;
    }
}

int game_main(void)
{
    int memory[BOARD_BASE + WIDTH * HEIGHT];
    int level = 0;
    load(memory, level);
    draw(memory, level);

    for (;;) {
        int key = platform_key();
        if (key >= 'A' && key <= 'Z')
            key += 'a' - 'A';
        if (key == 'q' || key == 27 || key == 3 || key < 0)
            return 0;
        if (key == 'r') {
            if (memory[R_STATUS] == 1 && level + 1 == LEVEL_COUNT)
                level = 0;
            load(memory, level);
        } else if (key == 'n' && memory[R_STATUS] == 1 && level + 1 < LEVEL_COUNT) {
            load(memory, ++level);
        } else {
            int action = action_for_key(key);
            if (!action || memory[R_STATUS])
                continue;
            memory[R_ACTION] = action;
            if (vm_run(memory, program, sizeof program / sizeof program[0] / 4) != 0)
                return 1;
        }
        draw(memory, level);
    }
}
