# Changelog

## Unreleased

No version has been released yet. So far, the project has:

- Discovery of UPnP media renderers over SSDP, bound to one LAN interface so that a VPN does not capture it. `--interface` and `--timeout` adjust it for one run.
- A live MP3 stream of a PipeWire monitor source at `/stream.mp3`, and a status page at `/health`.
- Commands to play, pause and stop a renderer.
- Scripts that create and remove a virtual sink, and a systemd user service.
- `make install`, which installs or updates the program for your account and restarts the service if it is running. `make uninstall` removes it.
