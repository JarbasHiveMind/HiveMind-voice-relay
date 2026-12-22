# How the relay works

<!-- agent-hint
covers: the listen loop, the STT and TTS messages and what runs on each side
source: hivemind_voice_relay/service.py
generated: no
verify: grep -q 'recognizer_loop:b64_transcribe' docs/architecture.md && grep -q 'recognizer_loop:b64_transcribe' hivemind_voice_relay/service.py && grep -q 'speak:b64_audio' hivemind_voice_relay/service.py
see: deployment.md
-->

This page tells what runs on the device and what goes between the device and the server.

```mermaid
sequenceDiagram
    participant S as Relay
    participant H as hivemind-core
    S->>S: VAD and wake word
    S->>H: recognizer_loop:b64_transcribe
    H-->>S: recognizer_loop:b64_transcribe.response
    S->>H: recognizer_loop:utterance
    H-->>S: speak
    S->>H: speak:b64_audio
    H-->>S: speak:b64_audio.response
```

## Listen loop

`HiveMindVoiceRelay` is a subclass of `SimpleListener` from
[ovos-simple-listener](https://github.com/TigreGotico/ovos-simple-listener). It reads the microphone and waits for the
wake word. Then it plays a start sound and records until the speech ends. No audio leaves the device before the wake
word.

The relay has one wake word. It has no continuous, hybrid, recording or sleep mode.

## Speech-to-text

`HiveMindSTT` sends the recorded samples to the server and waits up to 20 seconds for the transcript. Then the relay
sends the transcript as `recognizer_loop:utterance`. The messages `recognizer_loop:wakeword`, `record_begin` and
`record_end` stay on the device.

## Text-to-speech

`HMPlayback` is a subclass of the `ovos-audio` `PlaybackService`. For each `speak` message from the server, it asks the
server for the audio, writes the file to `/tmp/` and queues it for playback.

## The server side

`hivemind-core` alone does not process audio. The plugin
[hivemind-audio-binary-protocol](https://github.com/JarbasHiveMind/hivemind-audio-binary-protocol) answers
`recognizer_loop:b64_transcribe` and `speak:b64_audio` with the STT and TTS engines of the server. The server permits
message types for each client, so only a client with these grants can use the engines.

`ovos-dinkum-listener` and `ovos-audio` also have handlers for these two messages. A server that runs both on its
OpenVoiceOS message bus can answer a relay that uses base64 transport.

## Connection

`hivemind-bus-client` does the handshake, pins the server key at the first connection and connects again after a lost
connection.

---
[← Configuration](configuration.md) · [Home](index.md) · [Next →](deployment.md)
