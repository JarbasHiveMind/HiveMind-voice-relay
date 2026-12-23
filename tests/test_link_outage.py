"""An outage costs the listener no wait and no error, and a refusal ends the process."""
from threading import Event
from unittest.mock import patch

import pytest
from click.testing import CliRunner
from hivemind_bus_client.exceptions import HandshakeNotComplete
from hivemind_bus_client.message import HiveMessage, HiveMessageType
from ovos_bus_client.message import Message
from ovos_utils.fakebus import FakeBus
from pyee import EventEmitter
from speech_recognition import AudioData

from hivemind_voice_relay import __main__ as entry
from hivemind_voice_relay import service

RECORD = Message("recognizer_loop:record_begin")


class Bus:
    """The HiveMind client as the relay uses it."""

    def __init__(self):
        self.handshake_event = Event()
        self.handshake_event.set()
        self.internal_bus = FakeBus()
        self.sent, self.fail, self.local = [], None, []
        self.internal_bus.on("message", lambda m: self.local.append(Message.deserialize(m).msg_type))

    def on_mycroft(self, event, handler):
        self.internal_bus.on(event, handler)

    def emit(self, message, binary_type=None):
        if self.fail:
            raise self.fail
        self.sent.append(message)


def relay(bus):
    """The real HiveMindVoiceRelay around ``bus``, without audio or plugins."""
    with patch.object(service, "HMPlayback"), \
            patch.object(service, "OVOSMicrophoneFactory"), \
            patch.object(service, "OVOSVADFactory"), \
            patch.object(service, "OVOSWakeWordFactory"):
        service.HiveMindVoiceRelay(bus=bus)
    return bus


@pytest.fixture
def bus():
    return relay(Bus())


def test_nothing_is_sent_without_a_session_and_each_outage_is_logged_once(bus):
    bus.fail = AssertionError("emit() waits 10 s here")

    with patch.object(service.LOG, "warning") as warning:
        for up in (False, False, True, False):
            bus.handshake_event.set() if up else bus.handshake_event.clear()
            bus.fail = None if up else AssertionError("emit() waits 10 s here")
            bus.emit(RECORD)

    assert bus.sent == [RECORD]
    assert bus.local == [RECORD.msg_type] * 3
    assert warning.call_count == 2


def test_a_lost_question_emits_the_recognition_failure(bus):
    bus.handshake_event.clear()

    bus.emit(Message("recognizer_loop:utterance", {"utterances": ["hi"]}))

    assert "recognizer_loop:speech.recognition.unknown" in bus.local


@pytest.mark.parametrize("transport", ["b64", "binary"])
def test_audio_without_a_link_gives_no_transcript_and_no_wait(transport):
    bus = relay(Bus())
    with patch.object(service, "get_stt_transport", return_value=transport):
        stt = service.HiveMindSTT(bus)
    bus.handshake_event.clear()

    with patch.object(stt._response, "wait") as wait:
        assert stt.execute(AudioData(b"\x00\x00", 16000, 2), "en") == ""

    assert bus.sent == []
    wait.assert_not_called()


@pytest.mark.parametrize("error", [HandshakeNotComplete("x"), RuntimeError("x"), ValueError("x")])
def test_a_link_that_drops_during_emit_does_not_raise(error):
    def drop(message):
        bus.handshake_event.clear()
        raise error

    bus = Bus()
    bus.emit = drop
    relay(bus)

    assert bus.emit(RECORD) is False


@pytest.mark.parametrize("error", [BrokenPipeError(32, "Broken pipe"), HandshakeNotComplete("x")])
def test_a_send_that_fails_before_the_event_is_cleared_does_not_raise(error):
    def drop(message):
        raise error

    bus = Bus()
    bus.emit = drop
    relay(bus)

    assert bus.emit(RECORD) is False

def test_other_errors_are_not_hidden(bus):
    bus.fail = ValueError("not the link")

    with pytest.raises(ValueError, match="not the link"):
        bus.emit(RECORD)


def test_protocol_messages_are_not_held_back(bus):
    bus.handshake_event.clear()
    hello = HiveMessage(HiveMessageType.HELLO, payload={})

    bus.emit(hello)

    assert bus.sent == [hello]


def test_a_refused_client_ends_the_process(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    emitter = EventEmitter()

    with patch.object(entry, "HiveMessageBusClient") as client, \
            patch.object(entry, "HiveMindVoiceRelay"), \
            patch.object(entry, "wait_for_exit_signal",
                         lambda: emitter.emit("auth_rejected", "invalid api key")), \
            patch.object(entry.os, "_exit") as exit_, \
            patch.dict("sys.modules", {"ovos_PHAL": None}):
        client.return_value.emitter = emitter
        result = CliRunner().invoke(entry.connect, [
            "--host", "ws://127.0.0.1", "--key", "key", "--password", "password"])

    assert result.exception is None, result.exception
    exit_.assert_called_once_with(1)
