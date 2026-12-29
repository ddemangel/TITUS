CC ?= cc
CFLAGS ?= -O2
PREFIX ?= $(HOME)/.local/opt/titus-0.10.0
BUILD := build
KIT := build/lib/titus
CLI := build/bin/titus
PARTS := scan types library expr sql flow check emit vm convert import machine demo main
SOURCES := ../titus/core/parse.titus $(addprefix src/,$(addsuffix .titus,$(PARTS)))
NATIVE := runtime sql once range pack transport crypto keys
LIBC := $(addprefix ../titus/native/,$(addsuffix .c,$(NATIVE)))
SQLITE := -l:libsqlite3.so.0
HOST_SYSTEM := linux
HOST_CPU := $(shell uname -m)
ifneq ($(filter arm64 aarch64,$(HOST_CPU)),)
HOST_CPU := arm64
endif
ifeq ($(shell uname -s),Darwin)
HOST_SYSTEM := macos
SQLITE := -lsqlite3
endif
LIBS := $(SQLITE) -lcrypto -lz
TARGET := $(HOST_SYSTEM)-$(HOST_CPU)
BOOTSTRAP ?= ../platforms/$(TARGET)/bin/titus
HOST_KIT := $(KIT)/$(TARGET).kit
RUNTIME_HEADERS := $(wildcard runtime/*.h runtime/*.inc runtime/*.def)
# Override only for a distribution linked to a different set of libraries.
IMAGE_LIBS ?= $(LIBS)
CC_STAGE = $(CC) $(CPPFLAGS) -std=c11 $(CFLAGS) -I$(KIT) -x c - -x none $(KIT)/rt.o $(LDFLAGS) $(LIBS)
.PHONY: all bootstrap verify test install ports clean isolated sanitize
.DELETE_ON_ERROR:
all: verify

$(KIT)/rt.h: runtime/rt.h
	mkdir -p $(KIT)
	cp $< $@

$(KIT)/rt.o: runtime/rt.c $(KIT)/rt.h $(LIBC) $(RUNTIME_HEADERS) Makefile
	$(CC) $(CPPFLAGS) -std=c11 $(CFLAGS) -ffunction-sections -fdata-sections -I../titus/native -c $< -o $@

$(KIT)/demo.titus: ../examples/quickstart/04_orders_with_signature.titus
	mkdir -p $(KIT)
	cp $< $@

build/compiler.titus: $(SOURCES) Makefile
	mkdir -p build
	cat $(SOURCES) > $@

# The portable source archive carries seed.c for a cold C-only bootstrap.
# A checkout regenerates it from TITUS using a trusted compiler instead.
build/seed.c: build/compiler.titus seed.sha256 $(wildcard seed.c)
	mkdir -p build
	rm -f $@.new
	if test -f seed.c; then cp seed.c $@.new; else "$(BOOTSTRAP)" self $< -o $@.new; fi
	mv $@.new $@
	$(CHECK_SEED)

CHECK_SEED = cd build && if command -v sha256sum >/dev/null; then sha256sum -c ../seed.sha256; else shasum -a 256 -c ../seed.sha256; fi

# Input via stdin prevents the intermediate filename from affecting the binary.
build/stage0: build/seed.c $(KIT)/rt.o
	$(CHECK_SEED)
	$(CC_STAGE) -o $@ < $<
build/stage1.c: build/stage0 build/compiler.titus
	rm -f $@.new
	$< self build/compiler.titus -o $@.new
	mv $@.new $@
build/stage1: build/stage1.c $(KIT)/rt.o
	$(CC_STAGE) -o $@ < $<
build/stage2.c: build/stage1 build/compiler.titus
	rm -f $@.new
	$< self build/compiler.titus -o $@.new
	mv $@.new $@
build/stage2: build/stage2.c $(KIT)/rt.o
	$(CC_STAGE) -o $@ < $<
build/mkkit: runtime/mkkit.c runtime/image.h
	mkdir -p build
	$(CC) $(CPPFLAGS) -std=c11 $(CFLAGS) $< -o $@

$(HOST_KIT): runtime/image.c $(KIT)/rt.o build/mkkit $(RUNTIME_HEADERS)
	$(CC) $(CPPFLAGS) -std=c11 $(CFLAGS) -Iruntime runtime/image.c $(KIT)/rt.o $(LDFLAGS) $(IMAGE_LIBS) -o build/host
	build/mkkit build/host $@.new
	mv $@.new $@

bootstrap: build/stage2 $(KIT)/demo.titus $(HOST_KIT)
	rm -f build/stage3.c
	build/stage2 self build/compiler.titus -o build/stage3.c
	cmp build/stage2.c build/stage3.c
	mkdir -p build/bin
	cp build/stage2 build/bin/seed
	rm -f build/bin/direct1 build/bin/direct2 build/bin/direct3
	PATH=/no-tools build/bin/seed self build/compiler.titus --target $(TARGET) -o build/bin/direct1
	PATH=/no-tools build/bin/direct1 self build/compiler.titus --target $(TARGET) -o build/bin/direct2
	PATH=/no-tools build/bin/direct2 self build/compiler.titus --target $(TARGET) -o build/bin/direct3
	cmp build/bin/direct2 build/bin/direct3
	cp build/bin/direct3 $(CLI).new
	mv $(CLI).new $(CLI)

verify: bootstrap
	sh tests/assets.sh $(KIT)
	cmp build/seed.c build/stage1.c
	cmp build/stage1.c build/stage2.c
	cmp build/stage1 build/stage2
	cmp build/bin/direct1 build/bin/direct2
	$(CLI) --version

test: verify
	sh tests/check.sh
	sh tests/native.sh

isolated: build/seed.c
	sh tests/isolated.sh

sanitize: verify
	CC="$(CC)" sh tests/sanitize.sh

# Package the export templates without local Cargo build products.
ports:
	mkdir -p "$(KIT)/ports/src"
	cp templates/*.py templates/lib.rs templates/Cargo.* templates/LICENSE "$(KIT)/ports/"
	cp templates/src/lib.rs "$(KIT)/ports/src/"

install: verify ports
	mkdir -p "$(DESTDIR)$(PREFIX)/bin" "$(DESTDIR)$(PREFIX)/lib/titus"
	install -m 755 $(CLI) "$(DESTDIR)$(PREFIX)/bin/titus"
	install -m 644 $(KIT)/rt.o $(KIT)/rt.h $(KIT)/demo.titus $(HOST_KIT) "$(DESTDIR)$(PREFIX)/lib/titus/"
	sh tests/assets.sh "$(DESTDIR)$(PREFIX)/lib/titus"
	if test -d $(KIT)/ports; then cp -R $(KIT)/ports "$(DESTDIR)$(PREFIX)/lib/titus/"; fi

clean:
	rm -rf build
