import enum

from svdte.dte import DTEValue


class ActivityType(enum.Enum):
    """Defines which of the three allowed activity types an activity is set for.

    Entities in El Salvador may only have three activities registered at any one time, in cardinal sequence.
    """
    PRIMARY = 'primary'
    SECONDARY = 'secondary'
    TERTIARY = 'tertiary'


class Activity:
    """Represents an economic activity.

    The activity code set in the parameter corresponds to the enumerated name part of :py:enum:`svdte.dte.DTEValue` of type :py:enum:`svdte.dte.DTECat.ACT`.

    The enumeration keys are mapped to values from `CAT-019` in *Catálogos Facturicación Electrónica*.

    Description will be retrieved from the source document.

    :param activity_code: The text part of the activity enum. E.g. for `ACT_CULTIVO_CAFE` the value would be `cultivo_cafe`.
    :type activity_code: str (case insensitive )

    .. todo::
        Make possible to also set by numeric value aswell as enum directly.
    """
    def __init__(self, activity_code):
        v = getattr(DTEValue, activity_code).value
        if int(v[0]) != 19:
            raise ValueError('not a valid activity code type')
        self.code = v[1]
        self.desc = v[2]


"""Generate an :py:class:`svdte.act.Activity` instance from values in config.

The activity type defaults to `UNKNOWN` if not specified.

:param cfg: Configuration
:type cfg: svdte.config.Cfg
:param activity_type: The priority position of the activity for the entity.
:type activity_type: :py:enum:`svdte.act.ActivityType` 
:returns: The activity object
:rtype: :py:class:`svdte.act.Activity`
"""
def activity_from_config(cfg, activity_type=ActivityType.PRIMARY):
    k = "ACTIVITY_" + activity_type.value.upper()
    v = cfg.get(k)
    return Activity(v)
