from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import soundfile as sf
import yaml

from src.run_trial import run_trial


def test_all_prompts_fit_their_windows():
    root = Path(__file__).resolve().parents[1]
    config = yaml.safe_load((root / "config/config.yaml").read_text(encoding="utf8"))
    for name, window in [("EC_instruction", "instruction_duration"), ("EO_instruction", "instruction_duration"),
                         ("general_instruction", "intro_min_wait"), ("good_bye", "goodbye_min_wait")]:
        prompt = root / config["stimuli"][name + "_voice"]["file"]
        assert 0 < sf.info(prompt).duration <= config["timing"][window]


def test_rest_is_a_timed_display_with_an_unconditional_offset(monkeypatch):
    from importlib import import_module
    trial = import_module("src.run_trial")
    stimulus, rest = Mock(), Mock()
    monkeypatch.setattr(trial, "StimUnit", Mock(side_effect=[stimulus, rest]))
    monkeypatch.setattr(trial, "set_trial_context", Mock())
    settings = SimpleNamespace(voice_enabled=True, key_list=["space"], subject_id=111, run_mode="human",
                               instruction_duration=12, EC_duration=180, triggers={"EC_onset":10,"EC_offset":11})
    bank = Mock()
    row = run_trial(None, None, settings, "EC", bank, block_id="block_0", block_idx=0)
    stimulus.add_stim.return_value.capture_response.assert_called_once_with(
        keys=["space"], duration=12, terminate_on_response=False,
    )
    bank.get.return_value.stop.assert_called_once()
    rest.add_stim.return_value.show.assert_called_once_with(duration=180, onset_trigger=10, offset_trigger=11)
    assert row["condition_id"] == "EC" and row["rest_duration_s"] == 180
