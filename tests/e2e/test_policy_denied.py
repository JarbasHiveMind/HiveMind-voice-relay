"""A refusal by a real hivemind-core reaches the relay's log."""
import time
from unittest.mock import MagicMock, patch

import pytest
from hivemind_bus_client.message import HiveMessage, HiveMessageType
from hivemind_bus_client.serialization import HiveMindBinaryPayloadType
from hivescope.topology import TopologyBuilder
from ovos_bus_client.message import Message

from hivemind_voice_relay import service

from .test_relay_e2e import _make_relay_bus


@pytest.fixture
def denied_relay(tmp_path):
    builder = TopologyBuilder()
    master = builder.add_master("M0", use_loopback=True)
    master.register_satellite("sat-key", password="sat-pass", allowed_types=[])
    builder.start_all()
    bus = None
    try:
        bus = _make_relay_bus(tmp_path, master.network_protocol.url, "sat-key", "sat-pass")
        bus.connect(site_id="relay-site")
        bus.wait_for_handshake(timeout=10)
        with patch.object(service.OVOSMicrophoneFactory, "create", return_value=MagicMock()), \
             patch.object(service.OVOSVADFactory, "create", return_value=MagicMock()), \
             patch.object(service.OVOSWakeWordFactory, "create_hotword", return_value=MagicMock()), \
             patch.object(service, "HMPlayback", return_value=MagicMock()):
            service.HiveMindVoiceRelay(bus=bus)
        yield bus
    finally:
        if bus is not None:
            bus.close()
        builder.stop_all()


def _refused(bus, send, log):
    """Send twice, wait for both refusals and return the warnings about them."""
    denials = []
    bus.on_mycroft("hive.policy.denied", denials.append)
    send()
    send()
    deadline = time.monotonic() + 10
    while len(denials) < 2 and time.monotonic() < deadline:
        time.sleep(0.05)
    assert len(denials) == 2, "the server did not refuse both messages"
    time.sleep(0.5)
    return [str(c.args[0]) for c in log.call_args_list if "denied" in str(c.args[0])]


@pytest.mark.timeout(60)
def test_a_refused_message_type_is_logged_once(denied_relay):
    bus = denied_relay
    with patch.object(service.LOG, "warning") as log:
        warned = _refused(bus, lambda: bus.emit(HiveMessage(
            HiveMessageType.BUS, payload=Message("speak:synth", {"utterance": "hi"}))), log)

    assert len(warned) == 1, warned
    assert "hivemind-core denied 'speak:synth'" in warned[0]
    assert "hivemind-core allow-msg speak:synth" in warned[0]


@pytest.mark.timeout(60)
def test_refused_audio_is_logged_once(denied_relay):
    bus = denied_relay
    kind = HiveMindBinaryPayloadType.RAW_AUDIO
    frame = HiveMessage(HiveMessageType.BINARY, payload=b"\0\0", bin_type=kind,
                        metadata={"sample_rate": 16000, "sample_width": 2})
    with patch.object(service.LOG, "warning") as log:
        warned = _refused(bus, lambda: bus.emit(frame, binary_type=kind), log)

    assert len(warned) == 1, warned
    assert "'binary'" in warned[0] and "hivemind-core allow-msg <type>" in warned[0]
