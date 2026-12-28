/* Framing for the two installed TITUS compiler passes. Only trusted, checked IR
 * may be given to the generator. Token spellings are always data for the parser. */
#undef main
static uint32_t read_count(void) {
    unsigned char b[4];
    if (fread(b, 1, 4, stdin) != 4) fail("truncated compiler vector");
    return (uint32_t)b[0] << 24 | (uint32_t)b[1] << 16 | (uint32_t)b[2] << 8 | b[3];
}
static void write_count(long long n) {
    if (n < 0 || n > UINT32_MAX) fail("compiler result too large");
    uint32_t x = (uint32_t)n;
    unsigned char b[4] = {x >> 24, x >> 16, x >> 8, x};
    if (fwrite(b, 1, 4, stdout) != 4) fail("compiler write failed");
}
static Obj *read_words(uint32_t size) {
    Obj *words = new_obj(INTS);
    for (uint32_t i = 0; i < size; ++i) {
        uint32_t n = read_count();
        Obj *word = new_obj(TEXT);
        word->len = n;
        if ((uint64_t)n + 1 > SIZE_MAX) fail("word too large");
        word->bytes = grow(NULL, (size_t)n + 1);
        if (fread(word->bytes, 1, n, stdin) != n) fail("truncated compiler word");
        word->bytes[n] = 0;
        push_obj(words, word);
        release(word);
    }
    return words;
}
static void parse_expressions(void) {
    for (;;) {
        int command = getc(stdin);
        if (command == EOF && !ferror(stdin)) return;
        if (command != 'P') fail("bad parser request");
        uint32_t size = read_count();
        Obj *kinds = read_words(size);
        Obj *tokens = read_words(size);
        Obj *tape = CORE_PARSE(kinds, tokens);
        write_count(tape->len);
        for (long long i = 0; i < tape->len; ++i) {
            Obj *item = tape->items[i].o;
            write_count(item->len);
            write_text(item);
        }
        release(tape);
        release(tokens);
        release(kinds);
        if (depth || live_objects) fail("compiler parser leak");
        if (fflush(stdout)) fail("compiler write failed");
    }
}
int main(int argc, char **argv) {
    char digest[64];
    if (fread(digest, 1, 64, stdin) != 64 || memcmp(digest, CORE_ID, 64))
        fail("compiler core version mismatch");
    if (argc == 2 && !strcmp(argv[1], "--parse")) {
        parse_expressions();
        return 0;
    }
    if (argc != 1) fail("unknown compiler core operation");
    uint32_t size = read_count();
    uint32_t numbers = read_count();
    Obj *words = read_words(size);
    Obj *counts = new_obj(INTS);
    for (uint32_t j = 0; j < numbers; ++j) push_int(counts, read_count());
    if (getc(stdin) != EOF || ferror(stdin)) fail("bad compiler vector");
    Obj *lines = CORE_GENERATE(words,counts);
    for (long long i = 0; i < lines->len; ++i) print_text(lines->items[i].o);
    release(lines);
    release(words);
    release(counts);
    if (depth || live_objects) fail("compiler core leak");
    return fflush(stdout) ? 1 : 0;
}
