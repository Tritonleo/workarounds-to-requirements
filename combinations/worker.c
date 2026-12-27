#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include "md4c-html.h"
static void emit(const MD_CHAR* chunk, MD_SIZE len, void* data) {
    fwrite(chunk, 1, len, stdout);
}
int main(void) {
    char* s=NULL;
    size_t cap=0;
    ssize_t n;
    while ((n=getdelim(&s,&cap,0,stdin))>0) {
        if(md_html(s, n-1, emit, NULL, 0, 0)) return 1;
        putchar(0);
    }
    free(s);
    return 0;
}
