# Configuration

The program reads `~/.config/libratone-network-audio/config.toml`. Use `--config` for another file. If the file or a setting is missing, the default applies.

| Setting | Default | Meaning |
| --- | --- | --- |
| `[server].host` | `0.0.0.0` | Address on which the stream is offered. The default is all interfaces. |
| `[server].port` | `8765` | TCP port of the stream |
| `[network].interface` | `wlan0` | LAN interface for the discovery of speakers |
| `[audio].monitor_source` | `libratone_audio_sink.monitor` | PipeWire source that is streamed |
| `[audio].sample_rate` | `44100` | Sample rate in Hz |
| `[audio].channels` | `2` | Number of channels |

The stream is always MP3 with 192 kbit/s. The example file also has `[audio].format`, which has no effect yet.

Restart the service after a change:

```sh
make restart
```
