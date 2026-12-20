import random

import systems.utils
from actors.player_only_functions.settings import SETTINGS
from configuration.constants.actor_status_type import ActorStatusType
from configuration.constants.color import Color
#from configuration.config import get_icon
random = random.Random()

from collections import deque
#from systems.utils import show_caller
#@show_caller
from collections import deque

import time

import re

from systems.utils import dict_checksum

#data = {"b": 2, "a": 1}
#print(dict_checksum(data))


# -0.00010395050048828125
CLEANGRID = None
def command_map(self, line, return_gmcp = False):

    setting_render_walls = True #self.settings_manager.get_value(SETTINGS.VIEW_MAP_WALLS)
    if self.room == None:
        return
    room_id = self.room.id
    
    offsets = {
        "north":    (0, -1, 0),
        "west":     (-1, 0, 0),
        "south":    (0, 1, 0),
        "east":     (1, 0, 0),
    }
    
    
    #GRID_SIZE = 15*1
    GRID_SIZE_X = 11*3
    GRID_SIZE_Y = 5*3
    GRID_CENTER_X = GRID_SIZE_X // 2
    GRID_CENTER_Y = GRID_SIZE_Y // 2

    DEPTH = 8#GRID_SIZE_X // 1

    coords = {}
    _coords = self.get_nearby_rooms(view_range = DEPTH, ignore_z_change = True)
    for c in _coords:
        coords[self.room.world.rooms[_coords[c]]] = c

    rooms = self.room.world.rooms
    start_room = self.room
   
    global CLEANGRID

    if CLEANGRID is None:
        CLEANGRID = [
            [" " for _ in range(GRID_SIZE_X)]
            for _ in range(GRID_SIZE_Y)
        ]
        
    grid = [row.copy() for row in CLEANGRID]
    for room in coords:
        x, y, z = coords[room]
        gx = (x*2) + GRID_CENTER_X
        gy = (y*2) + GRID_CENTER_Y
        if 0 <= gx < GRID_SIZE_X and 0 <= gy < GRID_SIZE_Y:
            has_up = False
            has_down = False
            for _exit in room.exits:
                if _exit.direction == 'up' and not _exit.secret:
                    has_up = True
                if _exit.direction == 'down' and not _exit.secret:
                    has_down = True

            color = '@bblack'
            _color, _texture, _priority = room.get_wall_data()
            color = _color
            cell = _texture

            if cell == ' ':
                cell = '.'
                color = '@bblack'

            if room.is_player_present():
                color = "@cyan" 

            if (x, y, z) == (0, 0, 0):
                color = '@bgcyan'
            
            
            if has_up:
                cell = '<'
            if has_down:
                cell = '>'
            if has_down and has_up:
                cell = 'X'

            if room.get_real_id() not in self.tracked_explored_rooms and self.room != room:
                color = '@bblack'
                cell = '?'

            grid[gy][gx] = color + cell + Color.NORMAL       
            
            for _exit in room.exits:

                if _exit.direction in offsets:
                    _offset_gx = offsets[_exit.direction][0]
                    _offset_gy = offsets[_exit.direction][1]
                    _gx = _offset_gx + gx
                    _gy = _offset_gy + gy
                    if not _exit.is_active(self):
                        continue
                    if _exit.secret:
                        continue
                    if 0 <= _gx < GRID_SIZE_X and 0 <= _gy < GRID_SIZE_Y:
                        if _offset_gx != 0:
                            grid[_gy][_gx] = "@bblack-"
                        else:
                            grid[_gy][_gx] = "@bblack|"
    #'''
    _map = "\n".join("".join(row) for row in grid)
    
    col = '@bblack'
    tex = '#'

    top_border = f'{Color.NORMAL}<MAP START>'
    bot_border = f'\n{Color.NORMAL}<MAP END>'
    _map = top_border + '\n' + _map + bot_border
    _map = _map + '@normal'

    
    if return_gmcp:
        return str(_map)
    else:
        self.send_line(str(_map))


