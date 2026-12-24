# HiveMind-voice-relay documentation

<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: diff <(ls docs/*.md | grep -v index.md | xargs -n1 basename | sort) <(grep -o '([a-z0-9-]*\.md)' docs/index.md | tr -d '()' | sort -u)
see: ../README.md
-->

A voice satellite that detects the wake word on the device and uses the STT and TTS of the server.

| Satellite | VAD | Wake word | STT | TTS |
| :--- | :--- | :--- | :--- | :--- |
| [hivemind-mic-satellite](https://github.com/JarbasHiveMind/hivemind-mic-satellite) | satellite | server | server | server |
| **HiveMind-voice-relay** | satellite | satellite | server | server |
| [HiveMind-voice-sat](https://github.com/JarbasHiveMind/HiveMind-voice-sat) | satellite | satellite | satellite | satellite |

"Satellite" means that the plugin runs in the satellite program. A plugin can call a remote service. The default STT and
TTS plugins of voice-sat call public OpenVoiceOS servers.

## Quickstart

```bash
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow HiveMind-voice-relay
hivemind-client --app voice-relay set-identity --key <access_key> --password <password> --host <server_address>
hivemind-voice-relay
```

The install builds `pyalsaaudio` from source. On Debian and Raspberry Pi OS, install `build-essential`, `python3-dev`
and `libasound2-dev` first.

Set up the server first, and permit the message types of the relay. Read [Getting started](getting-started.md).

## Pages

| Page | What you get there |
| :--- | :--- |
| [Getting started](getting-started.md) | A local server, a client entry, the identity and the first connection |
| [Configuration](configuration.md) | Command options, identity file, plugins and audio transport |
| [Architecture](architecture.md) | The listen loop and the STT and TTS messages |
| [Deployment](deployment.md) | A systemd service and Raspberry Pi notes |
| [Troubleshooting](troubleshooting.md) | Error messages and their repairs |
| [Development](development.md) | How to run the tests and what CI runs |
