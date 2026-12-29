import copy
import random

import actors.ai
import systems.utils
from actors.actor import Actor
from configuration.config import ENEMIES, ITEMS, NPCS
from configuration.constants.actor_status_type import ActorStatusType
from configuration.constants.stat_type import StatType
from configuration.constants.message_type import MessageType
from custom import loader as custom_loader

# from custom import loader as custom_loader
from items.manager import load_item
from items.misc import Item
from systems.dialog import Dialog
from systems.quest import OBJECTIVE_TYPES, ObjectiveCountProposal
from systems.utils import unload
from actors.player_only_functions.settings import SETTINGS

CACHED = {}

import re
def parse_npc_id(npc_id):
    if '+' not in npc_id:
        return npc_id, []
    name, rest = npc_id.split("+", 1)

    properties = dict(
        re.findall(r'(\w+)=\[(.*?)\]', rest)
    )

    properties = {
        key: value.split("+")
        for key, value in properties.items()
    }

    return name, properties


# creating a custom npc
# _npcs rat+class=[CustomCow]:Attis The WereRatCow
def create_npc(room, npc_id, spawn_for_lore=False):
    loc = {}
    loc['npc_id'] = npc_id
    loc['room'] = room    

    loc['npc_id'], loc['npc_properties'] = parse_npc_id(loc['npc_id'])
    if loc['npc_id'] not in ENEMIES:
        return None
        
    # room = room
    # room_id = room.id
    loc['name'] =                   None
    loc['desc'] =                   None
    loc['stats'] =                  None
    loc['loot'] =                   None
    loc['skills'] =                 None
    loc['tree'] =                   None
    loc['ai'] =                     None
    loc['can_start_fights'] =       False
    loc['dont_join_fights'] =       False
    loc['on_death_skills_use'] =    None
    loc['on_start_skills_use'] =    None
    loc['can_drop_corpse'] =        True


    if loc['npc_id'] in ENEMIES:
        loc['name'] =                   systems.utils.generate_name() + " The " + ENEMIES[loc['npc_id']]["name"]
        loc['desc'] =                   ENEMIES[loc['npc_id']]["description"]
        loc['stats'] =                  ENEMIES[loc['npc_id']]["stats"]
        loc['_loot'] =                  ENEMIES[loc['npc_id']]["loot"]
        loc['skills'] =                 ENEMIES[loc['npc_id']]["skills"]
        loc['ai'] =                     ENEMIES[loc['npc_id']]["ai"]
        loc['can_start_fights'] =       ENEMIES[loc['npc_id']]["can_start_fights"]
        loc['dont_join_fights'] =       ENEMIES[loc['npc_id']]["dont_join_fights"]
        loc['on_death_skills_use'] =    ENEMIES[loc['npc_id']]["on_death_skills_use"]
        loc['on_start_skills_use'] =    ENEMIES[loc['npc_id']]["on_start_skills_use"]
        loc['loot'] =                   loc['_loot']
        loc['can_drop_corpse'] =        ENEMIES[loc['npc_id']]["drop_corpse"]

    '''
    _locals = {k: v for k, v in locals().items() if k != 'self'}
    _locals = {k: v for k, v in _locals.items() if k != 'room'}
    _locals = {k: v for k, v in _locals.items() if k != 'name'}

    global CACHED
    _checksum = dict_checksum(_locals)
    if _checksum in CACHED:
            return CACHED
    '''


    # _npcs rat+name=[fAT]+npc_id=[green_slime]

    for prop in loc['npc_properties']:
        if prop in loc['npc_properties']:
            loc[prop] = loc['npc_properties'][prop][0]
            
    if loc['tree'] != None:
        if loc['tree'] in NPCS:
            loc['tree'] = copy.deepcopy(NPCS[loc['tree']]["tree"])

    if loc['tree'] == None:
        if loc['npc_id'] in NPCS:
            loc['tree'] = copy.deepcopy(NPCS[loc['npc_id']]["tree"])

    npc_class = Npc
    _npc_classes = custom_loader.load_custom_object(npc_class())
    if loc['npc_id'] in ENEMIES:
        for i in _npc_classes:
            if ENEMIES[loc['npc_id']]["class"] == i.__name__:
                npc_class = i
                break
        for i in _npc_classes:
            if 'npc_class' not in loc:
                break
            if loc['npc_class'] == i.__name__:
                npc_class = i
                break


    my_npc = npc_class(
        npc_id =                loc['npc_id'],
        ai =                    loc['ai'],
        name =                  loc['name'],
        description =           loc['desc'],
        room =                  loc['room'], 
        stats =                 loc['stats'],
        loot =                  loc['loot'],
        skills =                loc['skills'],
        dialog_tree =           loc['tree'],
        can_start_fights =      loc['can_start_fights'],
        dont_join_fights =      loc['dont_join_fights'],
        on_death_skills_use =   loc['on_death_skills_use'],
        on_start_skills_use =   loc['on_start_skills_use'],
        can_drop_corpse =       loc['can_drop_corpse'],
        npc_properties =        loc['npc_properties'],

    )


    return my_npc