def command_mapaaa(self, line, return_gmcp = False):
    t_start = time.time()

    setting_render_walls = True #self.settings_manager.get_value(SETTINGS.VIEW_MAP_WALLS)
    if self.room == None:
        return
    room_id = self.room.id
    
    offsets = {
        "north":    (0, -1, 0),
        "west":     (-1, 0, 0),
        "south":    (0, 1, 0),
        "east":     (1, 0, 0),
    }
    
    
    #GRID_SIZE = 15*1
    GRID_SIZE_X = 11*3
    GRID_SIZE_Y = 5*3
    GRID_CENTER_X = GRID_SIZE_X // 2
    GRID_CENTER_Y = GRID_SIZE_Y // 2

    DEPTH = 8#GRID_SIZE_X // 1

    coords = {}
    _coords = self.get_nearby_rooms(view_range = DEPTH, ignore_z_change = True)
    for c in _coords:
        coords[self.room.world.rooms[_coords[c]]] = c

    rooms = self.room.world.rooms
    start_room = self.room
   
    width = int(GRID_SIZE_X/3)

    #grid = [" " for _ in range(GRID_SIZE_X * GRID_SIZE_Y)]
    global CLEANGRID

    if CLEANGRID is None:
        CLEANGRID = [" " for _ in range(GRID_SIZE_X * GRID_SIZE_Y)]
    grid = CLEANGRID.copy()

    
    
    
        
    for room in coords:
        x, y, z = coords[room]
        gx = (x*2) + GRID_CENTER_X
        gy = (y*2) + GRID_CENTER_Y
        if 0 <= gx < GRID_SIZE_X and 0 <= gy < GRID_SIZE_Y:
            has_up = False
            has_down = False
            for _exit in room.exits:
                if _exit.direction == 'up' and not _exit.secret:
                    has_up = True
                if _exit.direction == 'down' and not _exit.secret:
                    has_down = True

            color = '@bblack'
            _color, _texture, _priority = room.get_wall_data()
            color = _color
            cell = _texture

            if cell == ' ':
                cell = '.'
                color = '@bblack'

            if room.is_player_present():
                color = "@cyan" 

            if (x, y, z) == (0, 0, 0):
                color = '@bgcyan'
            
            
            if has_up:
                cell = '<'
            if has_down:
                cell = '>'
            if has_down and has_up:
                cell = 'X'

            if room.get_real_id() not in self.tracked_explored_rooms and self.room != room:
                color = '@bblack'
                cell = '?'


            grid[gy * GRID_SIZE_X + gx] = color + cell + Color.NORMAL       
            
            for _exit in room.exits:
                if _exit.direction in offsets:
                    _offset_gx = offsets[_exit.direction][0]
                    _offset_gy = offsets[_exit.direction][1]
                    _gx = _offset_gx + gx
                    _gy = _offset_gy + gy
                    if not _exit.is_active(self):
                        continue
                    if _exit.secret:
                        continue
                    if 0 <= _gx < GRID_SIZE_X and 0 <= _gy < GRID_SIZE_Y:
                        if _offset_gx != 0:
                            grid[_gy * GRID_SIZE_X + _gx] = "@bblack-"
                        else:
                            grid[_gy * GRID_SIZE_X + _gx] = "@bblack|"

    '''
    _locals = grid
    _checksum = dict_checksum(_locals)
    if _checksum in self.room.cached_get_nearby_rooms:
        _map = self.room.cached_get_nearby_rooms[_checksum]
        if return_gmcp:
            return str(_map)
        else:
            self.send_line(str(_map))
            return
    '''
    

    grid = [
        x
        for i, x in enumerate(grid, 1)
        for x in ((x, f"{x}\n") if i % 33 == 0 else (x,))
    ]

    

    _map = ''.join(grid)

    col = '@bblack'
    tex = '#'

    top_border = f'{Color.NORMAL}<MAP START>'
    bot_border = f'\n{Color.NORMAL}<MAP END>'
    _map = top_border + '\n' + _map + bot_border
    _map = _map + '@normal'

    if return_gmcp:
        return str(_map)
    else:
        self.send_line(str(_map))
        
