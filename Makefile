PREFIX ?= /usr
APPDIR = $(DESTDIR)$(PREFIX)/lib/encom-os12
VERSION = 0.2.0

.PHONY: install deb

install:
	install -d "$(APPDIR)/encom_console" "$(DESTDIR)$(PREFIX)/bin"
	install -m 755 encom-os12 "$(APPDIR)/encom-os12"
	install -m 644 encom_console/*.py encom_console/tmux.conf "$(APPDIR)/encom_console/"
	ln -sfn ../lib/encom-os12/encom-os12 "$(DESTDIR)$(PREFIX)/bin/encom-os12"
	install -Dm644 LICENSE "$(DESTDIR)$(PREFIX)/share/licenses/encom-os12/LICENSE"
	install -Dm644 README.md "$(DESTDIR)$(PREFIX)/share/doc/encom-os12/README.md"
	install -Dm644 docs/console.png "$(DESTDIR)$(PREFIX)/share/doc/encom-os12/docs/console.png"

deb:
	mkdir -p dist
	set -e; stage=$$(mktemp -d); trap 'rm -rf "$$stage"' EXIT; \
	$(MAKE) install DESTDIR="$$stage" PREFIX=/usr; \
	install -Dm644 packaging/control "$$stage/DEBIAN/control"; \
	dpkg-deb --root-owner-group --build "$$stage" "dist/encom-os12_$(VERSION)_all.deb"
