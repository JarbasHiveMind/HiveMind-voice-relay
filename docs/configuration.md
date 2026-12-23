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

Each option is optional. When you do not give a value, the relay uses the default in this table. The relay does not
start without an access key, a password and a server address.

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
| Language of the STT request and of the utterance | `lang` | `en-US` |
| Microphone plugin | `listener.microphone.module` | `ovos-microphone-plugin-alsa` |
| VAD plugin | `listener.VAD.module` | `ovos-vad-plugin-silero` |
| Wake word | `listener.wake_word` | `hey_mycroft` |

The wake word is the name of an entry in `hotwords`. The entry names its plugin in `module`. The default entry
`hey_mycroft` uses `ovos-ww-plugin-precise-onnx`, which the relay installs. For a different wake word, add its entry
and install its plugin.

The VAD plugin finds the silence that ends a command.

To change the ALSA input device, set it under the plugin name:

```json
{
  "listener": {
    "microphone": {
      "module": "ovos-microphone-plugin-alsa",
      "ovos-microphone-plugin-alsa": {"device": "plughw:1,0"}
    }
  }
}
```

The audio plugin of the server accepts only 16 kHz, 16-bit audio. Do not change `sample_rate` or `sample_width` of the
microphone.

The server selects the STT and TTS engines and the voice. No setting of the relay selects them.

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

A binary message needs no type of its own, but the client entry must permit at least one type. Binary transport does
not have the size increase of base64. The base64 STT field carries samples only, with `sample_rate` and `sample_width`
in the same message (HIVEMIND-AUDIO-1 §2). Any value other than `binary` means `b64`.

## Transformer plugins

The relay runs transformer plugins that `mycroft.conf` names:

| Section | When it runs |
| :--- | :--- |
| `audio_transformers` | On the recorded command, before STT |
| `utterance_transformers` | On the transcript, before it goes to the server. A plugin can cancel the utterance. |
| `dialog_transformers` | On the text of a skill answer, before the TTS request |
| `tts_transformers` | On the answer audio, before playback |

The relay and the playback thread of `ovos-audio` both load `tts_transformers`. A plugin in this section runs two times
on each answer.

The OpenVoiceOS default configuration names some utterance transformers. They run when their packages are installed.
Enable each plugin on one side only, the relay or the server. If both run it, the effect occurs two times.

## Other optional parts

| Part | How to enable it |
| :--- | :--- |
| PHAL (hardware such as LEDs and buttons) | Install `ovos-PHAL` with `uv pip install --prerelease=allow ovos-PHAL`, and the PHAL plugin of your hardware |
| Media playback from the server | Install an audio backend plugin of `ovos-audio`. `enable_old_audioservice` must stay `true`, its default. |

---
[← Getting started](getting-started.md) · [Home](index.md) · [Next →](architecture.md)