def command_map3(self, line, return_gmcp=False):
    setting_render_walls = True #self.settings_manager.get_value(SETTINGS.VIEW_MAP_WALLS)
    if self.room == None:
        return
    room_id = self.room.id
    VIEW_RANGE = 7
    ROOM_AMOUNT = VIEW_RANGE
    PATH_AMOUNT = VIEW_RANGE
    ROOM_WIDTH = 3
    PATH_WIDTH = 2
    MAP_WIDTH = ROOM_WIDTH * VIEW_RANGE + (PATH_WIDTH * (VIEW_RANGE + 1)) + 0
    START_LOC = f"{VIEW_RANGE},{VIEW_RANGE}"

    class Art:
        # all
        GROUND = f"{Color.MAP_ROOM}+"
        GROUND_UNEXPLORED = f"{Color.MAP_ROOM}?"
        NS = f"{Color.MAP_PATH}|"
        EW = f"{Color.MAP_PATH}-"
        EMPTY = f" "
        EMPTYWALL = EMPTY  #                f'{Color.MAP_WALL}   '

        DOOR_M = f"{Color.MAP_ROOM}^"
        DOOR_L = f"{Color.MAP_ROOM}|"
        DOOR_R = f"{Color.MAP_ROOM}|"

        QUEST = f"{Color.MAP_IMPORTANT}?"

        # middle
        RECALL_SITE = f"{Color.GOOD}+"
        PLAYER_HERE = f"{Color.MAP_PLAYER}@"
        # SPECIAL_EXIT =              f'{Color.MAP_NORMAL}?'
        # SPECIAL_EXIT_AND_PLAYER =   f'{Color.MAP_NORMAL}?'
        RECALL_SITE_AND_PLAYER = f"{Color.MAP_PLAYER}+"

        # right
        STAIRS_DOWN = f"{Color.MAP_NORMAL}>"
        # left
        STAIRS_UP = f"{Color.MAP_NORMAL}<"

    offsets = {
        "north": [0, -2],
        "west": [-2, 0],
        "south": [0, 2],
        "east": [2, 0],
        #'left':  [ -2 ,  0 ],
        #'right': [ 2  ,  0 ],
        # up and down need to FUCK OFF
        # otherwise they mess up and override other rooms they are on top of or under of
        #"up": [0, 0 + 1000],
        #"down": [0, 0 + 1000],
    }

    offsets_path = {
        "north": [0, -1],
        "west": [-1, 0],
        "south": [0, 1],
        "east": [1, 0],
        #'left':  [ -1 ,  0 ],
        #'right': [ 1  ,  0 ],
        # up and down need to FUCK OFF
        # otherwise they mess up and override other rooms they are on top of or under of
        #"up": [0, 0 + 1000],
        #"down": [0, 0 + 1000],
    }

    t = systems.utils.Table((VIEW_RANGE * 2) + 1, 0)

    grid = {}
    start_room = self.protocol.factory.world.rooms[room_id]
    grid[START_LOC] = room_id

    for _exit in start_room.get_active_exits(self):
        if _exit.direction not in offsets:
            continue
        if _exit.secret:
            continue
        if _exit.item_required != None:
            continue
        # do not duplicate if room leads to one that already is placed
        if _exit.to_room_id in grid.values():
            continue

        x = 0
        y = 0
        x += offsets[_exit.direction][1] + VIEW_RANGE
        y += offsets[_exit.direction][0] + VIEW_RANGE

        

        _loc = f"{x},{y}"

        if _loc not in grid:
            grid[_loc] = _exit.to_room_id

        x += -offsets_path[_exit.direction][1]
        y += -offsets_path[_exit.direction][0]
        _loc = f"{x},{y}"

        if _loc not in grid:
            grid[_loc] = "PATH"

    _grid = {}
    for r in grid:
        _grid[r] = grid[r]

    already_checked = []
    for r in range(0, VIEW_RANGE * 1):
        for room_loc in _grid:
            
            if room_loc in already_checked:
                continue
            else:
                already_checked.append(room_loc)

            # systems.utils.debug_print(_grid[room_loc])
            if grid[room_loc] == "PATH":
                continue

            

            room = self.protocol.factory.world.rooms[grid[room_loc]]

            #if room.get_real_id() not in self.tracked_explored_rooms:
            #    continue

            # if room.doorway:
            #    continue

            _x = int(room_loc.split(",")[0])
            _y = int(room_loc.split(",")[1])

            

            for _exit in room.get_active_exits(self):
                if _exit.direction not in offsets:
                    continue
                if _exit.secret:
                    continue
                # if room.get_real_id() not in self.tracked_explored_rooms:
                #    continue
                # if _exit.item_required != None:
                #    continue

                # do not duplicate if room leads to one that already is placed
                # if _exit.to_room_id in grid.values():
                #    continue
                x = _x
                y = _y
                x += offsets[_exit.direction][1]
                y += offsets[_exit.direction][0]

                #print(x, y)
                #if x < 0 or x > VIEW_RANGE*2:
                #    continue
                #if y < 0 or y > VIEW_RANGE*2:
                #    continue
                
                _loc = f"{x},{y}"

                # if _loc not in grid:
                #    continue

                if not room.doorway:  # and room.get_real_id() in self.tracked_explored_rooms:
                    # systems.utils.debug_print(_exit.to_room_id, grid.values())
                    if _exit.to_room_id not in grid.values():
                        if _loc in grid:
                            continue

                        grid[_loc] = _exit.to_room_id

                x += -offsets_path[_exit.direction][1]
                y += -offsets_path[_exit.direction][0]
                
                _loc = f"{x},{y}"

                # if not room.doorway:
                if _loc not in grid:
                    grid[_loc] = "PATH"

        _grid = {}
        for r in grid:
            _grid[r] = grid[r]

    # systems.utils.debug_print(grid)
    for _x in range(0, (VIEW_RANGE * 2) + 1):
        for _y in range(0, (VIEW_RANGE * 2) + 1):
            """
            cords = f'{_x},{_y}'
            if cords not in grid:
                t.add_data('...','@red')
                continue
            if grid[cords] == 'PATH':
                t.add_data('XXX')
                continue
            if cords in grid:
                #t.add_data(grid[cords])
                t.add_data('!!!')
                continue
            t.add_data('ERR','@red')
            """
            loc = f"{_x},{_y}"

            cell = ""

            _grid = grid

            if loc not in grid:
                (
                    __x,
                    __y,
                ) = map(int, loc.split(","))

                directions = {
                    "w": f"{__x - 1},{__y}",
                    "e": f"{__x + 1},{__y}",
                    "n": f"{__x},{__y + 1}",
                    "s": f"{__x},{__y - 1}",
                    "ne": f"{__x + 1},{__y + 1}",
                    "nw": f"{__x - 1},{__y + 1}",
                    "se": f"{__x + 1},{__y - 1}",
                    "sw": f"{__x - 1},{__y - 1}",
                }

                walled = False
                """
                if any(
                    d in grid and grid[d] in self.room.world.rooms and self.room.world.rooms[grid[d]].doorway is True
                    for d in directions.values()
                ):
                    cell = 'x' * 3
                    t.add_data(cell)
                    walled = True
                    continue
                """
                if setting_render_walls:
                    if not walled:
                        # if d['n'] not in grid and d['w'] not in grid and d['e'] not in grid and d['s'] not in grid     and d['sw'] not in grid and d['se'] not in grid and d['nw'] not in grid and d['ne'] not in grid:
                        if all(
                            d not in grid or grid[d] == "PATH"
                            for d in directions.values()
                        ):
                            cell = Art.EMPTYWALL * PATH_WIDTH

                            show_noise = False
                            if show_noise:
                                random.seed(self.room.id + loc)
                                _string = ',.;:-_¨\'"^~`+%&#'#+(' '*100)

                                a = _string[random.randint(0,len(_string)-1)]
                                b = _string[random.randint(0,len(_string)-1)]
                                #c = _string[random.randint(0,len(_string)-1)]
                                cell = a+b


                            t.add_data("@normal" + cell)
                            walled = True
                            continue

                    cell = ["@red", "X", "999999999"]
                    for d in directions.values():
                        if d in grid:
                            if grid[d] in self.room.world.rooms:
                                wall_data = self.room.world.rooms[
                                    grid[d]
                                ].get_wall_data()
                                if len(wall_data) == 3:
                                    w_col, w_char, w_prio = wall_data
                                else:
                                    w_col, w_char, w_prio = cell
                                if int(cell[2]) >= int(w_prio):
                                    cell = [w_col, w_char, w_prio]

                    #cell = f"{cell[0]}{cell[1]}"

                    if _y % 2 != 0:
                        cell = f"{cell[0]}{cell[1]*ROOM_WIDTH}"

                    else:
                        cell = f"{cell[0]}{cell[1]*PATH_WIDTH}"

                    if not walled:
                        for _dir in directions:
                            if directions[_dir] not in grid:
                                t.add_data(cell)
                                walled = True
                                break

                if not walled:
                    cell = " " * PATH_WIDTH
                    t.add_data(cell)
                    walled = True
                continue

            # if grid[loc] == 'PATH':
            #    cell = ' '+Art.GROUND+' '
            #    t.add_data(cell)
            #    continue

            if grid[loc] == "PATH":
                __x, __y = loc.split(",")
                __x = int(__x)
                __y = int(__y)
                left = f"{__x - 1},{__y}"
                right = f"{__x + 1},{__y}"
                north = f"{__x},{__y + 1}"
                south = f"{__x},{__y - 1}"
                # cell = ' '+Art.GROUND+' '
                _left = left in grid
                _right = right in grid
                _north = north in grid
                _south = south in grid

                if _left or _right:
                    cell = " " + Art.NS + " "
                if _north or _south:
                    cell = "" + (Art.EW * PATH_WIDTH) + ""

                t.add_data(cell)
                continue

            room = self.protocol.factory.world.rooms[grid[loc]]
            quest_not_started = False
            quest_turn_in = False

            for actor in room.get_actors(players_first = True).values():
                important_dialog_dict = actor.get_important_dialog(
                    actor_to_compare=self, return_dict=True
                )
                if important_dialog_dict == False:
                    continue
                if important_dialog_dict["quest_not_started"]:
                    quest_not_started = True
                if important_dialog_dict["quest_turn_in"]:
                    quest_turn_in = True

            # systems.utils.debug_print(room)
            # left
            cell = ""
            # if room.doorway:
            #    cell += Art.DOOR_L
            if "up" in [x.direction for x in room.exits if not x.secret]:
                cell += Art.STAIRS_UP
            else:
                cell += Art.EMPTY

            # mid
            if 100 == 10:
                pass

            elif room.can_be_recall_site and loc == START_LOC:
                cell += Art.RECALL_SITE_AND_PLAYER
            # elif len([ x for x in room.exits if x.direction not in offsets ]) != 0 and loc == START_LOC: #set(offsets.keys()) - set(grid[loc].exits.keys()):
            #    cell += Art.SPECIAL_EXIT_AND_PLAYER
            elif loc == START_LOC:
                cell += Art.PLAYER_HERE
            elif room.get_real_id() not in self.tracked_explored_rooms:
                cell += Art.GROUND_UNEXPLORED
            # elif room.doorway:
            #    cell += Art.DOOR_M
            elif room.can_be_recall_site:
                cell += Art.RECALL_SITE
            # elif len([ x for x in room.exits if x.direction not in offsets ]) != 0:
            #    cell += Art.SPECIAL_EXIT
            elif quest_not_started or quest_turn_in:
                cell += Art.QUEST  # '?'
            else:
                cell += Art.GROUND

            # right
            # if room.doorway:
            #    cell += Art.DOOR_R
            if "down" in [x.direction for x in room.exits if not x.secret]:
                cell += Art.STAIRS_DOWN
            else:
                cell += Art.EMPTY

            t.add_data(cell)
            # self.send_line(t.get_table()+'\n\n\n-----------\n\n\n')

    # empty space stripper
    """
    output = t.get_table()
    split_output = output.split('\n')
    combined_output = ''
    left_strip_len = 1000

    for i in split_output[:-1]:
        strip_len = 0
        i = i.replace('\n','')
        x = 0
        while x < len(i):
            if i[x] == ' ':
                strip_len += 1
                x += 1
            elif i.startswith('@normal', x):
                strip_len += len('@normal')
                x += len('@normal')
            else:
                break
        #systems.utils.debug_print(strip_len, left_strip_len)
        if strip_len < left_strip_len:
            left_strip_len = strip_len
            #systems.utils.debug_print(i[x-10:])

    for i in split_output:
        if (i).replace('@normal','').replace(' ','') != '':
            combined_output = combined_output + i[left_strip_len:] + '\n'
    ##############################################################################
    """

    def pad_lines_to_be_map_width(combined_output):
        lines = combined_output.split("\n")
        first_line_length = len(systems.utils.remove_color(lines[0]))
        # systems.utils.debug_print(first_line_length, f'"{(systems.utils.remove_color(lines[0]))}"')

        if first_line_length < MAP_WIDTH:
            padding_needed = MAP_WIDTH - first_line_length
            # Add one space per missing character to **each** line
            import math

            lines = [
                (f" " * math.ceil(padding_needed / 2))
                + line
                + (f" " * math.floor(padding_needed / 2))
                for line in lines
            ]
            # lines += str((math.ceil(padding_needed/2))) + ',.' + str((math.floor(padding_needed/2)))

        return "\n".join(lines)

    combined_output = t.get_table()  # pad_lines_to_be_map_width(t.get_table())

    if not return_gmcp:
        self.send_line("<Map Start>\n" + combined_output + "<Map End>")
    else:
        return combined_output

