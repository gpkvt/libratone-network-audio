# Installs for the current user, without root access.
PYTHON ?= python3
PREFIX ?= $(HOME)/.local
BINDIR := $(PREFIX)/bin
VENV := $(PREFIX)/share/libratone-network-audio/venv
CONFIG := $(HOME)/.config/libratone-network-audio/config.toml
SERVICE := libratone-network-audio.service
UNITDIR := $(HOME)/.config/systemd/user
# Set to 0 to install the checkout as it is, without pulling.
UPDATE ?= 1

.DEFAULT_GOAL := help
.PHONY: help check install install-current restart uninstall

help:
	@printf '%s\n' \
		'make install            Pull, install and restart the service if it is running' \
		'make install UPDATE=0   The same without pulling' \
		'make restart            Restart the service if it is running' \
		'make check              Run the unit tests and compile the sources' \
		'make uninstall          Remove the installed files, but keep the configuration'

check:
	PYTHONPATH=src $(PYTHON) -m unittest discover -s tests -v
	$(PYTHON) -m compileall -q src tests

install:
	@if [ -t 1 ]; then clear || true; fi
	@if [ "$(UPDATE)" = 1 ]; then git pull --ff-only; fi
	$(MAKE) install-current
	@$(MAKE) --no-print-directory restart

install-current:
	$(PYTHON) -m venv "$(VENV)"
	"$(VENV)/bin/python" -m pip install --quiet --force-reinstall .
	install -d "$(BINDIR)" "$(UNITDIR)"
	ln -sfn "$(VENV)/bin/libratone-network-audio" "$(BINDIR)/libratone-network-audio"
	@[ -e "$(CONFIG)" ] || install -Dm600 config.example.toml "$(CONFIG)"
	sed 's|%h/.local/bin/|$(BINDIR)/|' systemd/$(SERVICE) > "$(UNITDIR)/$(SERVICE)"
	@if command -v systemctl >/dev/null 2>&1; then systemctl --user daemon-reload || true; fi

restart:
	@if command -v systemctl >/dev/null 2>&1 && systemctl --user is-active --quiet $(SERVICE); then \
		echo "Restarting the service..."; \
		systemctl --user restart $(SERVICE); \
	else \
		echo "The service is not running. Start it with: systemctl --user enable --now $(SERVICE)"; \
	fi

uninstall:
	@if command -v systemctl >/dev/null 2>&1; then systemctl --user disable --now $(SERVICE) 2>/dev/null || true; fi
	rm -f "$(BINDIR)/libratone-network-audio" "$(UNITDIR)/$(SERVICE)"
	rm -rf "$(VENV)"
	@if command -v systemctl >/dev/null 2>&1; then systemctl --user daemon-reload || true; fi
