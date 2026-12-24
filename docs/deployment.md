# Run the relay as a service

<!-- agent-hint
covers: how to start hivemind-voice-relay at boot, and Raspberry Pi notes
source: hivemind_voice_relay/__main__.py, pyproject.toml
generated: no
verify: grep -q 'hivemind-voice-relay = "hivemind_voice_relay.__main__:connect"' pyproject.toml && grep -q 'ExecStart=.*/hivemind-voice-relay' docs/deployment.md
see: troubleshooting.md
-->

This page starts the relay at boot.

## systemd user service

Store the identity as the same user first. Create `~/.config/systemd/user/hivemind-voice-relay.service`. Change the
path to the virtual environment that holds the relay. For a server with a self-signed certificate, add `--selfsigned`
to `ExecStart`.

```ini
[Unit]
Description=HiveMind voice relay
After=sound.target

[Service]
ExecStart=%h/.venv/bin/hivemind-voice-relay
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
```

```bash
systemctl --user enable hivemind-voice-relay
systemctl --user start hivemind-voice-relay
loginctl enable-linger "$USER"
journalctl --user -u hivemind-voice-relay -f
```

`enable-linger` starts user services at boot.

## Raspberry Pi

The relay needs a microphone, a speaker and Python 3.11 or later. `arecord -l` lists input devices and `aplay -l` lists
output devices. To make card 1 the ALSA default, create `/etc/asound.conf`:

```
defaults.pcm.card 1
defaults.ctl.card 1
```

`ovos-vad-plugin-webrtcvad` is an alternative to the Silero VAD plugin. To use it, install it:

```bash
uv pip install --prerelease=allow ovos-vad-plugin-webrtcvad
```

Then select it in `mycroft.conf`:

```json
{"listener": {"VAD": {"module": "ovos-vad-plugin-webrtcvad"}}}
```

---
[← Architecture](architecture.md) · [Home](index.md) · [Next →](troubleshooting.md)
