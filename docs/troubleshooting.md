# Troubleshooting

## No speakers are found

List your network interfaces and look for the one with the LAN address:

```sh
ip -br addr
```

Then search on that interface, and for longer:

```sh
libratone-network-audio discover --interface wlan0 --timeout 30
```

If this works, set the interface as `[network].interface` in the [configuration](configuration.md). The speaker and the computer must be in the same network. Some access points block multicast or keep wireless devices apart from each other.

## There is no sound

Check that the server runs and has found FFmpeg:

```sh
curl http://127.0.0.1:8765/health
```

Check that the monitor source exists:

```sh
pactl list short sources
```

If `libratone_audio_sink.monitor` is missing, run `scripts/create-virtual-sink.sh` from the repository. Then select the sink as the output in the sound settings.

If both are fine, the speaker may not reach the computer. Allow TCP port 8765 in the firewall for the speaker, and use the LAN address of the computer in `--stream-url`, not `127.0.0.1`.

## Read the log of the service

```sh
journalctl --user -u libratone-network-audio.service -n 50
```

`DLNA client … connected to live audio` means that a speaker has fetched the stream. It does not prove that the speaker plays it.
