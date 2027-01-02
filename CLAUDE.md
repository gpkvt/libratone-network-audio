# Claude instructions

## Commands for gpkvt to run

When you ask gpkvt to run commands:

- Put all commands in one copyable `bash` code block, never in several.
- Start the block with `clear`, then `cd` into the local clone, `~/git/libratone-network-audio`.
- Print a delimiter before each command, so that the log shows which output belongs to which command.
- If commands must run in several terminals, start them with `tmux` from the same block. Never ask gpkvt to open more terminals.

```bash
clear
cd ~/git/libratone-network-audio
echo "=== STATUS ==="
git status --short
echo "=== PULL ==="
git pull --ff-only
echo "=== DONE ==="
```
