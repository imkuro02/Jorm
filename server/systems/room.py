# from actors.enemy import create_enemy
import copy
import os
import random
import time

# from items import Item
import uuid

import systems.utils
from actors.npcs import create_npc
from combat.manager import Combat
from configuration.config import (
    ENEMIES,
    ITEMS,
    NPCS,
    WORLD,
)

from configuration.constants.audio import Audio
from configuration.constants.message_type import MessageType
from configuration.constants.faction_type import FactionType
from custom import loader as custom_loader
from items.manager import load_item
from systems.inventory import InventoryManager
from systems.utils import REFTRACKER, unload
from systems.triggers import TriggerManager
from configuration.constants.tickrate import TICKRATE

# one minute is 600 ticks
RESPAWN_TIME_MOBS =     TICKRATE * 60 * 1
DESPAWN_TIME_ITEMS =    TICKRATE * 60

class Spawner:
    def __init__(self, room):
        self.room = room
        self.room_dict = self.get_room_dict()

        # self.spawn_points_items = {}
        # self.spawn_points_npcs = {}

        # for i in range(0,len(self.room_dict['items'])):
        #    self.spawn_points_items[i] = None
        # for i in range(0,len(self.room_dict['npcs'])):
        #    self.spawn_points_npcs[i] = None

        self.spawn_points = {}
        for i in range(0, len(self.room_dict["spawner"])):
            self.spawn_points[i] = None

        # systems.utils.debug_print(self.spawn_points_items)
        self.respawn_all()
        REFTRACKER.add_ref(self)

        self.last_respawn = 0

    def get_room_dict(self):
        room_id = self.room.id
        if room_id not in WORLD["world"]:
            # remove the username affix on instanced rooms
            room_id = room_id.split("#")[0]

        room = WORLD["world"][room_id]
        return room

    def respawn_all(self, forced=True):
        for i in self.spawn_points:
            s = self.spawn_points[i]

            if s == None:
                continue

            
            if (systems.utils.get_object_parent(s) == 'Item'
            and s not in self.room.inventory_manager.items.values()):
                self.spawn_points[i] = None
                #s.unload()

            if (systems.utils.get_object_parent(s) == 'Actor'
            and s.name == None):
                self.spawn_points[i] = None
                #s.unload()

            
            #if (s not in self.room.actors.values()
            #and s not in self.room.inventory_manager.items.values()):
            #    self.spawn_points[i] = None

            

        if "spawner" in self.room_dict:
            for i, _list in enumerate(self.room_dict["spawner"]):

                _selected = random.choice(_list)
                #if self.room.id == 'overworld/ddc67c0f-17be-47ca-9c01-ab323b9a0725':
                #    print(i,_list)

                if self.spawn_points[i] != None:
                    continue

                if _selected in ITEMS:
                    item = load_item(_selected)
                    self.spawn_points[i] = item
                    added = self.room.inventory_manager.add_item(item)
                    for ac in self.room.actors.values():
                        br = f"{item.name} appears"
                        ac.simple_broadcast(br,br)
                        break

                if self.spawn_points[i] != None:
                    continue

                npc = create_npc(self.room, _selected)
                if npc != None:
                    self.spawn_points[i] = npc
                    npc.simple_broadcast("", f"{npc.name} has arrived")



    def tick(self):
        try:
            if self.room.is_player_present() != False:
                return

            #_room_index = list(self.room.world.rooms.values()).index(self.room)
            _room_index = self.room.room_index
            _ticks = self.room.world.factory.ticks_passed
            
            if (_ticks + _room_index) % RESPAWN_TIME_MOBS == 0 or self.room.last_active_tick_timestamp <= self.room.world.factory.ticks_passed - RESPAWN_TIME_MOBS:
                if (self.room.last_active_tick_timestamp <= self.room.world.factory.ticks_passed - RESPAWN_TIME_MOBS):
                    print('forced respawn in room', self.room.id)

                self.room.world.factory.respawned_all = False
                if _room_index == 0:
                    systems.utils.debug_print(
                        'Started respawning at room index 0'
                    )


                if _room_index == len(list(self.room.world.rooms.values()))-1:
                    systems.utils.debug_print(
                        'Started respawning at room index -1'
                    )
                
                self.respawn_all()
            
        except Exception as e:
            systems.utils.debug_print(e)

