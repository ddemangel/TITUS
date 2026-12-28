.PHONY: all verify test install isolated sanitize clean distribution parity
all:
	$(MAKE) -C selfhost verify ports
verify test install isolated sanitize clean:
	$(MAKE) -C selfhost $@
distribution:
	sh selfhost/tests/distribution.sh
parity:
	@set -e; for mode in run direct c11; do sh selfhost/tests/parity.sh "$$mode"; done
	@if test -n "$(QEMU)" && test -n "$(SYSROOT)"; then sh selfhost/tests/parity.sh arm64; fi
	sh selfhost/tests/features.sh