def command_scan(self, line):
    see = ""
    nearby_actors = {}
    nearby_rooms = self.get_nearby_rooms(view_range=1)
    if "0,0,0" in nearby_rooms:
        del nearby_rooms["0,0,0"]

    for r in nearby_rooms:
        nearby_actors[r] = self.room.world.rooms[nearby_rooms[r]].actors.values()
    if len(nearby_actors) >= 1:
        location_translations = {
            "x": {"-1": "west", "1": "east", "0": ""},
            "y": {"-1": "north", "1": "south", "0": ""},
            "z": {"-1": "down", "1": "up", "0": ""},
        }

        for a in nearby_actors:
            x, y, z = a.split(",")
            x = location_translations["x"][str(max(-1, min(1, int(x))))]
            y = location_translations["y"][str(max(-1, min(1, int(y))))]
            z = location_translations["z"][str(max(-1, min(1, int(z))))]

            EMPTY = ""
            if x == EMPTY and y == EMPTY and z == EMPTY:
                direction_name = f"What the fuck?"
            elif x == EMPTY and y != EMPTY and z != EMPTY:
                direction_name = f" {y} and {z}"
            elif x != EMPTY and y == EMPTY and z != EMPTY:
                direction_name = f" {x} and {z}"
            elif x != EMPTY and y != EMPTY and z == EMPTY:
                direction_name = f" {y}-{x}"
            elif x == EMPTY and y == EMPTY and z != EMPTY:
                direction_name = f" {z}"
            elif x != EMPTY and y == EMPTY and z == EMPTY:
                direction_name = f" {x}"
            elif x == EMPTY and y != EMPTY and z == EMPTY:
                direction_name = f" {y}"
            elif x != EMPTY and y != EMPTY and z != EMPTY:
                direction_name = f" {y}-{x} and {z}"

            for i in nearby_actors[a]:
                see = see + "" + i.pretty_name() + " is"
                if i.status == ActorStatusType.DEAD:
                    see = see + f" dead" + direction_name + " from here"
                elif i.status == ActorStatusType.FIGHTING:
                    see = see + f" fighting" + direction_name + " from here"
                else:
                    see = see + "" + direction_name + " from here"
                see = see + "\n"
    if see == "":
        self.send_line(f"{self.pretty_name(identifier = self)} scan your surroundings but see no one")
        return

    self.send_line(f"{self.pretty_name(identifier = self)} scan your surroundings and see: \n{see[:-1:]}")

