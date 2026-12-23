import datetime
from time import time


live_objects: dict[int, tuple[str, float]] = {}


def add_live_object(obj: object):
    live_objects[id(obj)] = obj.__class__.__name__, time()


def remove_live_object(obj: object):
    try:
        live_objects.pop(id(obj))
    except KeyError:
        pass


def print_live_objects():
    print("LIVE OBJECTS:")
    for obj_id, (obj_name, timestamp) in sorted(live_objects.items(), key=lambda i: i[1][1]):
        print(f"{hex(obj_id)} \t {obj_name} \t {datetime.datetime.fromtimestamp(timestamp)}")
