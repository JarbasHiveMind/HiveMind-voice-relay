"""The first run of the command on a new device, with the default settings."""
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from hivemind_voice_relay import __main__ as entry
from hivemind_voice_relay import service

SET_IDENTITY = "'hivemind-client --app voice-relay set-identity'"


@pytest.fixture
def new_user(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))


def test_the_command_names_the_working_set_identity(new_user):
    result = CliRunner().invoke(entry.connect, [])
    assert isinstance(result.exception, RuntimeError)
    assert SET_IDENTITY in str(result.exception)


def test_the_service_names_the_working_set_identity(new_user):
    with pytest.raises(RuntimeError) as error:
        service.get_bus()
    assert SET_IDENTITY in str(error.value)


def test_the_default_wake_word_loads(new_user, tmp_path):
    """The package installs the plugin that the default configuration names.
    The microphone, the server and the wake word model are stand-ins."""
    from ovos_ww_plugin_precise_onnx import PreciseOnnxHotwordPlugin
    model = tmp_path / "hey_mycroft.onnx"
    model.touch()
    with patch.object(PreciseOnnxHotwordPlugin, "download_model", return_value=str(model)), \
         patch("ovos_ww_plugin_precise_onnx.PreciseOnnxEngine") as engine, \
         patch.object(entry, "HiveMessageBusClient"), \
         patch.object(entry, "wait_for_exit_signal"), \
         patch.object(service, "HMPlayback"), \
         patch.object(service, "OVOSMicrophoneFactory"), \
         patch.object(service, "OVOSVADFactory"), \
         patch.object(service.HiveMindVoiceRelay, "start", autospec=True) as start, \
         patch.object(service.HiveMindVoiceRelay, "stop"), \
         patch.dict("sys.modules", {"ovos_PHAL": None}):
        result = CliRunner().invoke(entry.connect, [
            "--host", "ws://127.0.0.1", "--key", "key", "--password", "password"])
    assert result.exception is None, result.exception
    relay = start.call_args.args[0]
    assert isinstance(relay.wakeword, PreciseOnnxHotwordPlugin)
    assert relay.wakeword.key_phrase == "hey_mycroft"
    assert engine.call_args.args == (str(model),)
