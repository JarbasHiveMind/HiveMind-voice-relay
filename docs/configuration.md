# Configure the relay

<!-- agent-hint
covers: command options, the identity file, plugins and audio transport of HiveMind-voice-relay
source: hivemind_voice_relay/__main__.py, hivemind_voice_relay/service.py
generated: no
verify: for o in key password host port siteid selfsigned; do grep -q "\-\-$o" docs/configuration.md && grep -q "click.option(\"--$o\"" hivemind_voice_relay/__main__.py || exit 1; done
see: architecture.md
-->

This page lists the settings of the relay.

## Command options

Each option is optional. Without it, the relay reads the value from the identity file.

| Option | Default | Effect |
| :--- | :--- | :--- |
| `--key` | identity file | Access key |
| `--password` | identity file | Password |
| `--host` | identity file | Server address. `ws://` is added when you give no scheme. |
| `--port` | identity file, or 5678 | Server port |
| `--selfsigned` | off | Accept a self-signed TLS certificate |
| `--siteid` | identity file, or `unknown` | Site of this satellite |

## Identity file

`hivemind-client --app voice-relay set-identity` writes `~/.config/hivemind/voice-relay/_identity.json`.
If that file does not exist, the relay reads an existing shared file, `~/.config/hivemind/_identity.json`.

## OpenVoiceOS configuration

The relay reads `~/.config/mycroft/mycroft.conf`. Without this file, the OpenVoiceOS defaults apply.

| Setting | Key | Default |
| :--- | :--- | :--- |
| Microphone plugin | `microphone.module` | `ovos-microphone-plugin-alsa` |
| VAD plugin | `listener.VAD.module` | `ovos-vad-plugin-silero` |
| Wake word | `listener.wake_word` | `hey_mycroft` |

The wake word is the name of an entry in `hotwords`. The entry names its plugin in `module`. The default entry
`hey_mycroft` uses `ovos-ww-plugin-precise-onnx`, which you install separately.

To change the ALSA input device, set it under the plugin name:

```json
{
  "microphone": {
    "module": "ovos-microphone-plugin-alsa",
    "ovos-microphone-plugin-alsa": {"device": "plughw:1,0"}
  }
}
```

The server selects the STT and TTS engines and the voice. The relay has no setting for them.

## Audio transport

```json
{
  "stt_transport": "b64",
  "tts_transport": "b64"
}
```

| Key | `b64` (default) | `binary` | Client entry must permit |
| :--- | :--- | :--- | :--- |
| `stt_transport` | `recognizer_loop:b64_transcribe` with base64 PCM | `STT_AUDIO_TRANSCRIBE` binary message | b64: `recognizer_loop:b64_transcribe` |
| `tts_transport` | `speak:b64_audio`, the answer is base64 WAV | `speak:synth`, the answer is a `TTS_AUDIO` binary message | b64: `speak:b64_audio`. binary: `speak:synth` |

A binary message needs no type of its own, but the client entry must permit at least one type. Binary transport sends
less data. The base64 STT field carries samples only, with `sample_rate` and `sample_width` in the same message
(HIVEMIND-AUDIO-1 §2). Any value other than `binary` means `b64`.

## Transformer plugins

The relay runs transformer plugins that `mycroft.conf` names:

| Section | When it runs |
| :--- | :--- |
| `audio_transformers` | On the recorded command, before STT |
| `utterance_transformers` | On the transcript, before it goes to the server. A plugin can cancel the utterance. |
| `tts_transformers` | On the answer audio, before playback |

The OpenVoiceOS default configuration names some utterance transformers. They run when their packages are installed.
Enable each plugin on one side only, the relay or the server. If both run it, the effect occurs two times.

## Other optional parts

| Part | How to enable it |
| :--- | :--- |
| PHAL (hardware such as LEDs and buttons) | Install `ovos-PHAL` |
| G2P visemes | Set `g2p.module` |
| Media playback | Install an ovos-audio backend plugin |

---
[← Getting started](getting-started.md) · [Home](index.md) · [Next →](architecture.md)
