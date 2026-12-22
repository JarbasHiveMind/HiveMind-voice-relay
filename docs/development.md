# Run the tests

<!-- agent-hint
covers: how to run the tests, what they replace and what CI runs
source: tests/, pyproject.toml, .github/workflows/
generated: no
verify: test -f tests/e2e/test_relay_e2e.py && test -f tests/test_transport_config.py && test -f .github/workflows/release_preview.yml
see: index.md
-->

This page is for contributors.

```bash
git clone https://github.com/JarbasHiveMind/HiveMind-voice-relay
cd HiveMind-voice-relay
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow -e '.[e2e]'
pytest tests/
```

The ALSA microphone plugin builds `pyalsaaudio` from source. On Debian and Ubuntu, install `libasound2-dev` first.

| Path | What it examines |
| :--- | :--- |
| `tests/test_identity_app_name.py` | The identity name |
| `tests/test_transport_config.py` | The `stt_transport` and `tts_transport` settings |
| `tests/e2e/test_relay_e2e.py` | The relay classes against a real `hivemind-core` |
| `tests/e2e/test_bridge1_conformance.py` | Envelope and session rules |
| `tests/e2e/test_acl.py` | Message type permissions and skill blacklist |

The end-to-end tests use [hivescope](https://github.com/JarbasHiveMind/hivescope). They replace the microphone, VAD and
wake word factories with test objects. A small handler on the test server takes the place of STT and TTS. No audio
device is opened.

CI uses the reusable workflows of
[OpenVoiceOS/gh-automations](https://github.com/OpenVoiceOS/gh-automations). `build_tests.yml` runs `tests/` on Python
3.11 to 3.13.

---
[← Troubleshooting](troubleshooting.md) · [Home](index.md)
