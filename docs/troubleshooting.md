# Troubleshooting

<!-- agent-hint
covers: the error messages of a relay that does not start, connect or answer
source: hivemind_voice_relay/__main__.py, hivemind_voice_relay/service.py
generated: no
verify: grep -q 'Timeout waiting for STT transcriptions' docs/troubleshooting.md && grep -q 'Timeout waiting for STT transcriptions' hivemind_voice_relay/service.py
see: development.md
-->

Find the message that you see.

## `Failed to load hotword`

The plugin of the wake word entry is not installed, or it did not start. The message names the wake word and the
plugin. Install that plugin in the environment of the relay. The relay installs the plugin of the default wake word.
That plugin downloads its model at the first start, so the first start needs network access.

## `RuntimeError: NodeIdentity not set`

The relay has no access key, password or server address. Store them:

```bash
hivemind-client --app voice-relay set-identity --key <access_key> --password <password> --host <server_address>
```

## The relay does not get past the start

The log shows `HiveMind websocket connection refused` or a different connection warning. The relay tries again and
does not stop. Examine the server address and port, and make sure that `hivemind-core listen` runs.

## `HiveMind refused this client`

The server refused the relay, or the relay refused the server. The relay process ends. The message gives the reason:

| Reason | Repair |
| :--- | :--- |
| `invalid api key` | Store the access key of a client that `hivemind-core list-clients` shows |
| `too many failed handshakes` | Correct the password. If the relay was reinstalled or moved, see `client Noise static key contradicts the pinned key` below. Wait 60 seconds and start the relay |
| `password below strength policy` | Add a client with a stronger password |
| the server key does not match the pinned key | See `server Noise static key CHANGED` below |

## `protocol v3 Noise handshake FAILED`

The usual cause is a password that is not the password of this client on the server. The relay tries again. By default,
the server refuses an access key after 5 failed handshakes in 60 seconds. A refusal ends the relay. Store the correct
password with `set-identity` and start the relay again.

## `client Noise static key contradicts the pinned key`

The server log shows this message. The server pins the key of the first device that uses an access key. A different
device, or a device with a different identity folder, fails this check. Add a new client for it, or clear the pin on
the server:

```bash
hivemind-core reset-noise-pin <node_id>
```

## `server Noise static key CHANGED`

The relay pins the server key at the first connection. When you reinstall the server, the keys do not match, and the
relay process ends. If you did not replace the server, another machine can be at this address. If you did, run
the `forget-server` command that the log prints. It starts with:

```bash
hivemind-client --app voice-relay forget-server
```

## `CERTIFICATE_VERIFY_FAILED`

The server has a self-signed certificate. Start the relay with `--selfsigned`.

## `no link to HiveMind: messages are dropped until it is back`

The connection to the server is lost. The relay connects again by itself. Say the command again after that.

## `Timeout waiting for STT transcriptions`

The server did not answer the STT request in 20 seconds. Examine these points:

1. `server.json` has the `binary_protocol` block of [Getting started](getting-started.md). The server log must show
   `BinaryData protocol: AudioBinaryProtocol`.
2. The OpenVoiceOS message bus of the server runs. The server log shows `the agent bus is unreachable` when it does not.
3. The client entry permits `recognizer_loop:b64_transcribe`. The server log shows
   `policy denied 'recognizer_loop:b64_transcribe'` when it does not.

```bash
hivemind-core allow-msg recognizer_loop:utterance recognizer_loop:b64_transcribe speak:b64_audio <node_id>
```

The server log can also show `policy denied` for the audio output events of the relay. These lines do not stop the
relay.

## `Empty STT`

The server answered with no transcript. Its STT engine heard no words, or it failed. Read the server log.

## The transcript shows, but no answer plays

1. Make sure that the OpenVoiceOS skills service runs on the message bus of the server.
2. Make sure that the client entry permits `recognizer_loop:utterance` and `speak:b64_audio`. With binary TTS
   transport, it must permit `speak:synth` instead of `speak:b64_audio`. The relay does not report a denial. The server
   log shows `policy denied`.

## `The server could not synthesize`

With base64 TTS transport, the server sent no audio because its TTS engine failed. Read the server log.

## The wake word never triggers

1. Say the wake word of `listener.wake_word`. The default is "hey mycroft".
2. Examine the microphone level with `alsamixer` and record a test:

```bash
arecord -D plughw:1,0 -f S16_LE -r 16000 -d 3 test.wav && aplay test.wav
```

## No sound

Examine the output device with `aplay -l` and the volume with `alsamixer`. The relay plays audio with a player program,
for example `play`, `pw-play`, `paplay` or `aplay`. The log shows `Can't find player for` when it finds none. On Debian,
`aplay` is in the `alsa-utils` package.

---
[← Deployment](deployment.md) · [Home](index.md) · [Next →](development.md)