class Npc(Actor):
    def __init__(
        self,
        npc_id=None,
        ai=None,
        name=None,
        description=None,
        room=None,
        stats=None,
        loot=None,
        skills=None,
        dialog_tree=None,
        can_start_fights=False,
        dont_join_fights=True,
        on_death_skills_use=None,
        on_start_skills_use=None,
        can_drop_corpse = False,
        npc_properties = None,

    ):
        super().__init__(
            name=name,
            ai=ai,
            description=description,
            room=room,
        )

        self.can_drop_corpse = can_drop_corpse
        self.npc_properties = npc_properties
        if self.npc_properties == None:
            self.npc_properties = {}

        self.on_death_skills_use = on_death_skills_use
        self.on_start_skills_use = on_start_skills_use

        # this script is responsible for setting the dialog tree aswell as appending append_to
        # probably should be moved sometime into dialog.py
        self.dialog_tree = dialog_tree
        if self.dialog_tree != None:
            for d in self.dialog_tree:
                if "append_to" in self.dialog_tree[d]:
                    location = self.dialog_tree[d]["append_to"]
                    if "dialog" in self.dialog_tree[d]:
                        if "dialog" not in self.dialog_tree[location]:
                            self.dialog_tree[location]["dialog"] = []
                        for i in self.dialog_tree[d]["dialog"]:
                            self.dialog_tree[location]["dialog"].append(i)

                    if "options" in self.dialog_tree[d]:
                        if "options" not in self.dialog_tree[location]:
                            self.dialog_tree[location]["options"] = []
                        for i in self.dialog_tree[d]["options"]:
                            self.dialog_tree[location]["options"].append(i)

        self.npc_id = npc_id
        self.icon_id = npc_id

        self.can_start_fights = can_start_fights
        self.dont_join_fights = dont_join_fights

        if stats != None:
            self.stat_manager.stats = {**self.stat_manager.stats, **stats}
            self.stat_manager.stats[StatType.HPMAX] = self.stat_manager.stats[
                StatType.HP
            ]
            # self.stat_manager.stats[StatType.MPMAX] = self.stat_manager.stats[StatType.MP]
            self.stat_manager.stats[StatType.PHYARMORMAX] = self.stat_manager.stats[
                StatType.PHYARMOR
            ]
            self.stat_manager.stats[StatType.MAGARMORMAX] = self.stat_manager.stats[
                StatType.MAGARMOR
            ]

        if loot != None:
            self.loot = copy.deepcopy(loot)
        else:
            self.loot = {}

        if skills != None:
            self.skill_manager.skills = copy.deepcopy(skills)

        self.dialog_manager = Dialog
        #self.following_actor = None


        

    def join_combat(self):
        super().join_combat()
        from configuration.constants.faction_type import FactionType
        if self.party_manager.get_faction_id() != FactionType.PLAYER:
            
            from affects.affects import AffectBoostStat
            amount = -1

            for i in self.room.combat.participants.values():
                if type(i).__name__ == 'Player':
                    amount += 1
                    #amount += (i.stat_manager.stats[StatType.LVL] - self.stat_manager.stats[StatType.LVL]) * 0.25

            if amount <= 0:
                amount = 0

            list_pretty_name_objects = [self]
            self.pretty_broadcast('',
            f'{self.id}# is adding temporary afflictions of AffectBoostStat for party balance, the boost is "{amount}"', 
            list_pretty_name_objects = list_pretty_name_objects,
            msg_type = [MessageType.DEBUG]
            )

            for stat in [StatType.HPMAX, StatType.PHYARMORMAX, StatType.MAGARMORMAX, StatType.EXP]:
                aff = AffectBoostStat(
                    affect_source_actor = self,
                    affect_target_actor = self,
                    name = f'debug party balance {StatType.name[stat]}',
                    #name = f'PB {StatType.name[stat]}',
                    description = 'Stat is Party Balanced to Party Size',
                    turns = 99,
                    bonus = amount,
                    stat = stat,
                    dispellable = False,
                    hidden = True
                )
                def set_turn():
                    pass
                aff.set_turn = set_turn
                self.affect_manager.set_affect_object(aff)

    def talk_to(self, talker, they_talk_to_you = False, start = 'start'):
        if not super().talk_to(talker, start = start):
            return False

        # if returned true, start dialog
        if start == 'start':
            if not they_talk_to_you:
                talker.pretty_broadcast(
                    f"{talker.id}#You approach {self.id}#",
                    f"{talker.id}# approaches {self.id}#",
                    list_pretty_name_objects = [self, talker]
                )
            else:
                talker.pretty_broadcast(
                    f"{self.id}# approaches {talker.id}#you",
                    f"{self.id}# approaches {talker.id}#",
                    list_pretty_name_objects = [self, talker]
                )

        if start not in self.dialog_tree:
            return False

        if 'options' not in self.dialog_tree[start]:
            temp_convo = self.dialog_manager(talker, self, self.dialog_tree, start = start)
            temp_convo.print_dialog()
            del temp_convo
        else:
            talker.current_dialog = self.dialog_manager(talker, self, self.dialog_tree, start = start)
            talker.current_dialog.print_dialog()
        return True

    # this function returns whether the npc has a quest to hand out or turn in / both
    # actor_to_compare is the player that is checking
    def get_important_dialog(self, actor_to_compare, return_dict=False):
        has_quest_to_start = False
        has_quest_to_turn_in = False
        quest_man = actor_to_compare.quest_manager
        output = ""

        if self.dialog_tree == None:
            return False

        for branch in self.dialog_tree.values():
            if "options" not in branch:
                continue
            # systems.utils.debug_print(branch['options'])
            for option in branch["options"]:
                # systems.utils.debug_print('!')
                if "quest_check" not in option:
                    continue

                if "quest_start" not in option and "quest_turn_in" not in option:
                    continue

                # systems.utils.debug_print('checking, ',option['quest_check'])
                check_valid = True
                for quest_to_check in option["quest_check"]:
                    not_valid = (
                        quest_man.check_quest_state(quest_to_check["id"])
                        != quest_to_check["state"]
                    )
                    # systems.utils.debug_print(not_valid, quest_man.check_quest_state(quest_to_check['id']) , quest_to_check['state'])
                    if not_valid:
                        check_valid = False

                    # output = output + quest_to_check['id'] + ': ' + quest_to_check['state'] + ' ### '

                if check_valid:
                    if "quest_start" in option:
                        has_quest_to_start = True
                    if "quest_turn_in" in option:
                        has_quest_to_turn_in = True

        if return_dict:
            return {
                "quest_not_started": has_quest_to_start,
                "quest_turn_in": has_quest_to_turn_in,
            }

        if has_quest_to_start and has_quest_to_turn_in:
            output = output + "\nHas both a quest to start and a quest to turn in"
        else:
            if has_quest_to_start:
                output = output + "\nHas a quest to start"
            if has_quest_to_turn_in:
                output = output + "\nHas a quest to turn in"

        return output

    

    def tick(self):

        if self.room != None:
            if not self.room.is_player_present():
                return
        
        super().tick()

        # try:
        if self.ai != None:
            self.ai.tick()

        #if self.following_actor != None:
        #    if self.following_actor.room != None:
        #        if self.room != self.following_actor.room:
        #            self.following_actor.room.move_actor(self)
        
        # except Exception as e:
        #    systems.utils.debug_print(self.name, e)

    def drop_loot_on_ground(self):
        for item in self.loot:
            roll = random.random()
            if roll >= self.loot[item]:
                continue

            new_item = load_item(item)
            self.simple_broadcast("", f"{new_item.name} hits the ground with a thud.")
            self.room.inventory_manager.add_item(new_item)

    def drop_loot(self, actor, room):
        all_items = ITEMS

        for item in self.loot:
            if self.loot[item] != 1:
                roll = random.randrange(1, self.loot[item])
                if roll != 1:
                    continue

            new_item = load_item(item)

            if actor.inventory_manager.add_item(new_item):
                actor.send_line(
                    f"{self.pretty_name(identifier=self)} loot {new_item.name} (1 in {self.loot[item]} chance)"
                )
            else:
                actor.send_line(
                    f"{self.pretty_name(identifier=self)}r inventory is full, {new_item.name} has been dropped on the ground"
                )
                room.inventory_manager.add_item(new_item)

    def drop_corpse(self):
        if self.can_drop_corpse == False:
            return
        
        # dont drop a corpse if npc_id is not valid
        if self.npc_id not in ENEMIES:
            return

        corpse = load_item(item_premade_id = 'corpse')
        corpse.item_properties['corpse_npc_name'] = self.name
        corpse.item_properties['corpse_npc_id'] = self.npc_id
        corpse.icon_id = 'dead'
        corpse.after_init()
        
        self.room.inventory_manager.add_item(corpse)

    def die(self):
        '''
        if self.room == None:
            super().die()
            return
        if self.room.combat == None:
            super().die()
            return
        if self not in self.room.combat.participants.values():
            super().die()
            return
        '''

        if super().die(unload=False) == 'DO NOT CONTINUE':
            return 'DO NOT CONTINUE'

        room = self.room

        # this is purely here because of spores crasing game 
        # AND / OR dying twice and displaying death message twice
        #if self.room.combat == None:
        #    return 'DO NOT CONTINUE'
        if self.room == None:
            return
        if self.room.combat != None:

            participants = room.combat.participants.values()

            room.world.kill_tracking.add_kill(self)
            
            for actor in participants:
                if type(actor).__name__ == "Player":
                    if actor.status == ActorStatusType.DEAD:
                        continue

                    actor.add_tracked_npcs_killed(npc_id = self.npc_id, amount = 1)

                    drop_exp = self.stat_manager.stats[StatType.LVL] * 2
                    drop_exp = int(drop_exp * (1 + ((float(actor.settings_manager.get_value(SETTINGS.EGO))-1)/4)))
                    #if actor.stat_manager.stats[StatType.EXP] == 0:
                    #    drop_exp = 0
                    #else:
                    #    if drop_exp <= 0:
                    #        drop_exp = 1
                    actor.gain_exp(drop_exp)
                    self.drop_loot(actor, room)
                    
                    # self.drop_loot_on_ground()
                    proposal = ObjectiveCountProposal(
                        OBJECTIVE_TYPES.KILL_X, self.npc_id, 1
                    )
                    actor.quest_manager.propose_objective_count_addition(proposal)

            #del room.actors[self.id]
            if room.combat != None:
                if self.id in room.combat.participants:
                    del room.combat.participants[self.id]

        self.drop_corpse()
        super().unload()

    def set_turn(self):
        super().set_turn()

'''
class Enemy(Npc):
    def __init__(
        self,
        npc_id=None,
        ai=None,
        name=None,
        description=None,
        room=None,
        stats=None,
        loot=None,
        skills=None,
        dialog_tree=None,
        can_start_fights=False,
        dont_join_fights=True,
        on_death_skills_use=None,
        on_start_skills_use=None,
    ):
        super().__init__(
            npc_id=npc_id,
            ai=ai,
            name=name,
            description=description,
            room=room,
            stats=stats,
            loot=loot,
            skills=skills,
            dialog_tree=dialog_tree,
            can_start_fights=can_start_fights,
            dont_join_fights=dont_join_fights,
            on_death_skills_use=on_death_skills_use,
            on_start_skills_use=on_start_skills_use,
        )
'''

actors.ai.create_npc = create_npc
systems.utils.create_npc = create_npc
