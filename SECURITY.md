# Security policy

Report vulnerabilities privately through [GitHub Security Advisories](https://github.com/gpkvt/libratone-network-audio/security/advisories) if private reporting is enabled. Otherwise, contact the maintainer through an existing private channel.

Include the affected commit, the expected impact and the steps to reproduce it. Remove private addresses and device names.

## Known limits

The stream has no password and no encryption. By default, the server listens on all network interfaces on TCP port 8765, so every device that can reach this port can listen to the sound of the configured monitor source. Use it only in a network that you trust. To limit access, set `[server].host` to the LAN address of the computer, and open the port in your firewall for the speaker only.