'''
def get_packed_icons(self, status = None):
    see = []
    # XD icons

    icons = []
    for i in self.room.get_actors(players_first = True, status = status).values():
        if len(icons) >= 8:
            continue
        icon = i.get_icon(who_checks = self)
        if icon == "":
            continue
        icons.append(icon.split("\n"))

    widths =  [0] * len(icons)
    heights = [0] * len(icons)
    index = 0
    columns = len(icons)
    for elem in icons:
        for line in elem:
            elem_raw = systems.utils.remove_color(line)
            pattern = r'\[url(?:=[^\]]*)?\](.*?)\[/url\]'
            elem_raw = re.sub(pattern, r'\1', elem_raw)
            if widths[index] <= len(elem_raw):
                widths[index] = len(elem_raw)

            heights[index] += 1

        index += 1

    max_height = 0
    for i in icons:
        if len(i) >= max_height:
            max_height = len(i)

    for i in icons:
        while len(i) < max_height:
            i.insert(0,' ')

    # _npcs rat;_npcs spore;_npcs rat;_npcs skeleton_soldier;l
    # _npcs green_slime;_npcs skeleton_soldier;_npcs red_slime;_npcs blue_slime;_npcs rat;l

    def pack_counts(widths, heights, limit=82):
        _widths = []
        _heights = []
        current = []
        current2 = []
        total = 0

        for num in widths:
            if total + num > limit:
                _widths.append(current)
                current = []
                total = 0

            current.append(num)
            total += num


        if current:
            _widths.append(current)
        

        _widths = [len(w) for w in _widths]
        index = 0
        for w in _widths:
            #print(heights[index:index+w])
            _heights.append(max(heights[index:index+w]))
            index += w

        return _widths, _heights




    
    columns, heights = pack_counts(widths, heights)
    #print(columns, 'XD', heights)
    #print(widths, columns)
    start = 0
    for amount in range(start, start+len(columns)):
        height = heights[amount]
        amount = columns[amount]
        
        t = systems.utils.Table(amount,0)
        for row in range(max_height-height, max_height):
            for column in range(start, start+amount):
                try:
                    t.add_data(icons[column][row])
                except Exception as e:
                    t.add_data("ERR")
                

        start += amount
        see.append(t.get_table())
    
    padding_top = 1
    padding_bot = 1
    see = (['']*padding_top)+see+(['']*padding_bot)
    
    return see
'''