class Exit:
    def __init__(
        self,
        room,
        direction,
        to_room_id,
        blocked=False,
        secret=False,
        item_required=None,
        item_required_consume=False,
        active_time_of_day=None,
        active_quest_state=None,
        delay_text = None,
    ):
        self.room = room
        self.direction = direction
        self.to_room_id = to_room_id
        self.blocked = blocked
        self.secret = secret
        self.item_required = item_required
        self.item_required_consume = item_required_consume
        self.active_time_of_day = active_time_of_day
        self.active_quest_state = active_quest_state
        self.delay_text = delay_text

    def is_one_way_exit(self):
        can_return = False
        for new_room_exit in self.get_room_obj().exits:
            if new_room_exit.to_room_id == self.room.get_real_id():
                can_return = True
        # return true if one_way, return false otherwsie
        return not can_return

    def is_active(self, player):
        if self.active_quest_state == None:
            return True

        quests = self.active_quest_state.split(',')
        for quest in quests:
            _quest, _state = quest.split('=')
            if player.quest_manager.check_quest_state(_quest) != _state:
                return False

        return True

        if self.active_time_of_day == None:
            return True
        if self.active_time_of_day not in self.room.world.game_time.TIME_OF_DAY:
            systems.utils.debug_print(
                self.active_time_of_day, f"not in TIME OF DAY, object: {self.__dict__}"
            )
        return self.room.world.game_time.TIME_OF_DAY[self.active_time_of_day]

    # def get_room_name(self):
    #    if self.to_room_id not in WORLD['world']:
    #        return '-no name-'

    def get_room_obj(self):
        if self.to_room_id not in self.room.world.rooms:
            return None
        return self.room.world.rooms[self.to_room_id]

    def pretty_direction(self):
        direction_name = self.direction.capitalize()
        direction_room_name = self.room.world.rooms[self.to_room_id].pretty_name()
        dir_name_and_room = (
            direction_name  # f'"{direction_name}" to {direction_room_name}'
        )

        if self.blocked:
            e = self.room.is_enemy_present()
            if e != False:
                return f"{dir_name_and_room} is blocked by {e.name}"
                return f"{dir_name_and_room} is blocked by {e.pretty_name()}"

        if self.item_required:
            if self.item_required_consume:
                return f'{dir_name_and_room} requires one "{ITEMS[self.item_required]["name"]}"'
            else:
                return f'{dir_name_and_room} requires "{ITEMS[self.item_required]["name"]}"'

        if self.is_one_way_exit():
            return f'{dir_name_and_room} has no return'
        return f"{dir_name_and_room}"


