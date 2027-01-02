# Contributing

Start with the [README](README.md) and search the [issue tracker](https://github.com/gpkvt/libratone-network-audio/issues) before you open a report. Report security issues as described in [SECURITY.md](SECURITY.md).

For playback problems, include the commit, your distribution, the speaker model and firmware, and the steps to reproduce them. Remove private addresses and device names from logs.

## Changes

1. Create a branch and open a pull request against `main`. Keep it to one topic.
2. Use the Python standard library only. The program has no third-party runtime packages.
3. Add tests for changed behavior. Tests must not need a speaker or a network.
4. Run `make check`.
5. Describe the change and the checks that you ran. Say so if you tested with a real speaker, and with which one.
6. Update the README, the [guides](docs/README.md) and the [changelog](CHANGELOG.md) for changes that users notice, and disclose [AI assistance](AI_USAGE.md).

Contributions are licensed under the [MIT License](LICENSE).