def get_packed_icons(self, status = None, force_art = False):
    # XD icons

    icons_players = []
    player_count = 0
    icons_enemies = []
    enemy_count = 0
    icons_items = []

    actors = self.room.get_actors(players_first = True, status = status).values()
    if status == None:
        simplified = len(actors)+len(self.room.inventory_manager.items) < 8
    else:
        simplified = len(actors) < 8
    if force_art:
        simplified = True

    for i in actors:
        if i.party_manager.get_is_friendly(who_to_check = self):
            if player_count > 10:
                player_count += 1
                continue
            icon = i.get_icon(who_checks = self)
            if not simplified or icon == "":
                icons_players.append([' ']+[i.prompt(actor_that_asked=self)]+[i.pretty_name(identifier = self, text_override = i.name.split()[0])])
            else:
                icons_players.append(icon.split("\n")+[i.prompt(actor_that_asked=self)]+[i.pretty_name(identifier = self, text_override = i.name.split()[0])])
            player_count += 1
        else:
            if enemy_count > 10:
                enemy_count += 1
                continue
            icon = i.get_icon(who_checks = self)
            if not simplified or icon == "":
                icons_enemies.append([' ']+[i.prompt(actor_that_asked=self)]+[i.pretty_name(identifier = self, text_override = i.name.split()[0])])
            else:
                icons_enemies.append(icon.split("\n")+[i.prompt(actor_that_asked=self)]+[i.pretty_name(identifier = self, text_override = i.name.split()[0])])
            enemy_count += 1
    

    if status == None:
        for i in self.room.inventory_manager.items.values():
            if i.invisible:
                continue
            if simplified and self.settings_manager.get_value(SETTINGS.VIEW_ASCII_ART):
                icons_enemies.append(i.get_icon(who_checks = self, center = False).split('\n')+[i.pretty_name(identifier = self)])
            else:
                icons_enemies.append([i.pretty_name(identifier = self)])

    #icons_players.insert(0,['']*7)
    if simplified and self.settings_manager.get_value(SETTINGS.VIEW_ASCII_ART):
        icons_enemies.insert(0,['']*10)
    #icons_items.insert(0,['']*10)

    def pack(icons, align_right = False):
        see = []

        widths =  [0] * len(icons)
        heights = [0] * len(icons)
        index = 0
        columns = len(icons)
        for elem in icons:
            for line in elem:
                elem_raw = systems.utils.remove_color(line)
                pattern = r'\[url(?:=[^\]]*)?\](.*?)\[/url\]'
                elem_raw = re.sub(pattern, r'\1', elem_raw)
                if widths[index] <= len(elem_raw):
                    widths[index] = len(elem_raw)

                heights[index] += 1

            index += 1

        max_height = 7
        for i in icons:
            if len(i) >= max_height:
                max_height = len(i)

        for i in icons:
            while len(i) < max_height:
                i.insert(0,' ')

        # _npcs rat;_npcs spore;_npcs rat;_npcs skeleton_soldier;l
        # _npcs green_slime;_npcs skeleton_soldier;_npcs red_slime;_npcs blue_slime;_npcs rat;l

        table_padding = 3


        def pack_counts(widths, heights, limit=82-8):
            _widths = []
            _heights = []
            current = []
            current2 = []
            total = 0

            for num in widths:
                if total + num > limit:
                    _widths.append(current)
                    current = []
                    total = 0

                current.append(num)
                total += num + table_padding


            if current:
                _widths.append(current)
            

            _widths = [len(w) for w in _widths]
            index = 0
            for w in _widths:
                h = max(heights[index:index+w])
                _heights.append(h)
                index += w

            return _widths, _heights



        
        columns, heights = pack_counts(widths, heights)
        # print(columns, 'XD', heights)
        #
        # [9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9] [5, 4] [9, 8]
        # [11] [7] [1]
        x = 0
        padding = []
        for i, h in enumerate(heights):
            if not align_right:
                padding.append(0)
                continue
            from configuration.constants.screen import SCREEN
            _padding = SCREEN.WIDTH - sum(widths[x:x+columns[i]]) - (table_padding*len(widths[x:x+columns[i]])+1)
            #print('summing',x,x+columns[i])
            x += columns[i]
            padding.append(_padding)

        if False:
            print(widths)
            print(heights)
            print(columns)
            print(padding)
            print('------')

        

        # SCREEN.WIDTH
        start = 0
        xxx = 0
        for amount in range(start, start+len(columns)):
            height = heights[amount]
            amount = columns[amount]
            
            t = systems.utils.Table(amount,table_padding)
            for row in range(max_height-height, max_height):
                #print(start)
                _padding = ' '*padding[xxx]
                for column in range(start, start+amount):
                    try:
                        t.add_data(_padding+icons[column][row])
                    except Exception as e:
                        t.add_data("ERR")
                    _padding = ''
            xxx += 1
            start += amount
            see.append(t.get_table())
            if force_art:
                break
            #break
        
        padding_top = 0
        padding_bot = 0
        see = (['']*padding_top)+see+(['']*padding_bot)
        
        return see
    
    see = []
    see += pack(icons_enemies, align_right = True)

    #if force_art:
    #    if enemy_count >= 8:
    #        see += [f'+ more...']
    see += pack(icons_players)
    #if force_art:
    #    if player_count >= 8:
    #        see += [f'+ more...']
    
    return see

