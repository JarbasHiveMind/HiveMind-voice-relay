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
uv pip install --prerelease=allow hivemind-core hivemind-audio-binary-protocol \
    ovos-stt-plugin-server ovos-tts-plugin-server ovos-vad-plugin-silero ovos-ww-plugin-precise-onnx
```

Tell `hivemind-core` to process audio. Put this block in `~/.config/hivemind-core/server.json`. If the file does not
exist, create it with this content. `hivemind-core` adds the other settings at the first start.

```json
{
  "binary_protocol": {"module": "hivemind-audio-binary-protocol-plugin"}
}
```

With no other settings, the server reads the STT and TTS engines from `mycroft.conf`. The OpenVoiceOS defaults are the
public OpenVoiceOS STT and TTS servers.

`hivemind-core` sends the recognized text to an OpenVoiceOS message bus at `127.0.0.1:8181`. To get answers, run
[OpenVoiceOS](https://github.com/OpenVoiceOS/ovos-core) with its skills on the server machine. The relay connects
without it.

## 2. Add a client

A new client may send nothing until you permit message types. The relay needs three.

```bash
hivemind-core add-client --name my-relay --allow recognizer_loop:utterance \
    --allow recognizer_loop:b64_transcribe --allow speak:b64_audio
```

The output ends with these lines:

```text
Node ID: 1
Friendly Name: my-relay
Access Key: <access_key>
Password: <password>
Allowed Message Types: recognizer_loop:utterance, recognizer_loop:b64_transcribe, speak:b64_audio
```

## 3. Start the server

```bash
hivemind-core listen
```

The server listens on port 5678. The log ends with `ws listener started`.

## 4. Install the relay

```bash
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow HiveMind-voice-relay ovos-ww-plugin-precise-onnx
```

The install includes the ALSA microphone plugin, which builds `pyalsaaudio` from source. On Debian and Raspberry Pi OS,
install `build-essential` and `libasound2-dev` first.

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

These lines show a good start. The first start downloads the wake word model.

```text
hivemind_bus_client.protocol:receive_noise_handshake:648 - INFO - protocol v3 Noise session established (pattern=KKpsk0)
hivemind_voice_relay.service:on_ready:87 - INFO - HiveMind Voice Relay is ready.
ovos_plugin_manager.wakewords:load_module:207 - INFO - Loaded the Wake Word hey_mycroft with module ovos-ww-plugin-precise-onnx
ovos_ww_plugin_precise_onnx:download_model:73 - INFO - Model downloaded to <path>
PHAL is not available
```

Warnings about media backends and utterance transformers concern optional packages. PHAL is optional.

Wait until the wake word is loaded. Then say "hey mycroft". The log shows `New loop state: IN_COMMAND` and a start
sound plays. Say a command. The log shows `STT:` with the transcript, then `Speak:` with the answer.

---
[Home](index.md) · [Next →](configuration.md)
