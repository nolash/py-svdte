import enum

from svdte.dte import DTEValue


class ActivityType(enum.Enum):
    PRIMARY = 'primary'
    SECONDARY = 'secondary'
    TERTIARY = 'tertiary'


class Activity:

    def __init__(self, activity_code):
        v = getattr(DTEValue, activity_code).value
        if int(v[0]) != 19:
            raise ValueError('not a valid activity code type')
        self.code = v[1]
        self.desc = v[2]


def activity_from_config(cfg, activity_type=ActivityType.PRIMARY):
    k = "ACTIVITY_" + activity_type.value.upper()
    v = cfg.get(k)
    v = 'ACT_' + v
    return Activity(v)
