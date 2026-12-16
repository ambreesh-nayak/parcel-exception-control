import json
import re

class InvalidEvidence(ValueError):
    pass

def token(p, key, pattern):
    value = p.get(key)
    if not isinstance(value, str) or len(value) > 128 or not re.fullmatch(pattern, value):
        raise InvalidEvidence(f"Invalid {key}.")
    return value

def choice(p, key, options):
    value = p.get(key)
    if not isinstance(value, str) or value not in options:
        raise InvalidEvidence(f"Invalid {key}.")
    return value

def integer(p, key, lower, upper):
    value = p.get(key)
    if type(value) is not int or not lower <= value <= upper:
        raise InvalidEvidence(f"{key} must be an integer between {lower} and {upper}.")
    return value

TITLE = "Parcel Exception Control"
INTRO = "Track parcel scans against a delivery state machine. Out-of-order scans and duplicates are recorded as exceptions without advancing parcel state."
FLOW={
 "accepted":{"in-transit"},"in-transit":{"out-for-delivery","delay"},"delay":{"in-transit"},
 "out-for-delivery":{"delivered","failed-attempt"},"failed-attempt":{"out-for-delivery","return-to-sender"},
 "delivered":set(),"return-to-sender":set(),
}
FIELDS=[
 {"name":"parcel","label":"Parcel ID","default":"PKG-1001"},
 {"name":"event","label":"Scanner event","options":list(FLOW)},
 {"name":"station","label":"Synthetic station","options":["sort-centre","delivery-hub","doorstep"]},
]
def decide(p, history):
    parcel=token(p,"parcel",r"PKG-[0-9]{4,8}")
    event=choice(p,"event",set(FLOW)); station=choice(p,"station",{"sort-centre","delivery-hub","doorstep"})
    prev=[r["event"] for r,o in history if o=="advanced" and r["parcel"]==parcel]
    if not prev and event!="accepted" or prev and event not in FLOW[prev[-1]]:
        return "exception","Invalid, duplicate or out-of-order scan. Previous status retained."
    if event in {"delivered","failed-attempt"} and station!="doorstep":
        return "exception","Delivery outcomes require a doorstep scan."
    if event=="accepted" and station!="sort-centre":
        return "exception","New parcels must enter through the sort centre."
    return "advanced",f"{parcel} is now {event}."