def command_look(self, line, return_gmcp=False, short = False, force_art = False):
    def look_room(self, room_id, short = False):
        room = self.factory.world.rooms[room_id]

        def draw_name():
            see = []
            if room_id == self.room.id:
                see.append(f"{self.pretty_name(identifier = self)} are in {room.pretty_name()}")
            else:
                see.append(f"{self.pretty_name(identifier = self)} look at {room.pretty_name(identifier = self)}")
            return see

        def draw_description():
            see = []
            see.append(f"{Color.DESCRIPTION}{room.get_description(short = short)}{Color.NORMAL}")
            return see

        def draw_exits():
            see = []
            exits = self.protocol.factory.world.rooms[room.id].get_active_exits(self)
            exit_count = 0
            see_exits = []
            for _exit in exits:
                if _exit.secret:
                    continue
                _exit_dir = _exit.pretty_direction()
                _exit_one_way = _exit.is_one_way_exit()
                _exit_blocked = _exit.blocked and self.room.is_enemy_present()
                _exit_item_required = _exit.item_required
                see_exits.append(f'{_exit_dir}, ')
                exit_count += 1
            if exit_count == 0:
                see.append('EXITS: You do not see a way out')
            else:
                see.append("EXITS: [" + ''.join(see_exits)[:-2] +']')
            return see
            

        def draw_ascii_art():
            see = []

            actors = self.room.get_actors(players_first = True, status = self.status).values()
            if self.status == None:
                simplified = len(actors)+len(self.room.inventory_manager.items) <= 8
            else:
                simplified = len(actors) <= 8

            if force_art:
                simplified = True

            if not self.settings_manager.get_value(SETTINGS.VIEW_ASCII_ART) or not simplified:
                for i in room.get_actors(players_first = True).values():
                    _ = "" + i.pretty_name(identifier = self) + " is here"
                    if i.status == ActorStatusType.DEAD:
                        _ = _ + f" and is dead"
                    if i.status == ActorStatusType.FIGHTING:
                        _ = _ + f" and is fighting"
                    if i == self:
                        _ = _.replace('is','are')
                    see.append(_)
            else: 
                see.append('\n'.join(self.get_packed_icons(force_art = force_art)))

            if not self.settings_manager.get_value(SETTINGS.VIEW_ASCII_ART):
                if not room.inventory_manager.is_empty():
                    see_items = []
                    for i in room.inventory_manager.items.values():
                        if i.invisible:
                            continue

                        see_items.append(f"{i.pretty_name(identifier = self)} is here")

                    if see_items != []:
                        see.append('\n'.join(see_items))
            return see
            
                
        def draw_floor():
            see = []
            if self.settings_manager.get_value(SETTINGS.VIEW_ASCII_ART):
                from configuration.constants.textures import FLOOR
                floor = getattr(FLOOR, self.room.get_floor_id(), FLOOR.DEFAULT)
                see.append(floor)
            return see

        
        
        

        codes = {
            'a': draw_name,
            'b': draw_description,
            'c': draw_exits,
            'd': draw_floor,
            'e': draw_ascii_art,
        }
        code = 'decab'
        _lists = []
        for c in code:
            _lists += codes[c]()
        see = '\n'.join(_lists)
        

        if not return_gmcp:
            self.send_line(see)
        else:
            return see
        # self.send_line(see)

    def look_actor(actor):
        sheet = actor.get_character_sheet(identifier = self)
        self.send_line(f"{self.pretty_name(identifier = self)} are looking at {sheet}")
        return

    def look_item(identifier, item):
        output = item.identify(identifier=identifier)
        identifier.send_line(f"{identifier.pretty_name(identifier = self)} look at " + output)
        return

    if self.room == None:
        return

    if line == "":
        see = look_room(self, self.room.id, short = short)
        return see

    list_of_actors = [actor.name for actor in self.room.get_actors(players_first = True).values()]
    list_of_directions = []  # [_exit.direction for _exit in self.room.exits.values()]
    # list_of_items =        [item.name for item in self.inventory_manager.items.values()] + [item.name for item in self.room.inventory_manager.items.values()]
    list_of_items = [item.name for item in self.room.inventory_manager.items.values()]
    whole_list = list_of_items + list_of_directions + list_of_actors

    look_at = systems.utils.match_word(line, whole_list)
    # print(line,look_at,whole_list)
    # self.send_line(look_at)

    
    
    # this is here for "look [id of entity]"
    #if look_at not in list_of_actors and look_at not in list_of_items:
    thing = self.get_actor(line)
    if thing != None:
        look_actor(thing)
        return
    
    thing = self.get_item(line, search_mode="self_and_room")
    if thing != None:
        look_item(self, thing[0])
        return

    self.send_line('Look at what?')
        
    '''
    if look_at in list_of_actors:
        actor = self.get_actor(line)
        if actor == None:
            self.send_line('Look at?')
            return
        look_actor(actor)

    if look_at in list_of_items:
        item = self.get_item(line, search_mode="room")
        if item == None:
            self.send_line('Look at?')
            return
        look_item(self, item[0])
    '''
        
from collections import deque

