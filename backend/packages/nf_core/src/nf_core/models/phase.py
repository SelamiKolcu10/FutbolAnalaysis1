from enum import StrEnum


class Phase(StrEnum):
    """Oyun fazı; aksiyonu yapan takımın bakış açısından."""

    BUILD_UP = "build_up"  # kurulum
    ATTACK = "attack"  # hücum
    DEFENCE = "defence"  # savunma
    TRANSITION_TO_ATTACK = "transition_to_attack"  # hücuma geçiş
    TRANSITION_TO_DEFENCE = "transition_to_defence"  # savunmaya geçiş
    SET_PIECE = "set_piece"  # duran top
