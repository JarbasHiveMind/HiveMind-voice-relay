# HiveMind Voice Relay

<!-- agent-hint
covers: what HiveMind-voice-relay is, how to install it and connect it to hivemind-core
source: hivemind_voice_relay/__main__.py, hivemind_voice_relay/service.py, pyproject.toml
generated: no
verify: grep -q 'hivemind-client --app voice-relay set-identity' README.md && grep -q 'app_name="voice-relay"' hivemind_voice_relay/__main__.py
see: docs/index.md
-->

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![PyPI](https://img.shields.io/pypi/v/HiveMind-voice-relay)](https://pypi.org/project/HiveMind-voice-relay/)
[![Python](https://img.shields.io/pypi/pyversions/HiveMind-voice-relay)](https://pypi.org/project/HiveMind-voice-relay/)

`HiveMind-voice-relay` is a voice satellite of a [HiveMind](https://github.com/JarbasHiveMind/HiveMind-core) server.
The device detects speech and the wake word. It sends the audio of each command to the server. The server does
speech-to-text (STT), runs the intent and does text-to-speech (TTS). The device plays the answer.

| Satellite | VAD | Wake word | STT | TTS |
| :--- | :--- | :--- | :--- | :--- |
| [hivemind-mic-satellite](https://github.com/JarbasHiveMind/hivemind-mic-satellite) | satellite | server | server | server |
| **HiveMind-voice-relay** | satellite | satellite | server | server |
| [HiveMind-voice-sat](https://github.com/JarbasHiveMind/HiveMind-voice-sat) | satellite | satellite | satellite | satellite |

"Satellite" means that the plugin runs in the satellite program. A plugin can call a remote service. The default STT and
TTS plugins of voice-sat call public OpenVoiceOS servers.

## Install

Python 3.11 or later is necessary. The wake word plugin is a separate package.

```bash
uv pip install --prerelease=allow HiveMind-voice-relay ovos-ww-plugin-precise-onnx
```

## Quickstart

The server needs `hivemind-core` and
[hivemind-audio-binary-protocol](https://github.com/JarbasHiveMind/hivemind-audio-binary-protocol).
[Getting started](docs/getting-started.md) gives the full server setup.

On the server:

```bash
hivemind-core add-client --name my-relay --allow recognizer_loop:utterance \
    --allow recognizer_loop:b64_transcribe --allow speak:b64_audio
hivemind-core listen
```

On the satellite, with the access key and password that `add-client` printed:

```bash
hivemind-client --app voice-relay set-identity --key <access_key> --password <password> --host <server_address>
hivemind-voice-relay
```

## Documentation

| Page | Content |
| :--- | :--- |
| [Getting started](docs/getting-started.md) | From an empty machine to a connected relay |
| [Configuration](docs/configuration.md) | Command options, identity file, plugins, transport |
| [Architecture](docs/architecture.md) | What runs on the device and the messages it sends |
| [Deployment](docs/deployment.md) | systemd service and Raspberry Pi notes |
| [Troubleshooting](docs/troubleshooting.md) | Error messages and their repairs |
| [Development](docs/development.md) | Tests and CI |

## License

[Apache-2.0](LICENSE)
