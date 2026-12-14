import copy
import datetime
import logging

# from configuration.config import IndentType
import math
import random
import re
import time
import traceback
import weakref

from configuration.constants.stat_type import StatType
#from fuzzywuzzy import process
from rapidfuzz import fuzz, process

import json
import hashlib

def dict_checksum(data: dict) -> str:
    serialized = json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")

    return hashlib.sha256(serialized).hexdigest()

import inspect
from functools import wraps
CALLED = 0
# this is a super cool decorator, just put it over a func and see what calls it
def show_caller(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        global CALLED
        CALLED += 1
        print(CALLED)
        caller = inspect.currentframe().f_back
        print(f"{func.__name__} was called by {caller.f_code}")
        return func(*args, **kwargs)
    return wrapper
'''
from systems.utils import show_caller
@show_caller
'''

def debug_print(*args, **kwargs):
    stack = traceback.extract_stack()
    filename, lineno, func, _ = stack[-2]
    print(f"[{filename}:{lineno} in {func}()]", *args, **kwargs)



class RefTracker:
    def __init__(self):
        self.refs = []

    def add_ref(self, obj):
        self.refs.append(weakref.ref(obj))

    def show_ref_of_id(self, line):
        refs = {}
        for ref in self.refs:
            obj = ref()  # dereference
            if obj is not None:
                if line in type(obj).__name__:
                    refs[random.randint(0,99999999)]=obj.__dict__
        return refs

        

    def show_ref_all(self, line = ''):
        if line != '':
            return self.show_ref_of_id(line)
        refs = {}
        for ref in self.refs:
            obj = ref()  # dereference
            if obj is not None:
                t = type(obj).__name__  # get class name as string
                # systems.utils.debug_print(t)
                # count per type
                refs[t] = refs.get(t, 0) + 1
            else:
                pass
                # systems.utils.debug_print("<collected>")


        debug_print("Ref sum:", refs)
        return refs

REFTRACKER = RefTracker()

TOUNLOAD = {}


def calculate_skill_hp_cost(actor, base_value):
    _cost = int(base_value + (actor.stat_manager.stats[StatType.LVL] * 0.5))
    return _cost

    _min = int(actor.stat_manager.stats[StatType.MPMAX] * 0.05)
    _absolute_minimum = 1
    _max = int(actor.stat_manager.stats[StatType.MPMAX] * 1)

    if _cost <= _absolute_minimum:
        return _absolute_minimum
    if _cost >= _max:
        return _max
    if _cost <= _min:
        return _min
    return _cost


def calculate_skill_mp_cost(actor, base_value):
    return 0
    _cost = int(base_value + (actor.stat_manager.stats[StatType.LVL] * 0.5))
    return _cost


def unload(obj_to_unload):
    #debug_print('added', obj_to_unload)
    TOUNLOAD[obj_to_unload] = 0


def unload_fr():
    silent = True
    global TOUNLOAD  # <-- This is important

    for r in REFTRACKER.refs:
        if get_object_parent(r()) == 'Item':
            if r() in TOUNLOAD:
                continue
                
            if r().inventory_manager == None:
                if not silent:
                    debug_print(f'unloading item since no inventory_manager... {r}{r().premade_id}')
                unload(r())

    _unloaded = []
    for obj_to_unload in TOUNLOAD:
        try:
            if type(obj_to_unload) == str:
                continue

            try:
                obj_to_unload.unload()
            except Exception as e:
                if not silent:
                    debug_print(f'{e}, {obj_to_unload}')

            obj_dict = obj_to_unload.__dict__

            for key in obj_dict:
                try:
                    obj_dict[key] = None
                except Exception as e:
                    if not silent:
                        debug_print(e)

            _unloaded.append(obj_to_unload)

        except Exception as e:
            if not silent:
                debug_print('EPIC ERROR',e)
        

    for i in _unloaded:
        del TOUNLOAD[i]

    # check if any items are without inventory_managers
    

    if not silent:
        tmp = []
        for r in TOUNLOAD:
            if type(r) != str:
                tmp.append(type(r))
        
        #debug_print(len(TOUNLOAD),len(REFTRACKER.refs))
        if len(REFTRACKER.refs) > 1750:
            debug_print(REFTRACKER.refs[1750])

    REFTRACKER.refs[:] = [r for r in REFTRACKER.refs if r() is not None]
    #print(tmp)
    #debug_print(f'to unload: {len(TOUNLOAD)}')
    #debug_print(f'REFS     : {len(REFTRACKER.refs)}')

    

def generate_name():
    names = [
        "Electro",
        "Auxy",
        "Niymiae",
        "Tanni",
        "Rahji",
        "Rahj",
        "Rahjii",
        "Redpot",
        "Kuro",
        "Christine",
        "Adne",
        "Ken",
        "Thomas",
        "Sandra",
        "Erling",
        "Viktor",
        "Wiktor",
        "Sam",
        "Dan",
        "Xsefe",
    ]

    return random.choice(names)


logging.basicConfig(
    filename="logs.log",  # Log file name
    level=logging.DEBUG,  # Log level
    format="%(asctime)s - %(levelname)s - [%(name)s] - %(message)s",
    filemode="a",  # 'a' is Append mode; use 'w' to overwrite
)


logging.getLogger("fuzzywuzzy").setLevel(logging.ERROR)

"""
logging.debug("This is a debug message.")
logging.info("This is an info message.")
logging.warning("This is a warning message.")
logging.error("This is an error message.")
logging.critical("This is a critical message.")
"""


colors = {
    "@black": "\x1b[0;30m",
    "@red": "\x1b[0;31m",
    "@green": "\x1b[0;32m",
    "@yellow": "\x1b[0;33m",
    "@blue": "\x1b[0;34m",
    "@purple": "\x1b[0;35m",
    "@cyan": "\x1b[0;36m",
    "@white": "\x1b[0;37m",
    "@bblack": "\x1b[1;30m",
    "@bred": "\x1b[1;31m",
    "@bgreen": "\x1b[1;32m",
    "@byellow": "\x1b[1;33m",
    "@bblue": "\x1b[1;34m",
    "@bpurple": "\x1b[1;35m",
    "@bcyan": "\x1b[1;36m",
    "@bwhite": "\x1b[1;37m",
    "@bgred": "\x1b[0;41m",
    "@bggreen": "\x1b[0;42m",
    "@bgyellow": "\x1b[0;43m",
    "@bgblue": "\x1b[0;44m",
    "@bgpurple": "\x1b[0;45m",
    "@bgcyan": "\x1b[0;46m",
    "@bgwhite": "\x1b[0;47m",
    "@important": "\x1b[1;33m",
    "@name_player": "\x1b[0;46m",
    "@name_enemy": "\x1b[0;47m",
    "@name_npc": "\x1b[0;47m",
    "@name_quest": "\x1b[0;47m",
    "@good": "\x1b[0;32m",
    "@bad": "\x1b[0;35m",
    "@normal": "\x1b[0m",
    "@back": "\x1b[0;00x",
    "@tip": "\x1b[1;33m",
    "@stat": "\x1b[0;35m",
    "@wall": "\x1b[100;30m",
    "@color": "\x1b[0;00y",
}


def match_word(word: str, l: list, get_score=False):
    # convert all to lowercase
    word = word.lower()
    _l = [x.lower() for x in l]

    # dont process empty, return first
    if not word.strip():
        return l[0]

    best_match, best_score = process.extractOne(word, _l)[:2]
    # get index of _l and then apply it to non lowercase list
    best_match = l[_l.index(best_match)]


    if get_score:
        return best_match, best_score
    else:
        return best_match


def get_matches(line, things):
    index = 1

    if "." in line:
        index = line.split(".")[0]
        line = line.split(".")[1]

    line = line.strip()

    thing_names = []
    for thing in things.values():
        if get_object_parent(thing) == 'Item':
            thing_names.append(remove_color(thing.pretty_name(show_affixes = True)))
        else:
            thing_names.append(remove_color(thing.pretty_name()))

    if index == "all":
        matches = match_word_get_list(line, thing_names)
        match_objects = []
        for val in things.values():
            if get_object_parent(thing) == 'Item':
                if line.lower() in remove_color(val.pretty_name(show_affixes = True)).lower():
                    match_objects.append(val)
            else:
                if line.lower() in remove_color(val.pretty_name()).lower():
                    match_objects.append(val)

        # print(matches)
        # print(match_objects)
        return match_objects

    try:
        index = int(index)
    except ValueError:
        index = 1

    if index == 0:
        index = 1

    # reverse the dictionary so you can search from last order
    if index <= -1:
        things_reversed = {}
        for i in reversed(things):
            things_reversed[i] = things[i]
        things = things_reversed
        # set the index to a positive value again
        index = abs(index)

    # get a list of matches
    matches = match_word_get_list(line, thing_names)

    # loop thru the matches, if the "line" is in the "things" name, add 1 to i, if i == index, then that is the "thing" you are looking for
    i = 1
    for val in things.values():
        # systems.utils.debug_print(index, matches[index-1][0].lower(),'----------', i, val.name)

        # if line.lower() in remove_color(val.name).lower():
        if line.lower() in remove_color(val.pretty_name()).lower():
            if i == index:
                return [val]
            i += 1


def get_match(line, things):
    index = 1

    # CLANKER
    found = next((obj for obj in things.values() if obj.id == line), None)
    if found:
        return found

    if "." in line:
        index = line.split(".")[0]
        line = line.split(".")[1]
        if len(index.split()) >= 2:
            return None

    line = line.strip()
    # index = index.strip()
    try:
        index = int(index)
    except ValueError:
        index = 1

    if index == 0:
        index = 1

    thing_names = []

    # reverse the dictionary so you can search from last order
    if index <= -1:
        things_reversed = {}
        for i in reversed(things):
            things_reversed[i] = things[i]
        things = things_reversed
        # set the index to a positive value again
        index = abs(index)

    # create a list of names for fuzzy wuzzy
    for thing in things.values():
        # thing_names.append(remove_color(thing.name))
        thing_names.append(remove_color(thing.pretty_name()))
        # systems.utils.debug_print(thing_names)

    # get a list of matches
    matches = match_word_get_list(line, thing_names)

    # loop thru the matches, if the "line" is in the "things" name, add 1 to i, if i == index, then that is the "thing" you are looking for
    i = 1
    for val in things.values():
        # systems.utils.debug_print(index, matches[index-1][0].lower(),'----------', i, val.name)

        # if line.lower() in remove_color(val.name).lower():
        if line.lower() in remove_color(val.pretty_name()).lower():
            if i == index:
                return val
            i += 1


def match_word_get_list(word: str, l: list):
    # dont process empty, return first
    if not word.strip():
        return [match for match in l]

    matches = process.extract(word, l, limit=None)
    best_matches = [match for match in matches]
    return best_matches

def remove_jump(line):
    # regex remove [jump] tags
    line = re.sub(r'\[/?jump(?:\s+[^\]]*)?\]', '', line)
    return line

'''
def remove_color(line):
    for color_code in colors:
        line = line.replace(color_code, "")

    # regex remove [jump] tags
    line = remove_jump(line)
    
    return line
'''

color_pattern = re.compile("|".join(map(re.escape, colors)))
def remove_color(line):
    line = color_pattern.sub("", line)
    line = remove_jump(line)
    return line

def print_colors():
    line = ""
    for color_code in colors:
        line = line + f"{colors[color_code]} {colors[color_code].replace('@', '@.')}  "
    return line

"""
_colors = copy.deepcopy(colors)
def add_color(line, color_settings=None):
    if color_settings != None:
        for i in _colors:
            if i not in color_settings:
                continue
            if color_settings[i] == "":
                continue
            # print(f'color "{i}" in settings')
            _colors[i] = color_settings[i]

    split = line.split("@")
    colors_used = []
    for word in split:
        word = "@" + word
        for color_code in _colors:
            if color_code in word:
                colors_used.append(color_code)

    for index, col in enumerate(colors_used):
        if col == "@back":
            if index >= 2:
                colors_used[index] = colors_used[index - 2]
            else:
                colors_used[index] = "@normal"

    for color_code in _colors:
        line = line.replace(color_code, "@color")

    for index, col in enumerate(colors_used):
        line = line.replace("@color", _colors[col], 1)

    return line
"""




'''
_colors = copy.deepcopy(colors)
COLOR_PATTERN = re.compile("|".join(re.escape(c) for c in _colors))
def add_color(line, color_settings=None):
    colors = _colors  # local binding = faster lookup

    # apply settings (small optimization: avoid repeated dict lookups)
    if color_settings:
        for k, v in color_settings.items():
            if v:
                colors[k] = v

    used = []
    back_stack = []

    def repl(match):
        code = match.group(0)

        if code == "@back":
            code = back_stack[-2] if len(back_stack) >= 2 else "@normal"

        back_stack.append(code)
        used.append(code)

        return colors.get(code, "")

    return COLOR_PATTERN.sub(repl, line)
'''
_colors = copy.deepcopy(colors)
COLOR_PATTERN = re.compile("|".join(re.escape(c) for c in _colors))
def add_color(line, color_settings=None):
    colors = _colors
    if color_settings:
        colors = _colors.copy()
        for k, v in color_settings.items():
            if v:
                colors[k] = v

    previous = "@normal"
    current = "@normal"

    def repl(match):

        nonlocal previous, current

        code = match.group(0)

        if code == "@back":
            code = previous

        previous = current
        current = code

        return colors.get(code, "")

    return COLOR_PATTERN.sub(repl, line)



def add_godot_url_skill_pretty_name(identifier, skill_id):
    from configuration.config import SKILLS
    _skill_name = SKILLS[skill_id]['name']
    _skill_id = skill_id
    output = _skill_name
    if identifier != None:
        if identifier.protocol.enabled_godot:
            url = ''
            url += f'Use {_skill_name}->use {_skill_name},'
            url += f'Practice {_skill_name}->practice {_skill_name},'
            url += f'Skill {_skill_name}->Skill {_skill_name},'
            output = f'[url={url}]{output}[/url]'
    return output

def add_godot_url_fight_etc(object, identifier, output):
    from configuration.constants.actor_status_type import ActorStatusType
    if identifier != None:
        if identifier.protocol.enabled_godot:
            spaces = 10
            _o = ''
            _o += f'[url=look]{"Look ":<{spaces}}[/url]'
            _o += f'[url=map]{"Map ":<{spaces}}[/url]'
            if identifier.status == ActorStatusType.FIGHTING:
                _o += f'[url=flee]{"Flee  ":<{spaces}}[/url]'
            else:
                _o += f'[url=fight]{"Fight ":<{spaces}}[/url]'

            #_o += f'[url=inventory]{"Inventory ":<{spaces}}[/url]'
            #_o += f'[url=equipment]{"Equipment ":<{spaces}}[/url]'
            _o += f'[url=get all]{"Get-All ":<{spaces}}[/url]'

            #_o += f'[url=practice]{"Practice ":<{spaces}}[/url]'
            _o += f'[url=skills]{"Skills ":<{spaces}}[/url]'
            #_o += f'[url=stats]{"Stats ":<{spaces}}[/url]'

            __o = ''
            __o += f'Stats->stats,'
            __o += f'Practice->practice,'
            __o += f'Inventory->inventory,'
            
            __o += f'Scrap->scrap,'
            __o += f'Reforge->reforge,'
            __o += f'Brew->brew,'

            __o += f'Equipment->equipment,'
            __o += f'Level Grit->level grit,'
            __o += f'Level Flow->level flow,'
            __o += f'Level Mind->level mind,'
            __o += f'Level Soul->level soul,'
            __o += f'Respec->respec,'
            _o += f'[url={__o}]{"Char ":<{spaces}}[/url]'
            _o += f'[url=Rest->rest,]{"Rest ":<{spaces}}[/url]'
            _o += f'[url=Log Out->set logout,]{"Quit ":<{spaces}}[/url]'
            return output + '\n' + _o#.replace('[/url]','\n[/url]')

    return output

def add_godot_url_items(object, identifier, output):
    if identifier != None:
        if identifier.protocol.enabled_godot:
            url = ''
            if object in identifier.inventory_manager.items.values():
                url += f'Identify {object.name}->identify {object.id},'
                if object.keep:
                    url += f'Unkeep {object.name}->unkeep {object.id},'
                else:
                    url += f'Keep {object.name}->keep {object.id},'
                if hasattr(object, 'equiped'):
                    if object.equiped:
                        url += f'Unequip {object.name}->equip {object.id},'
                    else:
                        url += f'Equip {object.name}->equip {object.id},'
                        url += f'Reforge {object.name}->reforge {object.id},'
                
                if object.can_tinker_with():
                    url += f'Drop {object.name}->drop {object.id},'
                    url += f'Scrap {object.name}->scrap {object.id},'

                
                        
            if object in identifier.room.inventory_manager.items.values():
                url += f'Look {object.name}->look {object.id},'
                if object.can_pick_up:
                    url += f'Get {object.name}->get {object.id},'

            for i in object.trigger_manager.triggers:
                if ' command_' not in ' '+i:
                    url += f'{i.capitalize()} {object.name}->{i} {object.id},'   

            url += f'Lore {object.name}->lore {object.name},'


            output = f'[url={url}]{output}[/url]'
    return output
    '''
            if object in identifier.inventory_manager.items.values() or object in identifier.room.inventory_manager.items.values():
                url += f'Target {object.name}->target {object.id},'
                if object in identifier.inventory_manager.items.values():
                    url += f'Identify {object.name}->identify {object.id},'
                else:
                    url += f'Look {object.name}->look {object.id},'

                #if object in identifier.inventory_manager.items.values():
                #    if identifier.trade_manager.trade != None:
                #        url += f'Trade-Offer {object.name}->trade offer {object.id},'

                if object.keep:
                    url += f'Unkeep {object.name}->unkeep {object.id},'
                else:
                    url += f'Keep {object.name}->keep {object.id},'

                if hasattr(object, 'equiped'):
                    if object.equiped:
                        url += f'Unequip {object.name}->equip {object.id},'
                    else:
                        url += f'Equip {object.name}->equip {object.id},'
                    url += f'Reforge {object.name}->reforge {object.id},'

                if object in identifier.inventory_manager.items.values():
                    url += f'Drop {object.name}->drop {object.id},'
                else:
                    url += f'Get {object.name}->get {object.id},'
                
                for i in object.trigger_manager.triggers:
                    if ' command_' not in ' '+i:
                        url += f'{i.capitalize()} {object.name}->{i} {object.id},'   

                url += f'Scrap {object.name}->scrap {object.id},'
            else:
                url += f'Lore {object.name}->lore {object.name},'

            output = f'[url={url}]{output}[/url]'
            #print(output)
            return output
    return output
    '''
def add_godot_url_actors(object, identifier, output):
    if identifier != None:
        if identifier.protocol.enabled_godot:
            url = ''
            url += f'Target {object.name}->target {object.id},'
            url += f'Look {object.name}->look {object.id},'
            if object.dialog_tree != None:
                url += f'Talk {object.name}->talk {object.id},'
            if type(object).__name__ == 'Player':
                url += f'Party-Invite {object.name}->party invite {object.id},'
                url += f'Duel {object.name}->duel {object.id},'
            for i in object.trigger_manager.triggers:
                if ' command_' not in ' '+i:
                    url += f'{i.capitalize()} {object.name}->{i} {object.id},' 

            output = f'[url={url}]{output}[/url]'
            #print(output)
            return output
    return output
'''
def add_godot_url_actors(obj, identifier, output):
    if identifier is None or not identifier.protocol.enabled_godot:
        return output

    name = obj.name
    obj_id = obj.id

    parts = [
        f"Target {name}->target {obj_id}",
        f"Look {name}->look {obj_id}",
    ]

    if obj.dialog_tree is not None:
        parts.append(f"Talk {name}->talk {obj_id}")

    if type(obj).__name__ == "Player":
        parts.append(f"Party-Invite {name}->party invite {obj_id}")

    for trigger in obj.trigger_manager.triggers:
        if not trigger.startswith("command_"):
            parts.append(f"{trigger.capitalize()} {name}->{trigger} {obj_id}")

    return f"[url={','.join(parts)}]{name},[/url]" if parts else output
'''

def add_godot_url_actor_yourself(object, identifier, output):
    if identifier != None:
        if identifier.protocol.enabled_godot:
            url = ''
            url += f'Target Yourself->target {object.id},'
            output = f'[url={url}]{output}[/url]'
            return output
    return output

class Table:
    def __init__(self, columns=0, spaces=5):
        self.columns = columns
        self.data = []
        self.SPACE = spaces

    def add_data(self, val, col="", filler=" ", add_to_start = False):
        data = {"val": str(val), "col": str(col), "fil": filler}
        if add_to_start:
            self.data.insert(0, data)
        else:
            self.data.append(data)


    def get_table(self):
        
        if not self.data:
            # systems.utils.debug_print("No data available to display.")
            return ""

        index = 0
        widths = [0] * self.columns
        i = 0

        elem_raw_list = []
        for elem in self.data:
            elem_raw = remove_color(elem["val"])
            pattern = r'\[url(?:=[^\]]*)?\](.*?)\[/url\]'
            elem_raw = re.sub(pattern, r'\1', elem_raw)
            elem_raw_list.append(elem_raw)



            if widths[i] < len(elem_raw) + self.SPACE:
                widths[i] = len(elem_raw) + self.SPACE
            i += 1
            if i == self.columns:
                index += 1
                i = 0

        output = ""
        i = 0
        index = 0

        for _, elem in enumerate(self.data):
            #elem_raw = remove_color(elem["val"])
            #pattern = r'\[url(?:=[^\]]*)?\](.*?)\[/url\]'
            #elem_raw = re.sub(pattern, r'\1', elem_raw)
            elem_raw = elem_raw_list[_]

            tmp_output = f"{elem_raw:<{widths[i]}}"
            if elem['col'] == '':
                tmp_output = tmp_output.replace(
                    elem_raw, elem["val"] + f"@normal"
                )
            else:
                tmp_output = tmp_output.replace(
                    elem_raw, elem["col"] + elem["val"] + f"@normal"
                )

            tmp_output = tmp_output.rstrip().ljust(len(tmp_output), elem["fil"])

            output += tmp_output
            i += 1
            if i == self.columns:
                output += f"\n"
                index += 1
                i = 0

        output = output[:-1] if output.endswith("\n") else output

        return output


def get_unix_timestamp():
    return int(time.time())


def get_datetime_from_unix(timestamp):
    return datetime.datetime.fromtimestamp(timestamp)


def get_datetime_ago_from_unix(timestamp):
    curr_time = get_unix_timestamp()
    # timestamp is the same as date_of_last_login

    ago = curr_time - timestamp
    ago = seconds_to_dhms(int(ago), return_as_dict=True)

    for i in ago:
        if not ago[i] == 0:
            return f"{ago[i]}{i[0]} ago"


def seconds_to_dhms(seconds, return_as_dict = False):
    seconds_in_day = 86400
    seconds_in_hour = 3600
    seconds_in_minute = 60

    days = seconds // seconds_in_day
    seconds = seconds - (days * seconds_in_day)

    hours = seconds // seconds_in_hour
    seconds = seconds - (hours * seconds_in_hour)

    minutes = seconds // seconds_in_minute
    seconds = seconds - (minutes * seconds_in_minute)

    if not return_as_dict:
        return f"{days:0>{2}}d{hours:0>{2}}h{minutes:0>{2}}m{seconds:0>{2}}s"
    else:
        return {"days": days, "hours": hours, "minutes": minutes, "seconds": seconds}
    # return("{0:.0f}:{1:.0f}:{2:.0f}:{3:.0f}".format(
    #    days, hours, minutes, seconds))

def seconds_to_dhm(seconds, return_as_dict = False):
    _d = seconds_to_dhms(seconds, return_as_dict = True)
    days =      _d['days']
    hours =     _d['hours']
    minutes =   _d['minutes']
    seconds =   _d['seconds']
    if not return_as_dict:
        return f"{days: >{2}}d {hours: >{2}}h {minutes: >{2}}m"
    else:
        return {"days": days, "hours": hours, "minutes": minutes}


import re


#  usually use 80
def chunkate(input_string, max_width=82):
    # Regex to match a color code (e.g., @red, @green, etc.) or a word
    color_code_regex = r"@[\w]+"

    # Split the string into chunks of color codes and normal text
    chunks = []
    i = 0
    while i < len(input_string):
        match = re.match(color_code_regex, input_string[i:])
        if match:
            # Found a color code
            chunks.append(match.group(0))
            i += len(match.group(0))
        elif input_string[i] in " \n":
            # Found whitespace or newline, add it as a separate chunk
            chunks.append(input_string[i])
            i += 1
        else:
            # Found normal text
            start = i
            while (
                i < len(input_string)
                and input_string[i] not in " \n"
                and not re.match(color_code_regex, input_string[i:])
            ):
                i += 1
            chunks.append(input_string[start:i])

    # Now we have a list of chunks, which could be either color codes or regular text.
    output = ""
    line_length = 0
    # systems.utils.debug_print(chunks)
    for chunk in chunks:
        # systems.utils.debug_print(repr(chunk))
        # If it's a color code, we don't add its length to the line length but just append it
        if chunk.startswith("@"):
            word_length = 0
            _chunk = chunk
            for col in colors:
                _chunk = _chunk.replace(col, "")
            word_length = len(_chunk)
            # systems.utils.debug_print(repr(chunk))
            # word_length = len(chunk) - len(colors.get(chunk, ''))  # Subtract the length of the color code itself
        elif chunk == "\n":
            word_length = 0
        else:
            # Normal word length is just the length of the word
            word_length = len(chunk)

        if chunk == "\n":
            # systems.utils.debug_print('RESET CHUNJ')
            # output += str('R'*(max_width-(line_length+word_length)))
            line_length = 0

        # Check if the word fits in the current line
        if line_length + word_length > max_width:
            # If it doesn't, add a line break
            # systems.utils.debug_print('NEW LINE')
            # output += str('N'*(max_width-(line_length)))
            output += "\n"
            line_length = 0  # Reset line length

        # Add the chunk (whether it's a color code or normal text) to the output
        output += chunk
        line_length += word_length
    return output


def add_line_breaks(input_string, max_width=82):
    return input_string + '\n'
    output = ""
    lines = input_string.split("\n")
    for l in lines:
        if len(remove_color(l)) >= max_width:
            output += chunkate(l) + "\n"
        else:
            output += l + "\n"
    return output


class IndentType:
    NONE = "none"
    MINOR = "minor"
    MAJOR = "major"


def indent(line, indent: IndentType):
    _indent = ""
    match indent:
        case IndentType.NONE:
            pass
        case IndentType.MINOR:
            _indent = "> "
        case IndentType.MAJOR:
            _indent = ">> "
    return (_indent) + line


# returns the topmost parent class name
def get_object_parent(obj):
    parent = obj.__class__.__mro__[-2].__name__
    return parent


def progress_bar(size, cur_value, max_value, color="@white", style=0):
    start = "["
    end = "]"

    bg_color = "@bg" + color[1::]

    if max_value == 0:
        percentage = 0
    elif max_value == cur_value:
        percentage = 100
    else:
        percentage = int((cur_value / max_value) * 100)

    match style:
        case 0:
            percentage_text = f"{percentage}%"
        case 1:
            percentage_text = f"{cur_value}/{max_value}"

    percentage_size = len(percentage_text)

    size -= percentage_size

    if max_value == 0:
        scaled_size = 0
    elif max_value == cur_value:
        scaled_size = size + percentage_size
    else:
        scaled_size = round((cur_value / max_value) * size)

    # output = ' '*(scaled_size+remaining_size)
    # output = bg_color + output

    # output = '#'*scaled_size
    # output = output + '.'*(size-scaled_size)
    output = " " * (size)
    output = output[: round(size / 2)] + percentage_text + output[round(size / 2) :]
    # systems.utils.debug_print(len(output))
    output = output
    scaled_size += round(percentage_size / 2)
    if percentage == 0:
        scaled_size = 0
    if percentage >= 100:
        scaled_size += round(percentage_size / 2)

    output = bg_color + output[:scaled_size] + "@normal" + output[scaled_size:]

    # output = bg_color + output[:scaled_size-int(percentage_size/2)] + color + output[scaled_size-int(percentage_size/2):]
    # output = bg_color + output

    """

    output = ('#'*scaled_size) + (','*(size-scaled_size))
    middle = math.ceil(len(output)/2)
    output = output[:middle] + percentage_text + output[middle:]
    output = bg_color + output
    output = output[:scaled_size+len(bg_color)] + color + output[scaled_size+len(bg_color):]
    #output = output[:len(bg_color)+scaled_size] + color
    """

    output = f"@normal[{output}@normal]"

    # output = '.'*(scaled_size+remaining_size) + percentage_text
    # output = output[int(len(output)):] + percentage_text
    # output = output[:scaled_size] + color + output[scaled_size:]
    # output = '['+bg_color + output + '@normal]'

    # output = start + bg_color + (' '*scaled_size) + color + (' '*remaining_size) + '@normal' + end

    return output


def sanitize_player_input(line):
    matches = re.findall(r'\[/?jump(?:\s+[^\]]*)?\]', line)
    line = line + ('[/jump]'*len(matches))
    return line
"""
import random
for i in range(0,101):
    col = random.choice('@red @green @cyan @yellow'.split())
    systems.utils.debug_print(add_color(progress_bar(8,i,100,col)))
"""


def get_two_objects_from_line(line: str, dict_1, dict_2):
    line = line.split(' ')

    compare_dict_1 = dict_1
    compare_dict_2 = dict_2


    FIRST_MATCH_OBJ = None
    SECOND_MATCH_OBJ = None

    found_action_with = ""
    for i in range(0, len(line)):
        best_match = get_match(
            " ".join(line[0 : i + 1]), {**compare_dict_1}
        )
        if best_match == None:
            continue

        found_action_with = " ".join(line[0 : i + 1])
        FIRST_MATCH_OBJ = best_match

    line = " ".join(line).replace(found_action_with, "", 1).strip().split(" ")
    line.insert(0, "IDK_AND_IDC!!")

    for i in range(0, len(line)):
        if " ".join(line[len(line) - i : len(line)]).strip() == "":
            continue

        _l_bozo = line[-i:]  # ' '.join(line[len(line)-i:len(line)])
        best_match = get_match(
            " ".join(_l_bozo), {**compare_dict_2}
        )
        if best_match == None:
            continue
        SECOND_MATCH_OBJ = best_match

    """
    if len(line) <= 1:
        if FIRST_MATCH_OBJ == None:
            player.send_line(f'Use what?   - "{line}"')
            return False        
    """


    return FIRST_MATCH_OBJ, SECOND_MATCH_OBJ


if __name__ == "__main__":
    line = "@reda@backb@redhello@greenchat@backwhatsup"
    debug_print(add_color(line))

    input_string = "This this is a test @redtest\n of the line breaking @greenwith\n color and @back new ttt lines wo. This is a test @redtest of the line breaking @greenwith color and @back new lines. This is a test @redtest of"
    formatted_string = add_color(add_line_breaks(input_string))

    debug_print(formatted_string)
    strings = formatted_string.split("\n")
    for s in strings:
        debug_print(len(s))
