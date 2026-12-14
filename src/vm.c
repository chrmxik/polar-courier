/*
 * Each instruction occupies four words: opcode and up to three operands.
 * No libraries, global state or platform calls are needed to execute a turn.
 */
int vm_run(int *memory, const int *program, int instruction_count)
{
    int pc = 0;
    for (int fuel = 256; fuel > 0; --fuel) {
        if (pc < 0 || pc >= instruction_count)
            return -1;

        const int *instruction = program + pc * 4;
        int opcode = instruction[0];
        int a = instruction[1], b = instruction[2], c = instruction[3];
        ++pc;

        switch (opcode) {
        case 0: return 0;
        case 1: memory[a] = b; break;
        case 2: memory[a] = memory[b]; break;
        case 3: memory[a] += b; break;
        case 4: memory[a] = memory[memory[b]]; break;
        case 5: memory[memory[a]] = memory[b]; break;
        case 6: if (memory[a] == b) pc = c; break;
        case 7: if (memory[a] != b) pc = c; break;
        case 8: pc = a; break;
        default: return -1;
        }
    }

    return -1;
}
