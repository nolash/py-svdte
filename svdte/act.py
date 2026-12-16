"""!Economic activity types.
"""
import enum

from svdte.registry import DTEValue, DTEValueReverse, DTECat



class ActivityType(enum.IntEnum):
    """!Defines which of the three allowed activity types an activity is set for.

    Entities in El Salvador may only have three activities registered at any one time, in ordinal sequence. Practially, the primary activity is used unless otherwise specified.
    """
    
    ### The primary economic activity.
    PRIMARY = 0
    ### The secondary economic activity.
    SECONDARY = 1
    ### The tertiary economic activity.
    TERTIARY = 2


class Activity:
    """!Represents an economic activity.

    The activity code set in the parameter corresponds to the enumerated name part of `svdte.act.Activity` of type `svdte.dte.DTECat.ACT`.

    The enumeration keys are mapped to values from `CAT-019` in *Catálogos Facturicación Electrónica*.

    Description will be retrieved from the source document.

    @param activity_code The text part of the activity enum. E.g. for `ACT_CULTIVO_CAFE` the value would be `cultivo_cafe`. Or a `svdte.registry.DTEValue` of type `svdte.registry.DTECat.ACT`.
    @todo Require `DTEValue` and instead provide static method for instantiation through text (if needed).
    """
    def __init__(self, activity_code):
        if not isinstance(activity_code, DTEValue):
            activity_code = getattr(DTEValue, activity_code)
        self.typ = activity_code
        v = self.typ.value
        if int(v[0]) != 19:
            raise ValueError('not a valid activity code type')
        self.code = v[1]
        self.desc = v[2]


    @staticmethod
    def deserialize(o):
        """!Instantiate an Activity object from DTE JSON dict.

        Expects the graph under the `.emisor` or `.receptor` key.

        @param o dict corresponding to DTE JSON.
        @return Instantiated `Activity` object, according to the values in the DTE JSON document.
        """
        k = getattr(DTEValueReverse, DTECat.ACT.name + '_' + o['codActividad'])
        typ = getattr(DTEValue, k.value)
        return Activity(typ)


    def __str__(self):
        return self.desc


def activity_from_config(cfg):
    """!Generate an @ref act::Activity "svdte.act.Activity" instance from values in config.

    The activity type defaults to `UNKNOWN` if not specified.

    @param cfg Configuration (\ref config.Cfg)
    @param activity_type The priority position of the activity for the entity, as `svdte.act.ActivityType`.
    @return The instantiated `svdte.act.Activity` object.
    """
    r = []
    for s in ['PRIMARY', 'SECONDARY', 'TERTIARY']:
        k = "ACTIVITY_" + s
        v = cfg.get(k)
        if v != None:
            r.append(Activity(v))
    return r


def activity_deserialize(o):
    """!Convenience alias for Activity.deserialize, provided for consistency.

    @see svdte.act.Activity.deserialize
    """
    return Activity.deserialize(o)