class Room:
    def __init__(
        self,
        world,
        _id,
        name,
        description,
        from_file,
        exits,
        can_be_recall_site,
        doorway,
        instanced,
        no_spawner=False,
    ):
        self.room_index = 0
        self.room = self # this is such utter shit what the fuck
        # this needs to be here to items can check for actors
        # in rooms even if the room itself is item owner

        self.combat_manager_class = Combat  # some rooms might have a custom one
        self.inventory_manager_class = InventoryManager


        self.world = world
        self.id = _id  # id of the room
        self.name = name  # display name
        self.description = description  # display desc
        self.from_file = from_file  # which file loaded this room
        self.exits = []  # exits in this room
        self.tick_when_loaded = self.world.factory.ticks_passed
        for _exit in exits:
            # systems.utils.debug_print(_exit)
            if type(_exit).__name__ == "Exit":
                _exit_dict = {
                    "direction": _exit.direction,
                    "to_room_id": _exit.to_room_id,
                    "blocked": _exit.blocked,
                    "secret": _exit.secret,
                    "delay_text": _exit.delay_text,
                    "item_required": _exit.item_required,
                    "item_required_consume": _exit.item_required_consume,
                    "active_time_of_day": _exit.active_time_of_day,
                    "active_quest_state": _exit.active_quest_state,
                }
            else:
                _exit_dict = {
                    "direction": _exit["direction"],
                    "to_room_id": _exit["to_room_id"],
                    "blocked": _exit["blocked"],
                    "secret": _exit["secret"],
                    "delay_text": _exit["delay_text"],
                    "item_required": _exit["item_required"],
                    "item_required_consume": _exit["item_required_consume"],
                    "active_time_of_day": _exit["active_time_of_day"],
                    "active_quest_state": _exit["active_quest_state"],
                }

            self.exits.append(
                Exit(
                    room=self,
                    direction=_exit_dict["direction"],
                    to_room_id=_exit_dict["to_room_id"],
                    blocked=_exit_dict["blocked"],
                    secret=_exit_dict["secret"],
                    delay_text=_exit_dict["delay_text"],
                    item_required=_exit_dict["item_required"],
                    item_required_consume=_exit_dict["item_required_consume"],
                    active_time_of_day=_exit_dict["active_time_of_day"],
                    active_quest_state=_exit_dict["active_quest_state"],
                )
            )

        self.can_be_recall_site = (
            can_be_recall_site  # whether you can rest now / rest set
        )
        self.instanced = instanced  # is this room a private instance?
        self.doorway = doorway  # whether this room is a doorway, can you see thru it?
        self.inventory_manager = self.inventory_manager_class(self, limit=50)
        self.inventory_manager.can_pick_up_anything = True
        self.combat = None  # placeholder for combat

        self.actors = {}  # actors in room dict

        self.trigger_manager = TriggerManager(self)

        self.spawner = None
        if not no_spawner:
            self.spawner = Spawner(self)  # spawner


        self.cached_get_nearby_rooms = {}
        self.last_active_tick_timestamp = 0

        REFTRACKER.add_ref(self)

    def was_inactive_n_ticks_ago(self, ticks_ago):
        return self.world.factory.ticks_passed >= (self.last_active_tick_timestamp + ticks_ago)

    def get_wall_data(self):
        wall_data = WORLD["world"][self.get_real_id()]["wall_data"].split(":")
        # wall_data_col =  wall_data[0]
        # wall_data_char = wall_data[1]
        # wall_data_prio = wall_data[2]
        return wall_data

    def get_floor_id(self):
        return WORLD["world"][self.get_real_id()]["floor_id"]


    def get_real_id(self):
        # systems.utils.debug_print(self.id)
        if "#" in self.id:
            # systems.utils.debug_print(self.id.split('#')[0])
            return self.id.split("#")[0]
        return self.id

    def get_active_exits(self, player):
        active_exits = []
        for i in self.exits:
            if i.is_active(player):
                active_exits.append(i)
        return active_exits

    def pretty_name(self, *args, **kwargs):
        col = "@yellow"
        if self.is_an_instance():
            col = "@bad"
        if self.can_be_recall_site:
            col = "@good"

        return col + self.name + "@back"

    def is_an_instance(self):
        if "#" in self.id:
            return True
        return False

    def is_enemy_present(self):
        for i in self.actors.values():
            if i.party_manager.get_faction_id() == FactionType.ENEMY:
                return i
        return False

    def is_player_present(self):
        for i in self.actors.values():
            if type(i).__name__ == "Player":
                return i
        return False

    def get_actors(self, reverse = False, players_first = False, status = None):
        mydict = self.actors.copy()

        if players_first:
            mydict = dict(sorted(
            mydict.items(),
            key=lambda item: 
                type(item[1]).__name__ != 'Player'
        ))

        to_del = []
        for i in mydict:
            if status == None: 
                continue
            if mydict[i].status != status:
                to_del.append(i)
        for i in to_del:
            del mydict[i]

        if not reverse:
            return mydict

        _dic = {}
        for i in reversed(mydict):
            _dic[i] = mydict[i]

        return _dic


    def get_description(self, short = False):
        desc = self.description
        if short:
            desc = ''

        for i in self.inventory_manager.items.values():
            if i.description_room != None:
                desc = desc + f" {i.description_room}."

        if desc != '':
            desc = desc + '\n'
        else:
            desc = 'Nothing stands out.'

        return desc.strip()

    def tick(self):
        if (not self.is_an_instance()
        and self.spawner != None):
            self.spawner.tick()
        
        for e in self.actors.copy().values():
            e.tick()

        for i in self.inventory_manager.items.values():
            i.tick()

        # remove items that have been on the ground for too long
        if self.world.factory.ticks_passed % DESPAWN_TIME_ITEMS == 0:
            items_to_remove = []
            for i in self.inventory_manager.items.values():

                # dont despawn if spawner controlled item
                if (self.spawner != None
                and i in self.spawner.spawn_points.values()):
                    continue

                if i.time_dropped_on_ground == None:
                    items_to_remove.append(i)
                else:
                    if i.time_dropped_on_ground + DESPAWN_TIME_ITEMS <= (self.world.factory.ticks_passed):
                        items_to_remove.append(i)

            for i in items_to_remove:
                self.inventory_manager.remove_item(i)

        if self.combat != None:
            self.combat.tick()

        # set last active timestamp
        self.last_active_tick_timestamp = self.world.factory.ticks_passed

    def join_combat(self, participant):
        if self.combat == None:
            participants = {}
            npcs_here = False
            players_here = False
            for i in self.actors.values():
                # systems.utils.debug_print(i)
                if i == participant:
                    participants[i.id] = i
                    players_here = True

                    ### PARTY CODE - invite entire party to the fight
                    if participant.party_manager.party != None:
                        for par in (
                            participant.party_manager.party.participants.values()
                        ):
                            if par == participant:
                                continue
                            if par.room != self:
                                continue
                            participants[par.id] = par
                            players_here = True
                    ### PARTY CODE

                # participants[i.id] = i
                #if type(i).__name__ != "Player":
                #    if i.dont_join_fights:
                #        continue
                #    participants[i.id] = i
                #if i.party_manager.get_faction_id() == FactionType.ENEMY and i.party_manager.get_faction_id() == FactionType.ENEMY:
                #    if i.dont_join_fights:
                #        continue
                #    participants[i.id] = i
                if i.party_manager.get_faction_id() != FactionType.PLAYER and i.party_manager.get_faction_id() != FactionType.PLAYER:
                    if i.dont_join_fights:
                        continue
                    participants[i.id] = i

            # if players_here and npcs_here:
            self.combat = self.combat_manager_class(self, participants)

            #participant.join_combat()
            self.combat.initiative()

        else:
            self.combat.add_participant(participant)

    def new_combat(self):
        if self.combat != None:
            return "There is already a fight here!"

        participants = {}
        npcs_here = False
        players_here = False
        for i in self.actors.values():
            # systems.utils.debug_print(i)
            if type(i).__name__ == "Player":
                participants[i.id] = i
                players_here = True
            if type(i).__name__ == "Enemy":
                participants[i.id] = i
                npcs_here = True
            if type(i).__name__ == "Npc":
                participants[i.id] = i
                npcs_here = True

        if players_here and npcs_here:
            self.combat = self.combat_manager_class(self, participants)

    def move_actor(self, actor, silent=False, dont_unload_instanced=False):
        actor.room_previous = actor.room.get_real_id()
        self.remove_actor(actor)
        
        if not silent and actor.room != self:
            actor.pretty_broadcast(
                None,
                f"{actor.id}# leaves",
                send_to="room_different_actor_to_follow",
                sound=Audio.walk(),
                list_pretty_name_objects = [actor],
                msg_type = [MessageType.MOVEMENT]
            )

        actor.room = self
        self.actors[actor.id] = actor


        if not self.instanced:
            if not dont_unload_instanced and not self.is_an_instance():
                if type(actor).__name__ == "Player":
                    for i in actor.instanced_rooms:
                        if i in actor.room.world.rooms:
                            actor.send_line(
                                f"instanced room: {i} deleted", msg_type=[MessageType.DEBUG]
                            )
                            self.world.rooms_to_unload.append(i)

                    actor.instanced_rooms = []
        else:
            if type(actor).__name__ == "Player":

                instanced_room_id = self.id + "#" + actor.party_manager.get_party_id()

                if instanced_room_id not in self.world.rooms:
                    self.world.rooms[instanced_room_id] = Room(
                        self.world,
                        instanced_room_id,
                        self.name,
                        self.description,
                        self.from_file,
                        self.exits,
                        self.can_be_recall_site,
                        self.doorway,
                        instanced=False,
                    )
                    if type(actor).__name__ == "Player":
                        actor.instanced_rooms.append(instanced_room_id)
                instanced_room = self.world.rooms[instanced_room_id]
                instanced_room.actors[actor.id] = actor
                del self.actors[actor.id]
                instanced_room = self.world.rooms[instanced_room_id]
                actor.room = instanced_room

        if not silent:
            actor.pretty_broadcast(
                None,
                f"{actor.id}# arrives",
                send_to="room_different_actor_to_follow",
                sound=Audio.walk(),
                list_pretty_name_objects = [actor],
                msg_type = [MessageType.MOVEMENT]
            )

    def delayed_move_actor_after(self, actor):
        for i in self.room.actors.values():
            i.talk_to(actor, start = 'intro')
            actor.talk_to(i, start = 'intro')

        for i in self.room.inventory_manager.items.values():
            from scripts.greet_message import greet_message
            greet_message(i, message = i.ambience, sound = i.ambience_sfx, send_to=[actor])
        return True

    def move_actor_after(self, actor):
        self.delayed_move_actor_after(actor)
        return True
        
        self.world.factory.delayed_functions.add_delayed_function(
            caller = actor, tag = 'movement', delay = TICKRATE*1,
            func=lambda: self.delayed_move_actor_after(actor)
        )
        return True

    """
    def move_actor(self, actor, silent=False, dont_unload_instanced=False):
        actor.room_previous = actor.room.get_real_id()
        self.remove_actor(actor)

        if not silent and actor.room != self:
            if actor.party_manager.party == None:
                actor.pretty_broadcast(
                    "",
                    f"{actor.id} leaves",
                    send_to="room",
                    sound=Audio.walk(),
                    list_pretty_name_objects = [actor]
                )
            else:
                actor.pretty_broadcast(
                    "",
                    f"{actor.id} and their party leaves",
                    send_to="room",
                    sound=Audio.walk(),
                    list_pretty_name_objects = [actor]
                )

        actor.room = self
        self.actors[actor.id] = actor

        if not self.instanced:
            if not dont_unload_instanced and not self.is_an_instance():
                if type(actor).__name__ == "Player":
                    for i in actor.instanced_rooms:
                        if i in actor.room.world.rooms:
                            actor.send_line(
                                f"instanced room: {i} deleted", msg_type=[MessageType.DEBUG]
                            )
                            self.world.rooms_to_unload.append(i)

                    actor.instanced_rooms = []
        else:
            if type(actor).__name__ == "Player":

                instanced_room_id = self.id + "#" + actor.party_manager.get_party_id()

                if instanced_room_id not in self.world.rooms:
                    self.world.rooms[instanced_room_id] = Room(
                        self.world,
                        instanced_room_id,
                        self.name,
                        self.description,
                        self.from_file,
                        self.exits,
                        self.can_be_recall_site,
                        self.doorway,
                        instanced=False,
                    )
                    if type(actor).__name__ == "Player":
                        actor.instanced_rooms.append(instanced_room_id)
                instanced_room = self.world.rooms[instanced_room_id]
                instanced_room.actors[actor.id] = actor
                del self.actors[actor.id]
                instanced_room = self.world.rooms[instanced_room_id]
                actor.room = instanced_room

        if not silent:
            if actor.party_manager.party == None:
                actor.pretty_broadcast(
                    "",
                    f"{actor.id} arrives",
                    send_to="room",
                    sound=Audio.walk(),
                    list_pretty_name_objects = [actor]
                )
            else:
                actor.pretty_broadcast(
                    "",
                    f"{actor.id} and their party arrives",
                    send_to="room",
                    sound=Audio.walk(),
                    list_pretty_name_objects = [actor]
                )
    """
    def remove_actor(self, actor):
        if actor.room == None:
            return
        if actor.id not in actor.room.actors:
            return
        if actor.room.combat != None:
            if actor in actor.room.combat.participants.values():
                del actor.room.combat.participants[actor.id]
        del actor.room.actors[actor.id]