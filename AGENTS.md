# AGENTS.md: HiveMind-voice-relay

## Purpose

A voice satellite that runs the microphone, VAD and wake word on the device. `hivemind-core` with
`hivemind-audio-binary-protocol` does STT and TTS.

## Map

| Path | Content |
| :--- | :--- |
| `hivemind_voice_relay/__main__.py` | The `hivemind-voice-relay` command |
| `hivemind_voice_relay/service.py` | Listen loop, remote STT, playback |
| `tests/`, `tests/e2e/` | Unit tests and end-to-end tests with a real `hivemind-core` |
| `docs/` | User and contributor pages, start at `docs/index.md` |

## Set up and test

```bash
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow -e '.[e2e]'
pytest tests/
```

The install builds `pyalsaaudio`. On Debian, install `build-essential`, `python3-dev` and `libasound2-dev` first.

## Rules

- The identity name is `voice-relay` (`tests/test_identity_app_name.py`).
- Do not add local STT or TTS models. That is the task of HiveMind-voice-sat.
- Base64 STT audio is samples only, with rate and width in the same message (HIVEMIND-AUDIO-1 §2).
- Missing credentials raise `RuntimeError`. A refusal by the server ends the process (`tests/test_link_outage.py`).
- The listener thread must not wait or raise while the link is down (`tests/test_link_outage.py`).
- Client protocol defects belong to `hivemind-bus-client`. Server protocol and permission defects belong to
  `hivemind-core`. Server STT and TTS defects belong to `hivemind-audio-binary-protocol`.
- Keep the bus client injectable, so that tests can give their own.
- Floor pins only, all metadata in `pyproject.toml`, no lockfile, no install from git.
- Do not edit `version.py` or `CHANGELOG.md`.
- Branch from `dev` and open a draft PR into `dev`.
