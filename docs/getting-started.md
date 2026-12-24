# Get a relay connected

<!-- agent-hint
covers: the path from an empty machine to a relay connected to a local hivemind-core
source: hivemind_voice_relay/__main__.py, hivemind_voice_relay/service.py, pyproject.toml
generated: no
verify: grep -q 'allow recognizer_loop:b64_transcribe --allow speak:b64_audio' docs/getting-started.md && grep -q 'speak:b64_audio' hivemind_voice_relay/service.py && grep -q 'app_name="voice-relay"' hivemind_voice_relay/__main__.py
see: configuration.md
-->

This page starts a server, adds a client for the relay, stores the identity on the device and connects.
The server and the relay can be the same machine. In that case, use `127.0.0.1` as the server address.
Both need Python 3.11 or later.

## 1. Install the server

```bash
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow hivemind-core hivemind-audio-binary-protocol ovos-messagebus \
    ovos-stt-plugin-server ovos-tts-plugin-server ovos-vad-plugin-silero
```

Tell `hivemind-core` to process audio. Put this block in `~/.config/hivemind-core/server.json`. If the file does not
exist, create it with this content. `hivemind-core` uses its default for each setting that the file does not give.

```json
{
  "binary_protocol": {"module": "hivemind-audio-binary-protocol-plugin"}
}
```

With no other settings, the audio plugin reads the STT and TTS engines from `mycroft.conf`. The default plugins of
OpenVoiceOS call public STT and TTS servers.

`hivemind-core` needs an OpenVoiceOS message bus at `127.0.0.1:8181`. With the default transport, the requests of the
relay go through this bus. Without it, the relay connects, but it gets no transcript and no answer.

## 2. Add a client

A client can send nothing until you permit message types. The relay needs three.

```bash
hivemind-core add-client --name my-relay --allow recognizer_loop:utterance \
    --allow recognizer_loop:b64_transcribe --allow speak:b64_audio
```

The output ends with these lines:

```text
Node ID: <node_id>
Admin Privileges: False
Friendly Name: my-relay
Access Key: <access_key>
Password: <password>
Allowed Message Types: recognizer_loop:utterance, recognizer_loop:b64_transcribe, speak:b64_audio
```

## 3. Start the server

Start the message bus in one terminal:

```bash
source .venv/bin/activate
ovos-messagebus
```

Start the server in a second terminal:

```bash
source .venv/bin/activate
hivemind-core listen
```

The server listens on port 5678. The log shows `ws listener started`.

The message bus alone gives transcripts and speech synthesis. To get answers, run the OpenVoiceOS skills service,
[ovos-core](https://github.com/OpenVoiceOS/ovos-core), with its skills on the same message bus.

## 4. Install the relay

Run these commands on the relay device. When the server is on the same machine, run them in a different directory, so
that the relay gets its own virtual environment.

```bash
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow HiveMind-voice-relay
```

The install includes the ALSA microphone plugin, which builds `pyalsaaudio` from source. On Debian and Raspberry Pi OS,
install `build-essential`, `python3-dev` and `libasound2-dev` first. The install also includes the plugin of the default
wake word.

## 5. Store the identity

Use the app name `voice-relay`. `hivemind-voice-relay` reads the identity of that name.

```bash
hivemind-client --app voice-relay set-identity \
  --key <access_key> --password <password> --host <server_address>
```

The last line of the output is:

```text
identity saved: /home/<user>/.config/hivemind/voice-relay/_identity.json
```

## 6. Run

```bash
hivemind-voice-relay
```

The terminal output of a good start has these messages:

- `HiveMind Voice Relay is ready.`
- `Loaded the Wake Word hey_mycroft with module ovos-ww-plugin-precise-onnx`
- `PHAL is not available`, when `ovos-PHAL` is not installed

The first start downloads the wake word model. The log shows `Downloading ONNX model:` with its address. When the
download is complete, the log shows `Model downloaded to`.

The log also reports missing audio backend plugins and missing utterance transformer plugins. These are optional parts.
The relay runs without them.

On the first start, wait for `Model downloaded to`. On a later start, wait for `Loaded the Wake Word`. Then say
"hey mycroft". The log shows `New loop state: IN_COMMAND` and a start sound plays. Say a command. The log shows `STT:`
with the transcript. When a skill answers, the log shows `Speak:` with the answer.

---
[Home](index.md) · [Next →](configuration.md)
