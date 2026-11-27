"""Stage data and stage progression helpers."""

from .config import STAGES


class StageDirector:
    """Controls the three-stage progression and two encounters per stage."""

    def __init__(self):
        self.stage_index = 0
        self.encounter_index = 0
        self.transition_timer = 0.0

    @property
    def stage(self):
        return STAGES[self.stage_index]

    @property
    def is_boss_encounter(self):
        return self.encounter_index == 1

    def start(self):
        self.stage_index = 0
        self.encounter_index = 0
        self.transition_timer = 0.0

    def next_encounter(self):
        if self.encounter_index == 0:
            self.encounter_index = 1
            return "BOSS"
        if self.stage_index < len(STAGES) - 1:
            self.stage_index += 1
            self.encounter_index = 0
            return "NEXT_STAGE"
        return "VICTORY"
