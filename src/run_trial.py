from functools import partial

from psyflow import StimUnit, set_trial_context, next_trial_id

# trial stages use task-specific phase labels via set_trial_context(...)


def run_trial(
    win,
    kb,
    settings,
    condition,
    stim_bank,
    trigger_runtime=None,
    block_id=None,
    block_idx=None,
):
    """Run one rest trial (condition-specific instruction + rest window)."""
    trial_id = next_trial_id()
    condition_id = str(condition)
    rest_duration = getattr(settings, f"{condition_id}_duration")
    trial_data = dict(
        subject_id=settings.subject_id, run_mode=settings.run_mode,
        trial_id=trial_id, block_id=block_id, block_idx=block_idx, phase="fixation",
        condition=condition_id, condition_id=condition_id, rest_duration_s=rest_duration,
    )

    make_unit = partial(StimUnit, win=win, kb=kb, runtime=trigger_runtime)

    # phase: block_instruction
    instruction_unit = make_unit(unit_label="instruction").add_stim(stim_bank.get(f"{condition_id}_instruction"))
    voice = stim_bank.get(f"{condition_id}_instruction_voice") if settings.voice_enabled else None
    if voice is not None:
        instruction_unit.add_stim(voice)

    set_trial_context(
        instruction_unit,
        trial_id=trial_id,
        phase="block_instruction",
        deadline_s=settings.instruction_duration,
        valid_keys=list(settings.key_list),
        block_id=block_id,
        condition_id=condition_id,
        task_factors={"condition": condition_id, "stage": "block_instruction", "block_idx": block_idx},
        stim_id=f"{condition_id}_instruction",
    )
    # Flag accidental continuation attempts without advancing or emitting response markers.
    instruction_unit.capture_response(
        keys=settings.key_list, duration=settings.instruction_duration, terminate_on_response=False,
    ).to_dict(trial_data)
    trial_data["instruction_incidental_space"] = bool(instruction_unit.get_state("response"))

    if voice is not None:
        voice.stop()

    # Passive rest uses display offsets, independent of any incidental keys.
    rest_unit = make_unit(unit_label="rest").add_stim(stim_bank.get(f"{condition_id}_stim"))
    set_trial_context(
        rest_unit,
        trial_id=trial_id,
        phase="fixation",
        deadline_s=rest_duration,
        valid_keys=[],
        block_id=block_id,
        condition_id=condition_id,
        task_factors={"condition": condition_id, "stage": "rest_window", "block_idx": block_idx},
        stim_id=f"{condition_id}_stim",
    )
    rest_unit.show(
        duration=rest_duration,
        onset_trigger=settings.triggers.get(f"{condition_id}_onset"),
        offset_trigger=settings.triggers[f"{condition_id}_offset"],
    )
    rest_unit.to_dict(trial_data)
    return trial_data
