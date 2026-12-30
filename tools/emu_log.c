/* cc -dynamiclib -o tools/opera/log.dylib tools/emu_log.c : the core calls a variadic logger, which ctypes can't provide */
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
void opera_log(int level, const char *fmt, ...) {
  va_list ap;
  if (!getenv("OPERA_LOG")) return;
  va_start(ap, fmt); vfprintf(stderr, fmt, ap); va_end(ap);
}
