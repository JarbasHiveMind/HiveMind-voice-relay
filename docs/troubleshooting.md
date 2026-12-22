# Troubleshooting

<!-- agent-hint
covers: the error messages of a relay that does not start, connect or answer
source: hivemind_voice_relay/__main__.py, hivemind_voice_relay/service.py
generated: no
verify: grep -q 'Timeout waiting for STT transcriptions' docs/troubleshooting.md && grep -q 'Timeout waiting for STT transcriptions' hivemind_voice_relay/service.py
see: development.md
-->

Find the message that you see.

## `ImportError: Wake Word hey_mycroft ... failed to load`

The wake word plugin is not installed:

```bash
uv pip install --prerelease=allow ovos-ww-plugin-precise-onnx
```

## `RuntimeError: NodeIdentity not set`

The relay has no access key, password or server address. The message names a command without `--app`. That command
fails on a new device. Use this one:

```bash
hivemind-client --app voice-relay set-identity --key <access_key> --password <password> --host <server_address>
```

## `protocol v3 Noise handshake FAILED`

The password is not the password of this client on the server. The relay tries again and does not stop. Store the
correct password with `set-identity`. After 5 failures in 60 seconds, the server refuses more attempts from that
access key until the period ends.

## `client Noise static key contradicts the pinned key`

The server pins the key of the first device that uses an access key. A different device, or a device with a new home
directory, gets this message. Add a new client for it, or clear the pin on the server:

```bash
hivemind-core reset-noise-pin <node_id>
```

## The server key changed

The relay pins the server key at the first connection. After a new installation of the server, run:

```bash
hivemind-client --app voice-relay forget-server
```

## `CERTIFICATE_VERIFY_FAILED`

The server has a self-signed certificate. Start the relay with `--selfsigned`.

## `Timeout waiting for STT transcriptions`

The server did not answer the STT request in 20 seconds. Examine these points:

1. `server.json` has the `binary_protocol` block of [Getting started](getting-started.md). The server log must show
   `BinaryData protocol: AudioBinaryProtocol`.
2. The client entry permits `recognizer_loop:b64_transcribe`. The server log shows `policy denied` when it does not.

```bash
hivemind-core allow-msg recognizer_loop:utterance recognizer_loop:b64_transcribe speak:b64_audio <node_id>
```

## The wake word never triggers

1. Say the wake word of `listener.wake_word`. The default is "hey mycroft".
2. Examine the microphone level with `alsamixer` and record a test:

```bash
arecord -D plughw:1,0 -f S16_LE -r 16000 -d 3 test.wav && aplay test.wav
```

3. To exclude the VAD plugin, try `ovos-vad-plugin-webrtcvad`.

## No sound

Examine the output device with `aplay -l` and the volume with `alsamixer`.

---
[← Deployment](deployment.md) · [Home](index.md) · [Next →](development.md)