def get_nearby_rooms(
    self,
    view_range=1,
    ignore_if_secret=True,
    ignore_if_doorway=True,
    ignore_if_blocked=False,
    ignore_if_item_required=False,
    ignore_z_change=False,
):

    _locals = {k: v for k, v in locals().items() if k != 'self'}
    _checksum = dict_checksum(_locals)
    if _checksum in self.room.cached_get_nearby_rooms:
        return self.room.cached_get_nearby_rooms[_checksum]
    
    offsets = {
        "north":    (0, -1, 0),
        "west":     (-1, 0, 0),
        "south":    (0, 1, 0),
        "east":     (1, 0, 0),
        "up":        (0, 0, 1),
        "down":     (0, 0, -1),
    }

    world = self.protocol.factory.world
    start_id = self.room.id

    found = {}
    visited = {start_id}

    queue = deque([
        (start_id, (0, 0, 0), 0)
    ])

    while queue:
        room_id, pos, depth = queue.popleft()

        if ignore_z_change and pos[2] != 0:
            continue

        found[pos] = room_id

        if depth >= view_range:
            continue

        room = world.rooms[room_id]

        for _exit in room.get_active_exits(self):

            if _exit.direction not in offsets:
                continue
            if ignore_if_blocked and _exit.blocked:
                continue
            if ignore_if_secret and _exit.secret:
                continue
            if ignore_if_doorway and room.doorway:
                continue
            if ignore_if_item_required and _exit.item_required is not None:
                continue

            if _exit.to_room_id in visited:
                continue

            dx, dy, dz = offsets[_exit.direction]

            new_pos = (
                pos[0] + dx,
                pos[1] + dy,
                pos[2] + dz
            )

            if max(abs(new_pos[0]), abs(new_pos[1]), abs(new_pos[2])) > view_range:
                continue

            visited.add(_exit.to_room_id)

            queue.append((
                _exit.to_room_id,
                new_pos,
                depth + 1
            ))

    self.room.cached_get_nearby_rooms[_checksum] = found
    return found
'''
def get_nearby_rooms2(self, view_range=1, 
        ignore_if_secret = True,
        ignore_if_doorway = True,
        ignore_if_blocked = False,
        ignore_if_item_required = False
    ):
    split = ","
    offsets = {
        "north": [0, -1, 0],
        "west": [-1, 0, 0],
        "south": [0, 1, 0],
        "east": [1, 0, 0],
        "up": [0, 0, 1],
        "down": [0, 0, -1],
    }
    room_id = self.room.id
    VIEW_RANGE = view_range
    START_LOC = f"{0}{split}{0}{split}{0}"
    start_room = self.protocol.factory.world.rooms[room_id]
    grid = {}
    grid[START_LOC] = room_id

    for _exit in start_room.get_active_exits(self):
        if _exit.direction not in offsets:
            continue
        if ignore_if_blocked:
            if _exit.blocked:
                continue
        if ignore_if_secret:
            if _exit.secret:
                continue
        if ignore_if_item_required:
            if _exit.item_required != None:
                continue
        if _exit.to_room_id in grid.values():
            continue

        x = 0
        y = 0
        z = 0
        x += offsets[_exit.direction][0]  # + VIEW_RANGE
        y += offsets[_exit.direction][1]  # + VIEW_RANGE
        z += offsets[_exit.direction][2]

        _loc = f"{x}{split}{y}{split}{z}"

        if _loc not in grid:
            grid[_loc] = _exit.to_room_id

    _grid = {}
    for r in grid:
        _grid[r] = grid[r]

    for r in range(0, VIEW_RANGE * 1):
        for room_loc in _grid:
            room = self.protocol.factory.world.rooms[grid[room_loc]]

            
            _x = int(room_loc.split(f"{split}")[0])
            _y = int(room_loc.split(f"{split}")[1])
            _z = int(room_loc.split(f"{split}")[2])

            for _exit in room.get_active_exits(self):
                if _exit.direction not in offsets:
                    continue
                if ignore_if_blocked:
                    if _exit.blocked:
                        continue
                if ignore_if_doorway:
                    if room.doorway:
                        continue
                if ignore_if_secret:
                    if _exit.secret:
                        continue
                if ignore_if_item_required:
                    if _exit.item_required != None:
                        continue

                x = _x + offsets[_exit.direction][0]
                y = _y + offsets[_exit.direction][1]
                z = _z + offsets[_exit.direction][2]

                # basically, viewrange of 1 will do this
                #
                #         X
                #        XXX
                #       XXXXX
                #        XXX
                #         X
                #
                # so uh dont do that

                if abs(x) > VIEW_RANGE or abs(y) > VIEW_RANGE or abs(y) > VIEW_RANGE:
                    continue

                _loc = f"{x}{split}{y}{split}{z}"

                if _exit.to_room_id in grid.values():
                    continue

                if _loc not in grid:
                    grid[_loc] = _exit.to_room_id

        _grid = {}
        for r in grid:
            _grid[r] = grid[r]

    for r in _grid:
        room = self.room.world.rooms[_grid[r]]
        _grid[r] = room.id

    return _grid
'''

def new_room_look(self):
    self.protocol.send_gmcp(
            'this can say anything', 'GODOT_CLIENT_OUTPUT_SPLIT_ADD_PADDING'
        )
    if self.settings_manager.get_value(SETTINGS.VIEW_ROOM):

        # this is only used for the godot client
        # what this does is it tells the output to "split"
        

        self.command_look("", short = self.settings_manager.get_value(SETTINGS.SHORT_ROOM_DESCRIPTIONS), force_art = True)
    if self.settings_manager.get_value(SETTINGS.VIEW_MAP):
        self.command_map("")
    if self.protocol.enabled_gmcp:
        self.update_checker.map_tick()
