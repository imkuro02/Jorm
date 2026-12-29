import gc
import random
import uuid
from copy import deepcopy



from systems.utils import show_caller

from configuration.constants.tickrate import TICKRATE
import actors.ai
import systems.utils
from actors.player_only_functions.settings import SETTINGS
from affects.manager import AffectsManager
from combat.damage_event import Damage
from configuration.config import (
    SKILLS,
    get_icon,
)
from configuration.constants.actor_status_type import ActorStatusType
from configuration.constants.audio import Audio
from configuration.constants.color import Color
from configuration.constants.damage_type import DamageType
from configuration.constants.equipment_slot_type import EquipmentSlotType
from configuration.constants.stat_type import StatType, StatBonus
from items.manager import Item
#from skills.manager import use_skill
from systems.dialog import Dialog
from systems.inventory import InventoryManager
from systems.party import PartyManager
from systems.duel import DuelManager
from systems.quest import QuestManager
from systems.utils import REFTRACKER, unload
from systems.triggers import TriggerManager
from configuration.config import LORE

from skills.manager import construct_skill




class ActorStatManager:
    def __init__(self, actor):
        self.actor = actor
        self.stats = {
            StatType.HPMAX: 30 * 1,
            StatType.HP: 30 * 1,
            # StatType.MPMAX:     0,
            # StatType.MP:        0,
            StatType.PHYARMOR: 0,
            StatType.PHYARMORMAX: 0,
            StatType.MAGARMOR: 0,
            StatType.MAGARMORMAX: 0,
            StatType.GRIT: 10 * 1,
            StatType.FLOW: 10 * 1,
            StatType.MIND: 10 * 1,
            StatType.SOUL: 10 * 1,
            StatType.INVSLOTS: 0,
            StatType.FATIGUE: 0,
            StatType.LVL: 0,
            StatType.EXP: 0,
            StatType.PP: 0,
            StatType.THREAT: 0,
            StatType.INITIATIVE: 0,
        }

    def is_max_level(self):
        # MAX LEVEL
        return self.stats[StatType.LVL] >= 30
            
    def gain_stat_points(self, stat=StatType.GRIT, points=1):
        hp_bonus = 0
        pa_bonus = 0
        ma_bonus = 0
        if stat in StatBonus:
            hp_bonus = StatBonus[stat][StatType.HP]
            pa_bonus = StatBonus[stat][StatType.PHYARMOR]
            ma_bonus = StatBonus[stat][StatType.MAGARMOR]
        

        self.stats[stat] += points

        self.stats[StatType.HPMAX] += points * hp_bonus
        self.stats[StatType.HP] += points * hp_bonus
        # self.stats[StatType.MPMAX] += points * mp_bonus
        # self.stats[StatType.MP] += points * mp_bonus
        self.stats[StatType.PHYARMORMAX] += points * pa_bonus
        self.stats[StatType.PHYARMOR] += points * pa_bonus
        self.stats[StatType.MAGARMORMAX] += points * ma_bonus
        self.stats[StatType.MAGARMOR] += points * ma_bonus

        match stat:
            case StatType.HPMAX:
                self.stats[StatType.HP] += points
            # case StatType.MPMAX:
            #    self.stats[StatType.MP] += points
            case StatType.PHYARMORMAX:
                self.stats[StatType.PHYARMOR] += points
            case StatType.MAGARMORMAX:
                self.stats[StatType.MAGARMOR] += points

    def hp_mp_clamp_update(self):
        # max
        if self.stats[StatType.PHYARMOR] >= self.stats[StatType.PHYARMORMAX]:
            self.stats[StatType.PHYARMOR] = self.stats[StatType.PHYARMORMAX]

        if self.stats[StatType.MAGARMOR] >= self.stats[StatType.MAGARMORMAX]:
            self.stats[StatType.MAGARMOR] = self.stats[StatType.MAGARMORMAX]

        # min
        if self.stats[StatType.PHYARMOR] <= 0:
            self.stats[StatType.PHYARMOR] = 0

        if self.stats[StatType.MAGARMOR] <= 0:
            self.stats[StatType.MAGARMOR] = 0

        # max
        if self.stats[StatType.HP] >= self.stats[StatType.HPMAX]:
            self.stats[StatType.HP] = self.stats[StatType.HPMAX]

        # if self.stats[StatType.MP] >= self.stats[StatType.MPMAX]:
        #    self.stats[StatType.MP] = self.stats[StatType.MPMAX]

        # min
        if self.stats[StatType.HP] <= 0:
            self.stats[StatType.HP] = 0

        # if self.stats[StatType.MP] <= 0:
        #    self.stats[StatType.MP] = 0

        # death
        if self.stats[StatType.HP] <= 0:
            self.stats[StatType.HP] = 0
            if self.actor.status != ActorStatusType.DEAD:
                self.actor.die()
                return

        


class SkillManager:
    def __init__(self, actor):
        self.actor = actor
        self.skills = {"strike": 1, "guard": 1}
        self.long_cooldowns = {}
        self.cooldowns = {}
        self.charges = {}
        self.skill_script_values_modifiers = []

    def has_skill(self, skill_id):
        return self.skills.get(skill_id, 0) > 0

    # modify skill script values
    def add_skill_script_values_modifiers(self, skill_id, script_value, value):
        self.skill_script_values_modifiers.append((skill_id, script_value, value))

    def remove_skill_script_values_modifiers(self, skill_id, script_value, value):
        self.skill_script_values_modifiers.remove((skill_id, script_value, value))

    # charges
    def add_charge_spent(self, charge, points):
        if charge not in self.charges:
            self.charges[charge] = points
        else:
            self.charges[charge] += points

    def remove_charge_spent(self, charge):
        if charge in self.charges:
            del self.charges[charge]

    def unload_all_charges(self, silent=False):
        charge_to_del = []
        for charge in self.charges:
            charge_to_del.append(charge)
        for charge in charge_to_del:
            self.remove_charge_spent(charge)

    # cooldowns
    def add_cooldown(self, cooldown, turns):
        if cooldown not in self.cooldowns:
            self.cooldowns[cooldown] = turns
        else:
            self.cooldowns[cooldown] += turns
        if turns >= 2:
            self.long_cooldowns[cooldown] = 1

    def remove_cooldown(self, cooldown):
        if cooldown in self.cooldowns:
            del self.cooldowns[cooldown]
            if cooldown in self.long_cooldowns:
                del self.long_cooldowns[cooldown]
                self.actor.send_line(
                    f"{Color.GOOD}{SKILLS[cooldown]['name']} is ready{Color.NORMAL}"
                )

    def unload_all_cooldowns(self, silent=False):
        cool_to_delete = []
        for cool in self.cooldowns:
            cool_to_delete.append(cool)
        for cool in cool_to_delete:
            self.remove_cooldown(cool)

    

    def delete_skills_at_0(self):
        to_del = []
        for skill in self.skills:
            if self.skills[skill] == 0:
                to_del.append(skill)

        for skill in to_del:
            del self.skills[skill]

    def learn(self, skill_id, amount=1):
        if skill_id not in self.skills:
            self.skills[skill_id] = amount
        else:
            self.skills[skill_id] += amount
        self.delete_skills_at_0()

    def unlearn(self, skill_id, amount=1):
        if skill_id not in self.skills:
            self.skills[skill_id] = -amount
        else:
            self.skills[skill_id] -= amount
        self.delete_skills_at_0()

    # called at start of turn
    def set_turn(self):
        cooldowns_to_remove = []
        for i in self.cooldowns:
            self.cooldowns[i] -= 1
            if self.cooldowns[i] <= 0:
                cooldowns_to_remove.append(i)
        for i in cooldowns_to_remove:
            self.remove_cooldown(i)

        for i in self.skills:
            skill_obj = construct_skill(i)
            if skill_obj == None:
                continue
            skill_obj = skill_obj(skill_id = i, user = self.actor)
            skill_obj.set_turn()

    # called at end of turn
    def finish_turn(self):
        for i in self.skills:
            skill_obj = construct_skill(i)
            if skill_obj == None:
                continue
            skill_obj = skill_obj(skill_id = i, user = self.actor)
            skill_obj.finish_turn()

    # called whenever hp updates in any way
    def take_damage_before_calc(self, damage_obj):
        for i in self.skills:
            skill_obj = construct_skill(i)
            if skill_obj == None:
                continue
            skill_obj = skill_obj(skill_id = i, user = self.actor)
            damage_obj =  skill_obj.take_damage_before_calc(damage_obj)
        return damage_obj

    def take_damage_after_calc(self, damage_obj):
        for i in self.skills:
            skill_obj = construct_skill(i)
            if skill_obj == None:
                continue
            skill_obj = skill_obj(skill_id = i, user = self.actor)
            damage_obj =  skill_obj.take_damage_after_calc(damage_obj)
        return damage_obj

    def deal_damage(self, damage_obj):
        for i in self.skills:
            skill_obj = construct_skill(i)
            if skill_obj == None:
                continue
            skill_obj = skill_obj(skill_id = i, user = self.actor)
            damage_obj =  skill_obj.deal_damage(damage_obj)
        return damage_obj

    def dealt_damage(self, damage_obj):
        for i in self.skills:
            skill_obj = construct_skill(i)
            if skill_obj == None:
                continue
            skill_obj = skill_obj(skill_id = i, user = self.actor)
            damage_obj = skill_obj.dealt_damage(damage_obj)
        return damage_obj

    #def join_combat(self):
    #    return
    
    #def on_skill_used(self, skill_object):
    #    return skill_object

"""
class CooldownManager:
    def __init__(self, actor):
        self.actor = actor
        self.long_cooldowns = {}
        self.cooldowns = {}
        self.charges = {}

    # charges
    def add_charge_spent(self, charge, points):
        if charge not in self.charges:
            self.charges[charge] = points
        else:
            self.charges[charge] += points

    def remove_charge_spent(self, charge):
        if charge in self.charges:
            del self.charges[charge]

    def unload_all_charges(self, silent=False):
        charge_to_del = []
        for charge in self.charges:
            charge_to_del.append(charge)
        for charge in charge_to_del:
            self.remove_charge_spent(charge)

    # cooldowns
    def add_cooldown(self, cooldown, turns):
        if cooldown not in self.cooldowns:
            self.cooldowns[cooldown] = turns
        else:
            self.cooldowns[cooldown] += turns
        if turns >= 2:
            self.long_cooldowns[cooldown] = 1

    def remove_cooldown(self, cooldown):
        if cooldown in self.cooldowns:
            del self.cooldowns[cooldown]
            if cooldown in self.long_cooldowns:
                del self.long_cooldowns[cooldown]
                self.actor.send_line(
                    f"{Color.GOOD}{SKILLS[cooldown]['name']} is ready{Color.NORMAL}"
                )

    def unload_all_cooldowns(self, silent=False):
        cool_to_delete = []
        for cool in self.cooldowns:
            cool_to_delete.append(cool)
        for cool in cool_to_delete:
            self.remove_cooldown(cool)

    def finish_turn(self):
        pass

    def set_turn(self):
        cooldowns_to_remove = []
        for i in self.cooldowns:
            self.cooldowns[i] -= 1
            if self.cooldowns[i] <= 0:
                cooldowns_to_remove.append(i)
        for i in cooldowns_to_remove:
            self.remove_cooldown(i)
"""

class SlotsManager:
    def __init__(self, actor):
        self.actor = actor
        self.slots = {
            EquipmentSlotType.HEAD: None,
            EquipmentSlotType.BODY: None,
            EquipmentSlotType.WEAPON: None,
            EquipmentSlotType.TRINKET: None,
            EquipmentSlotType.RELIC: None,
            EquipmentSlotType.BAG: None,
        }


class Actor:
    def __init__(
        self,
        _id=None,
        ai=None,
        name=None,
        description=None,
        room=None,
    ):
        if _id == None:
            self.id = str(uuid.uuid4())
        else:
            self.id = _id

        self.name = name
        if self.name == None:
            self.name = 'Unnamed'
        self.description = description
        self.room = room
        if self.room != None:
            self.factory = self.room.world.factory
        self.room_previous = None
        self.ai = actors.ai.get_ai(ai)(self)

        self.inventory_manager = InventoryManager(self)
        self.slots_manager = SlotsManager(self)
        self.party_manager = PartyManager(self)
        self.duel_manager =  DuelManager(self)

        self.quest_manager = QuestManager(self)

        self.stat_manager = ActorStatManager(self)
        self.status = ActorStatusType.NORMAL
        self.affect_manager = AffectsManager(self)
        self.skill_manager = SkillManager(self)

        self.dialog_tree = None

        if self.room != None:
            self.room.move_actor(self, silent=True)

        self.set_base_threat()
        self.trigger_manager = TriggerManager(self)

        # for npc char sheet
        self.dont_join_fights = False           # whether to block players from moving
        self.reset_stats_after_combat = True    # whether to heal to full after combat and reset cooldowns + affs

        self.current_dialog = None
        self.priority = 0

        REFTRACKER.add_ref(self)

    def remove_equips_for_raw_stats(self):
        equips = []
        for item in self.slots_manager.slots.values():
            if item == None:
                continue
            equips.append(self.inventory_manager.items[item])

        for item in equips:
            self.inventory_unequip(item, silent=True)
        return equips

    def unremove_equips_for_raw_stats(self, equips):
        for item in equips:
            self.inventory_equip(item, forced=True)

    def add_to_combat_history(self, skill_object):
        if self.status != ActorStatusType.FIGHTING:
            return False
        if self.room.combat == None:
            return False
        self.room.combat.combat_history.add_to_combat_history(skill_object)

    def fetch_combat_history(self):
        if self.status != ActorStatusType.FIGHTING:
            return []
        if self.room.combat == None:
            return []
        return self.room.combat.combat_history.fetch_combat_history()

    def calculate_damage_type_damage_bonus(self, damage_type):
        _dmg = 0
        if damage_type == DamageType.PHYSICAL:
            _dmg += int(self.stat_manager.stats[StatType.FLOW]/2)
            _dmg += int(self.stat_manager.stats[StatType.GRIT]/4)

        if damage_type == DamageType.MAGICAL:
            _dmg += int(self.stat_manager.stats[StatType.MIND]/2)
            _dmg += int(self.stat_manager.stats[StatType.SOUL]/4)

        if damage_type == DamageType.PURE:
            _dmg += int(self.stat_manager.stats[StatType.SOUL]/4)
            _dmg += int(self.stat_manager.stats[StatType.MIND]/4)

        if damage_type == DamageType.HEALING:
            _dmg += int(self.stat_manager.stats[StatType.MIND]/4)
            _dmg += int(self.stat_manager.stats[StatType.SOUL]/2)
        return _dmg

    def add_prompt_syntax(self, prompt_syntax):
        

        justing = 3
        no_armor = "___"  # '0'
        just_space = "_"
        translations = {
            "#LIFE#": no_armor.rjust(justing, just_space)
            if self.stat_manager.stats[StatType.HP] == 0
            else str(self.stat_manager.stats[StatType.HP]).rjust(justing, just_space),
            "#LIFEMAX#": str(self.stat_manager.stats[StatType.HPMAX]).rjust(
                justing, just_space
            ),
            #'#MP#':             str(self.stat_manager.stats[StatType.MP]).rjust(justing, just_space),
            #'#MPMAX#':          str(self.stat_manager.stats[StatType.MPMAX]).rjust(justing, just_space),
            "#HOLD#": no_armor.rjust(justing, just_space)
            if self.stat_manager.stats[StatType.PHYARMOR] == 0
            else str(self.stat_manager.stats[StatType.PHYARMOR]).rjust(
                justing, just_space
            ),
            "#HOLDMAX#": str(self.stat_manager.stats[StatType.PHYARMORMAX]).rjust(
                justing, just_space
            ),
            "#WARD#": no_armor.rjust(justing, just_space)
            if self.stat_manager.stats[StatType.MAGARMOR] == 0
            else str(self.stat_manager.stats[StatType.MAGARMOR]).rjust(
                justing, just_space
            ),
            "#WARDMAX#": str(self.stat_manager.stats[StatType.MAGARMORMAX]).rjust(
                justing, just_space
            ),
            "#THREAT#": str(self.stat_manager.stats[StatType.THREAT]).rjust(
                justing, just_space
            ),
            "#LTHREAT#": str(self.stat_manager.stats[StatType.THREAT]).ljust(
                justing, just_space
            ),
            # int((cur_value / max_value) * 100)
            "#LIFE%#": str(
                no_armor
                if self.stat_manager.stats[StatType.HPMAX] <= 0
                else int(
                    (
                        self.stat_manager.stats[StatType.HP]
                        / self.stat_manager.stats[StatType.HPMAX]
                    )
                    * 100
                )
            ).rjust(justing, just_space),
            #'#MP%#':             str('0' if self.stat_manager.stats[StatType.MPMAX] <= 0 else int((self.stat_manager.stats[StatType.MP] / self.stat_manager.stats[StatType.MPMAX]) * 100)).rjust(justing, just_space),
            "#HOLD%#": str(
                no_armor
                if self.stat_manager.stats[StatType.PHYARMORMAX] <= 0
                else int(
                    (
                        self.stat_manager.stats[StatType.PHYARMOR]
                        / self.stat_manager.stats[StatType.PHYARMORMAX]
                    )
                    * 100
                )
            ).rjust(justing, just_space),
            "#WARD%#": str(
                no_armor
                if self.stat_manager.stats[StatType.MAGARMORMAX] <= 0
                else int(
                    (
                        self.stat_manager.stats[StatType.MAGARMOR]
                        / self.stat_manager.stats[StatType.MAGARMORMAX]
                    )
                    * 100
                )
            ).rjust(justing, just_space),
            "#LLIFE#": str(self.stat_manager.stats[StatType.HP]).ljust(
                justing, just_space
            ),
            "#LLIFEMAX#": str(self.stat_manager.stats[StatType.HPMAX]).ljust(
                justing, just_space
            ),
            #'#LMP#':             str(self.stat_manager.stats[StatType.MP]).ljust(justing, just_space),
            #'#LMPMAX#':          str(self.stat_manager.stats[StatType.MPMAX]).ljust(justing, just_space),
            "#LHOLD#": str(self.stat_manager.stats[StatType.PHYARMOR]).ljust(
                justing, just_space
            ),
            "#LHOLDMAX#": str(self.stat_manager.stats[StatType.PHYARMORMAX]).ljust(
                justing, just_space
            ),
            "#LWARD#": str(self.stat_manager.stats[StatType.MAGARMOR]).ljust(
                justing, just_space
            ),
            "#LWARDMAX#": str(self.stat_manager.stats[StatType.MAGARMORMAX]).ljust(
                justing, just_space
            ),
            # int((cur_value / max_value) * 100)
            "#LLIFE%#": str(
                no_armor
                if self.stat_manager.stats[StatType.HPMAX] <= 0
                else int(
                    (
                        self.stat_manager.stats[StatType.HP]
                        / self.stat_manager.stats[StatType.HPMAX]
                    )
                    * 100
                )
            ).ljust(justing, just_space),
            #'#LMP%#':             str('0' if self.stat_manager.stats[StatType.MPMAX] <= 0 else int((self.stat_manager.stats[StatType.MP] / self.stat_manager.stats[StatType.MPMAX]) * 100)).ljust(justing, just_space),
            "#LHOLD%#": str(
                no_armor
                if self.stat_manager.stats[StatType.PHYARMORMAX] <= 0
                else int(
                    (
                        self.stat_manager.stats[StatType.PHYARMOR]
                        / self.stat_manager.stats[StatType.PHYARMORMAX]
                    )
                    * 100
                )
            ).ljust(justing, just_space),
            "#LWARD%#": str(
                no_armor
                if self.stat_manager.stats[StatType.MAGARMORMAX] <= 0
                else int(
                    (
                        self.stat_manager.stats[StatType.MAGARMOR]
                        / self.stat_manager.stats[StatType.MAGARMORMAX]
                    )
                    * 100
                )
            ).ljust(justing, just_space),
            "#GRIT#": str(self.stat_manager.stats[StatType.GRIT]).rjust(
                justing, just_space
            ),
            "#FLOW#": str(self.stat_manager.stats[StatType.FLOW]).rjust(
                justing, just_space
            ),
            "#MIND#": str(self.stat_manager.stats[StatType.MIND]).rjust(
                justing, just_space
            ),
            "#SOUL#": str(self.stat_manager.stats[StatType.SOUL]).rjust(
                justing, just_space
            ),
            "#LVL#": str(self.stat_manager.stats[StatType.LVL]).rjust(
                justing, just_space
            ),
            "#LGRIT#": str(self.stat_manager.stats[StatType.GRIT]).ljust(
                justing, just_space
            ),
            "#LFLOW#": str(self.stat_manager.stats[StatType.FLOW]).ljust(
                justing, just_space
            ),
            "#LMIND#": str(self.stat_manager.stats[StatType.MIND]).ljust(
                justing, just_space
            ),
            "#LSOUL#": str(self.stat_manager.stats[StatType.SOUL]).ljust(
                justing, just_space
            ),
            "#LLVL#": str(self.stat_manager.stats[StatType.LVL]).ljust(
                justing, just_space
            ),
        }

        for trans in translations:
            prompt_syntax = prompt_syntax.replace(trans, str(translations[trans]))

        # hacky work
        if self.dont_join_fights:
            return '-'*len(systems.utils.remove_color(prompt_syntax))

        return prompt_syntax

    def prompt(self, actor_that_asked=None):
        if actor_that_asked == None:
            return "who asked? (def prompt error)"

        hp = self.stat_manager.stats[StatType.HP]
        mhp = self.stat_manager.stats[StatType.HPMAX]
        # mp =    self.stat_manager.stats[StatType.MP]
        # mmp =   self.stat_manager.stats[StatType.MPMAX]
        # xp =    self.stat_manager.stats[StatType.EXP]
        # mxp =   self.stat_manager.stats[StatType.MPMAX]
        # return(f'{systems.utils.progress_bar(12,hp,mhp,"@red")}{systems.utils.progress_bar(12,mp,mmp,"@blue")}')
        # return(f'{systems.utils.progress_bar(12,hp,mhp,"@red")}')

        _prompt = actor_that_asked.settings_manager.get_value(SETTINGS.PROMPT)
        if _prompt in actor_that_asked.settings_manager.prompt_default:
            _prompt = actor_that_asked.settings_manager.prompt_default[_prompt]
        return self.add_prompt_syntax(_prompt)

    # only npc class has this
    def get_important_dialog(self, actor_to_compare, return_dict=False):
        return False


    def talk_to(self, talker, they_talk_to_you = False, start = 'start'):
        

        if start == 'start': 
            if talker.current_dialog != None:
                talker.send_line(f"{talker.pretty_name(identifier=talker)} are already conversing")
                return False

            if self.dialog_tree == None:
                talker.send_line("There is nothing to talk about...")
                return False

        if talker.current_dialog != None:
            return False

        if self.dialog_tree == None:
            return False

        return True  # return true if no errors

    def pretty_name(self, identifier = None, text_override = None):
        output = []
        name = self.name if identifier != self else 'You'

        # if text_override is not empty, replace the name with whatever the text says
        if text_override:
            name = text_override

        match type(self).__name__:
            case "Player":
                if self.admin:
                    output.append(Color.NAME_ADMIN)
                else:
                    output.append(Color.NAME_PLAYER)
                #output = output + f' (ego{self.settings_manager.get_value("ego")})'
            case _:
                output.append(Color.NORMAL)
                
        output.append(name)
        output.append(Color.BACK)

        #if identifier != None:
        #    if identifier.ai.target == self:
        #        output.insert(0, '@normal(target)')
                
        match type(identifier).__name__:
            case "Player":
                if self == identifier:
                    output = systems.utils.add_godot_url_actor_yourself(self, identifier, ''.join(output))
                else:
                    output = systems.utils.add_godot_url_actors(self, identifier, ''.join(output))

        # if self.status == ActorStatusType.FIGHTING:
        #    output = f'{output}'
        # output = output + f'{self.party_manager.get_party_id()}'
        return ''.join(output)

    def is_not_in_party_or_is_party_leader(self):
        if self.party_manager.party != None:
            if self.party_manager.party.actor != self:
                return False
        return True

    def get_affects(self, target):
        affs = []
        for aff in target.affect_manager.affects.values():
            if aff.hidden:
                continue
            affs.append(aff)

        if len(affs) == 0:
            if target == self:
                output = f"{self.pretty_name(identifier = self)} are not affected by anything"
            else:
                output = f"{target.pretty_name(identifier = self)} is not affected by anything"
        else:
            if target == self:
                output = f"{self.pretty_name(identifier = self)} are affected with:\n"
            else:
                output = f"{target.pretty_name(identifier = self)} is affected with:\n"
            t = systems.utils.Table(3, 3)
            t.add_data("Aff")
            t.add_data("dur")
            t.add_data("Description")
            # output += f'{"Affliction":<15} {"For":<3} {"Info"}\n'

            for aff in affs:
                # output += f'{aff.info()}'
                col = Color.GOOD
                if aff.resisted_by != None:
                    col = Color.BAD
                if not aff.dispellable:
                    col = Color.IMPORTANT
                t.add_data(aff.name, col=col)
                t.add_data(f"{aff.turns}")
                t.add_data(aff.description)
            output = output + t.get_table()
        output += '\n@bblackAfflictions are triggered in order top to bottom*@normal'
        return output

    def get_character_equipment(self, identifier = None, hide_empty=True):
        if len([i for i in self.slots_manager.slots.values() if i != None]) == 0:
            return ''

        t = systems.utils.Table(2, spaces=1)
        for i in self.slots_manager.slots:
            if None == self.slots_manager.slots[i]:
                if hide_empty:
                    continue
                else:
                    t.add_data(EquipmentSlotType.name[i] + ":")
                    t.add_data("---")
            else:
                t.add_data(EquipmentSlotType.name[i] + ":")
                t.add_data(
                    self.inventory_manager.items[
                        self.slots_manager.slots[i]
                    ].pretty_name(identifier = identifier, rank_only=True)
                )

        output = t.get_table()+'\n'
        return output

    def get_character_sheet(self, identifier=None, is_glancing=False):
        output = f"{self.pretty_name(identifier = identifier, text_override = f'{self.name}')} ({self.status})"
        # if no description then ignore

        '''
        if identifier != None:
            if type(identifier).__name__ == "Player":
                if identifier.settings_manager.get_value(SETTINGS.VIEW_ASCII_ART):
                    if type(self).__name__ != "Player":
                        output += '\n'+get_icon(self)
        '''


        if identifier != None:
            if type(identifier).__name__ == "Player":
                if identifier.settings_manager.get_value(SETTINGS.VIEW_ASCII_ART):
                    padding_top = 1
                    padding_bot = 1
                    output += ('\n'*padding_top)+('\n'*1)+get_icon(self)+('\n'*padding_bot)

        if True: #if not is_glancing:
            if self.description != None:
                output += f"\n{Color.DESCRIPTION}{self.description}{Color.NORMAL}"

        if self.dont_join_fights:
            return output

        output += '\n'

        _gear = self.get_character_equipment()
        if _gear.strip() != '':
            output += '@tipEquipment:@normal\n'
            output += self.get_character_equipment() 


        _stats_with_equips = {}
        for i in self.stat_manager.stats:
            _stats_with_equips[i] = self.stat_manager.stats[i]

        _equips = self.remove_equips_for_raw_stats()
        _stats_without_equips = {}
        for i in self.stat_manager.stats:
            _stats_without_equips[i] = self.stat_manager.stats[i]
        self.unremove_equips_for_raw_stats(_equips)

        _stats_calculated_bonuses = {}
        for i in self.stat_manager.stats:
            _stats_calculated_bonuses[i] = int(_stats_with_equips[i]) - int(_stats_without_equips[i])


        #print(_stats_with_equips, '\n', _stats_without_equips, '\n', _stats_calculated_bonuses)
        
        if True:
            output += '@tipStats:@normal\n'
            t = systems.utils.Table(5, 1)
            _piss = [
                StatType.HP,
                StatType.PHYARMOR,
                StatType.MAGARMOR,
                StatType.GRIT,
                StatType.FLOW,
                StatType.MIND,
                StatType.SOUL,
            ]
            for _shit in _piss:
                if _shit + "_max" in StatType.name:
                    t.add_data(f"{StatType.name[_shit] + ':'}")
                    t.add_data(f"{self.stat_manager.stats[_shit]}")
                    t.add_data(f"/")
                    t.add_data(f"{self.stat_manager.stats[_shit + '_max']}")
                    bonus = _stats_calculated_bonuses[_shit]
                    col = Color.BAD
                    if bonus >= 0:
                        col = Color.GOOD
                        bonus = f'+{bonus}'
                    t.add_data("" if _stats_calculated_bonuses[_shit] == 0 else f"{Color.NORMAL}({col}{bonus}{Color.NORMAL})")
                else:
                    t.add_data(StatType.name[_shit] + ":")
                    t.add_data(_stats_with_equips[_shit])
                    bonus = _stats_calculated_bonuses[_shit]
                    t.add_data("")
                    t.add_data("")
                    col = Color.BAD
                    if bonus >= 0:
                        col = Color.GOOD
                        bonus = f'+{bonus}'
                    t.add_data("" if _stats_calculated_bonuses[_shit] == 0 else f"{Color.NORMAL}({col}{bonus}{Color.NORMAL})")

            
            output += t.get_table() + '\n'
            _dmg_types = [DamageType.PHYSICAL, DamageType.MAGICAL, DamageType.PURE, DamageType.HEALING]

            t = systems.utils.Table(4, 1)
            output += '@tipDamage:@normal\n'
            for dmg_type in _dmg_types:
                _dmg = self.calculate_damage_type_damage_bonus(dmg_type)
                if _dmg == 0: _dmg = '---'
                else: _dmg = f'+{_dmg}'.rjust(3)
                t.add_data(f'{DamageType.name[dmg_type][:4].capitalize()}')
                t.add_data(f'{_dmg}')
            output += t.get_table()+'\n'
            '''

            t = systems.utils.Table(4, 1)
            dmg_type = _dmg_types[0]
            t.add_data(f'{DamageType.name[dmg_type][:4].capitalize()}')
            dmg_type = _dmg_types[1]
            t.add_data(f'{DamageType.name[dmg_type][:4].capitalize()}')
            dmg_type = _dmg_types[2]
            t.add_data(f'{DamageType.name[dmg_type][:4].capitalize()}')
            dmg_type = _dmg_types[3]
            t.add_data(f'{DamageType.name[dmg_type][:4].capitalize()}')

            dmg_type = _dmg_types[0]
            t.add_data(f'+{str(self.calculate_damage_type_damage_bonus(dmg_type))}'.rjust(4))
            dmg_type = _dmg_types[1]
            t.add_data(f'+{str(self.calculate_damage_type_damage_bonus(dmg_type))}'.rjust(4))
            dmg_type = _dmg_types[2]
            t.add_data(f'+{str(self.calculate_damage_type_damage_bonus(dmg_type))}'.rjust(4))
            dmg_type = _dmg_types[3]
            t.add_data(f'+{str(self.calculate_damage_type_damage_bonus(dmg_type))}'.rjust(4))
            output += '\n'+t.get_table()
            '''
            output += '@tipExtra:@normal\n'
            output += f'Level: {self.stat_manager.stats[StatType.LVL]}'

        if type(self).__name__ == "Player":
            t = systems.utils.Table(4, 1)
            """
            t.add_data(StatType.name[StatType.EXP][:3]+':')
            xp = self.stat_manager.stats[StatType.EXP]
            mxp = self.get_exp_needed_to_level()
            t.add_data(systems.utils.progress_bar(20,xp,mxp,'@purple',1))
            t.add_data(StatType.name[StatType.PP][:4]+':')
            t.add_data(self.stat_manager.stats[StatType.PP])
            """

            t.add_data("Experience:")
            if not self.stat_manager.is_max_level():
                _str = f'{self.stat_manager.stats[StatType.EXP]}' + ' / ' + f'{self.get_exp_needed_to_level()}'
                if self.stat_manager.stats[StatType.EXP] >= self.get_exp_needed_to_level():
                    _str += f' ({Color.GOOD}Can level up{Color.NORMAL})'
            else:
                _str = f'{self.stat_manager.stats[StatType.EXP]}'

            t.add_data(_str)
            t.add_data("")
            t.add_data("")
            
            #t.add_data("Practices:")
            #t.add_data(self.stat_manager.stats[StatType.PP])
            #t.add_data("")
            #t.add_data("")

            '''
            t.add_data(StatType.name[StatType.INVSLOTS] + ":")

            bonus_string_fatigue = ''
            fat = self.stat_manager.stats[StatType.FATIGUE]
            if fat >= 1:
                bonus_string_fatigue = f'(-{fat} from {StatType.name[StatType.FATIGUE]})'

            bonus_from_bag = self.stat_manager.stats[StatType.INVSLOTS]
            bonus_string_bag = ''
            if bonus_from_bag >= 1:
                bonus_string_bag = f'(+{bonus_from_bag} from items)' 
                
            t.add_data(f"{bonus_from_bag+20-fat} {bonus_string_bag} {bonus_string_fatigue}")
            t.add_data("")
            t.add_data("")
            '''

            #output += '\n' + t.get_table() + '\n'

            output += f', Experience: {_str}\n'
            output += f'Total kills: {self.get_tracked_npcs_killed_total()}, '
            output += f'Unique kills: {len(self.tracked_npcs_killed)} / {len([e for e in LORE["enemies"].values() if e['dont_join_fights'] == False])}, '
            output += f'Most kills: {self.get_tracked_npcs_killed_most_of()}\n'
            output += f'Rooms explored: {len(self.tracked_explored_rooms)}, '
            output += f'Time in Game: {systems.utils.seconds_to_dhm(self.time_in_game)}'


        return output

    def get_base_threat(self):
        s = self.stat_manager.stats
        return int(
            s[StatType.LVL]
            + s[StatType.GRIT]
            + s[StatType.FLOW]
            + s[StatType.MIND]
            + s[StatType.SOUL] / 5
        )

    def set_base_threat(self):
        # self.stat_manager.stats[StatType.THREAT] = self.get_base_threat()
        self.stat_manager.stats[StatType.THREAT] = 0

    def heal(
        self, heal_hp=True, heal_armor=True, heal_marmor=True, value=1, silent=True
    ):
        if heal_hp:
            damage_obj = Damage(
                damage_taker_actor=self,
                damage_source_actor=self,
                damage_source_action=self,
                damage_value=value,
                damage_type=DamageType.HEALING,
                add_threat=False,
                silent=silent,
                dont_proc=True,
            )
            damage_obj.run()

        # if heal_mp:
        #    damage_obj = Damage(
        #        damage_taker_actor = self,
        #        damage_source_actor = self,
        #        damage_source_action = self,
        #        damage_value = value,
        #        damage_type = DamageType.HEALING,
        #        damage_to_stat = StatType.MP,
        #        add_threat = False,
        #        silent = silent,
        #        dont_proc = True
        #        )
        #    damage_obj.run()

        if heal_armor:
            damage_obj = Damage(
                damage_taker_actor=self,
                damage_source_actor=self,
                damage_source_action=self,
                damage_value=value,
                damage_type=DamageType.HEALING,
                damage_to_stat=StatType.PHYARMOR,
                add_threat=False,
                silent=silent,
                dont_proc=True,
            )
            damage_obj.run()

        if heal_marmor:
            damage_obj = Damage(
                damage_taker_actor=self,
                damage_source_actor=self,
                damage_source_action=self,
                damage_value=value,
                damage_type=DamageType.HEALING,
                damage_to_stat=StatType.MAGARMOR,
                add_threat=False,
                silent=silent,
                dont_proc=True,
            )
            damage_obj.run()
        self.stat_manager.hp_mp_clamp_update()
        self.set_base_threat()

    def tick(self):
        if self.status != ActorStatusType.NORMAL:
            return

        # every 60 seconds, one affliction tick passes
        if self.factory.ticks_passed % (TICKRATE * 60) == 0:
            self.finish_turn(force_cooldown=True)

        # every 1 second, one heal tick passes
        if self.factory.ticks_passed % (TICKRATE * 1) != 0:
            return
        if self.room == None:
            return
        if self.room.combat == None:
            if self.status == ActorStatusType.DEAD:
                return

        # if any debuffs then dont heal
        for val in self.affect_manager.affects.values():
            if val.dispellable and val.resisted_by != None:
                return
        #self.heal(value=self.stat_manager.stats[StatType.LVL] * 1)
        if self.stat_manager.stats[StatType.HP] < 30:
            self.heal(value = 1, heal_armor = False, heal_marmor = False)
        self.heal(value = 10, heal_hp = False)
        return
        

    def gain_exp(self, exp):
        pass

    def gain_practice_points(self, pp):
        pass

    def die(self, unload=True):
        #print(f'{self.name} dies')

        if self.ai.die() == 'DO NOT CONTINUE':
            return 'DO NOT CONTINUE'

        if self.room == None:
            systems.utils.debug_print(
                self.id,
                self.name,
                "CANT DIE BECAUSE THERE IS NO ROOM IM NOT IN A ROOM HELP!?",
            )
            return

        self.affect_manager.unload_all_affects(silent=True, forced=False)
        self.skill_manager.unload_all_cooldowns()

        
        self.status = ActorStatusType.DEAD
        
        


        sound = Audio.ENEMY_DEATH

        if type(self).__name__ == "Player":
            sound = Audio.PLAYER_DEATH
        else:
            sound = Audio.ENEMY_DEATH

        die_lines = [
            "has become a chalk outline on the ground",
            "ragdolls across the room",
            "falls over dramatically",
            "explodes",
            "crumples like paper",
            "folds like a lawn chair",
            "turns into experience points",
        ]

        die_line = random.choice(die_lines)

        tooltip_solo = f'Type "{Color.IMPORTANT}rest{Color.NORMAL}" to ressurect and return to your rest site'
        tooltip_party = f'Your party leader needs to "{Color.IMPORTANT}rest{Color.NORMAL}" to ressurect you'

        tooltip = tooltip_solo if self.party_manager.party == None else tooltip_party

        list_pretty_name_objects = [self]
        self.pretty_broadcast(
            f"{Color.BAD}#You died{Color.NORMAL}... {tooltip}",
            f"{self.id}# {Color.BAD}{die_line}{Color.NORMAL}",
            list_pretty_name_objects = list_pretty_name_objects,
            sound = sound,
            send_to = 'room'
        )

        if type(self).__name__ == 'Player':
            list_pretty_name_objects = [self]
            self.pretty_broadcast(
                f'You logged off',
                f'{self.id} {Color.BAD}{die_line}{Color.NORMAL} in {self.room.pretty_name()}{Color.NORMAL}',
                list_pretty_name_objects = list_pretty_name_objects,
                send_to = 'world_not_room'
            )

        # i need a better fix but rn i just wanna push new client man
        if self.room != None:
            if self.room.combat != None:
                if self.room.combat.current_actor == self:
                    self.room.combat.next_turn()

        if type(self).__name__ != "Player":
            if unload:
                self.unload()

    def unload(self):
        if self.room == None:
            return
            
        self.room.world.factory.delayed_functions.remove_delayed_functions_by_caller_and_tag(caller = self, tag = 'all')
        # self.ai.die()
        silent = True

        try:
            if self.room.combat != None:
                if self in self.room.combat.participants.values():
                    del self.room.combat.participants[self.id]
        except Exception as e:
            if not silent:
                systems.utils.debug_print(
                    self, "could not remove from room combat participants while unloading"
                )
                systems.utils.debug_print(e)

        try:
            del self.room.actors[self.id]
        except Exception as e:
            if not silent:
                systems.utils.debug_print(
                    self, "could not remove from room actors while unloading"
                )
                systems.utils.debug_print(e)

        try:
            self.room = None
        except Exception as e:
            if not silent:
                systems.utils.debug_print(
                    self, "could not set room to none while unloading"
                )
                systems.utils.debug_print(e)

        for i in self.inventory_manager.items.values():
            unload(i)
        for i in self.affect_manager.affects.values():
            unload(i)

        unload(self.inventory_manager.triggerable_manager)
        unload(self.quest_manager)

        to_unload = []
        for i in self.__dict__:
            to_unload.append(i)
        for i in to_unload:
            unload(i)

        
        unload(self)

        # refs = gc.get_referrers(self)
        # if refs != []:
        #    systems.utils.debug_print(f'could not unload {self}:    {refs}')

    def pretty_broadcast(self,
        line_self = '', line_others = '', 
        send_to="room", sound=None, msg_type=None,
        list_pretty_name_objects = [],
    ):
        #if len(self.room.actors) >= 10:
        #    line_others = None

        if self.room == None:
                return

        if send_to == "world_not_room":
            players = [
                proto.actor for proto in self.factory.protocols if proto.actor != None and proto.actor.room != self.room
            ]

        if send_to == "world":
            players = [
                proto.actor for proto in self.factory.protocols if proto.actor != None
            ]

        if send_to == "room":
            players = [
                actor
                for actor in self.room.actors.values()
                if type(actor).__name__ == "Player"
            ]

        if send_to == "room_not_party":
            players = []

            for i in self.room.actors.values():
                if type(i).__name__ != "Player":
                    continue
                if i == self:
                    continue
                if self.party_manager.party != None:
                    if i in self.party_manager.party.participants.values():
                        continue
                players.append(i)

        if send_to == "room_party":
            if self.party_manager.party == None:
                players = [self]
            else:
                players = self.party_manager.party.participants.values()

        # if A is following B, neither of them will broadcast to eachother, used for movement
        if send_to == "room_different_actor_to_follow":
            players = [
                actor
                for actor in self.room.actors.values()
                if (actor.party_manager.get_actor_to_follow() != self) and (self.party_manager.get_actor_to_follow() != actor)
            ]
            
        # delete duplicate entires (for example skill thats cast on yourself)
        list_pretty_name_objects = list(set(list_pretty_name_objects))

        #index = 0
        for player in players:
            #index += 1
            #if index == 10:
            #    return
            #if player.priority > 5:
            #    continue

            if player == self:
                if line_self == None:
                    continue

                custom_line = line_self
                for obj in list_pretty_name_objects:
                    if obj.id == None:
                        continue
                    custom_line = custom_line.replace(obj.id+'#Your', obj.pretty_name(player, text_override = 'Your'))
                    custom_line = custom_line.replace(obj.id+'#your', obj.pretty_name(player, text_override = 'your'))
                    custom_line = custom_line.replace(obj.id+'#You', obj.pretty_name(player, text_override = 'You'))
                    custom_line = custom_line.replace(obj.id+'#you', obj.pretty_name(player, text_override = 'you'))
                    custom_line = custom_line.replace(obj.id+'#\'s', obj.pretty_name(player, text_override = str(obj.name)+'\'s'))
                    custom_line = (custom_line).replace(f'{obj.id}#',obj.pretty_name(player, text_override = str(obj.name)))
                    #custom_line = (' '+custom_line+' ').replace(' '+obj.id+' ', ' '+obj.pretty_name(player, text_override = str(obj.name))+' ')
                    #custom_line = (custom_line).replace(obj.id,obj.pretty_name(player, text_override = str(obj.name)))
                player.send_line(f"{custom_line}", msg_type=msg_type)
                if sound != None: player.sendSound(sound)


                
            else:
                if line_others == None:
                    continue

                custom_line = line_others
                for obj in list_pretty_name_objects:
                    custom_line = custom_line.replace(obj.id+'#Your', obj.pretty_name(player, text_override = 'Your'))
                    custom_line = custom_line.replace(obj.id+'#your', obj.pretty_name(player, text_override = 'your'))
                    custom_line = custom_line.replace(obj.id+'#You', obj.pretty_name(player, text_override = 'You'))
                    custom_line = custom_line.replace(obj.id+'#you', obj.pretty_name(player, text_override = 'you'))
                    custom_line = custom_line.replace(obj.id+'#\'s', obj.pretty_name(player, text_override = str(obj.name)+'\'s'))
                    custom_line = (custom_line).replace(f'{obj.id}#',obj.pretty_name(player, text_override = str(obj.name)))
                player.send_line(f"{custom_line}", msg_type=msg_type)
                if sound != None: player.sendSound(sound)


            

        
    def simple_broadcast(
        self, 
        line_self = '', line_others = '', 
        send_to="room", sound=None, msg_type=None
    ):
        #if len(self.room.actors) >= 10:
        #    line_others = None

        if self.room == None:
            return
        
        if send_to == "world_not_room":
            players = [
                proto.actor for proto in self.factory.protocols if proto.actor != None and proto.actor.room != self.room
            ]

        if send_to == "world":
            players = [
                proto.actor for proto in self.factory.protocols if proto.actor != None
            ]

        if send_to == "room":
            players = [
                actor
                for actor in self.room.actors.values()
                if type(actor).__name__ == "Player"
            ]

        if send_to == "room_not_party":
            players = []

            for i in self.room.actors.values():
                if type(i).__name__ != "Player":
                    continue
                if i == self:
                    continue
                if self.party_manager.party != None:
                    if i in self.party_manager.party.participants.values():
                        continue
                players.append(i)

            # players = [actor for actor in self.room.actors.values() if type(actor).__name__ == 'Player' and actor.party_manager.get_party_id() != self.party_manager.get_party_id()]

        if send_to == "room_party":
            if self.party_manager.party == None:
                players = [self]
            else:
                players = self.party_manager.party.participants.values()

        # systems.utils.debug_print(players)
        for player in players:
            if player == self:
                if line_self == None:
                    continue
                player.send_line(f"{line_self}", msg_type=msg_type)
                if sound != None:
                    player.sendSound(sound)
            else:
                if line_others == None:
                    continue
                if sound != None:
                    player.sendSound(sound)
                player.send_line(f"{line_others}", msg_type=msg_type)

    def finish_turn(self, force_cooldown=False):
        # force_cooldown forces timers to go down for affects and skills
        # it should only be set to true on activities that are outside of combat
        # like passing a turn out of combat, but NOT set to true if inside of combat
        # as while you are in combat set_turn gets called on turn start, so
        # that would make all timers go down twice
        if force_cooldown:
            self.affect_manager.set_turn()
            self.skill_manager.set_turn()
            self.inventory_manager.set_turn()

        self.affect_manager.finish_turn()
        self.skill_manager.finish_turn()
        self.inventory_manager.finish_turn()

        if self.room == None:
            return
        if self.room.combat == None:
            return
        if self != self.room.combat.current_actor:
            return

        
        self.room.combat.next_turn()

    def show_prompts(self, order=None, no_predictions=False, return_gmcp=False, status = None):
        # return if received a empty list of orders
        # if order == None:
        #    return

        if type(self).__name__ == "Player":
            output = ""
            # output = f'@yellowYour turn.@normal'
            # self.send_line(output)
            par = self

            # output = par.prompt(self)+' '+par.pretty_name()+' '+par.ai.get_prediction_string(who_checks=self) + '\n'
            if order == None:
                _list = self.room.get_actors(players_first = True, status = status).values() #self.room.combat.participants.values()
            else:
                _list = order

            _list = list(_list)[:10]

            for par in _list:

                if status != None and par.status != status:
                    continue

                #if par.status == ActorStatusType.DEAD:
                #    continue

                _prompt = par.prompt(self)
                if not no_predictions:
                    _prediction = par.ai.get_prediction_string(who_checks=self)
                    _len = " " * (len(systems.utils.remove_color(_prompt)) + 1)
                else:
                    _prediction = ""

                new_line = " "  #'\n{_len}'

                if par == self:
                    #if _prediction.strip() == "":
                    #    output += _prompt + " " + "You" + f" " + _prediction + "\n"
                    #else:
                    #    output += (
                    #        _prompt + " " + "You" + f"{new_line}" + _prediction + "\n"
                    #    )
                    if _prediction.strip() == "":
                        output += _prompt + " " + par.pretty_name(identifier = self) + f" " + _prediction + "\n"
                    else:
                        output += (
                            _prompt + " " + par.pretty_name(identifier = self) + f"{new_line}" + _prediction + "\n"
                        )
                else:
                    if _prediction.strip() == "":
                        output += (
                            _prompt
                            + " "
                            + par.pretty_name(identifier = self)
                            + f" "
                            + _prediction
                            + "\n"
                        )
                    else:
                        output += (
                            _prompt
                            + " "
                            + par.pretty_name(identifier = self)
                            + f"{new_line}"
                            + _prediction
                            + "\n"
                        )
                    

            #output = output[:-1] if output.endswith("\n") else output

            if return_gmcp:
                return output

            self.send_line(output)

    def get_icon(self, who_checks):
        if type(who_checks).__name__ == "Player":
            if not who_checks.settings_manager.get_value(SETTINGS.VIEW_ASCII_ART):
                return ""

        _icon = get_icon(self)
        return _icon

    def set_turn(self):
        if self.room == None:
            return False
        if self.room.combat == None:
            return False
        
        self.affect_manager.set_turn()
        self.skill_manager.set_turn()
        self.inventory_manager.set_turn()
        
        return True

    def join_combat(self):
        self.affect_manager.join_combat()
        self.inventory_manager.set_turn()
        self.set_base_threat()
        self.ai.clear_prediction()

    def send_line(self, line, color=True, sound=None, msg_type=None):
        return
        systems.utils.debug_print(
            f"send_line called in a object class Npc function? line: {line}"
        )

    def sendSound(self, sfx):
        return
        systems.utils.debug_print(
            f"sendSound called in a object class Npc function? line: {sfx}"
        )
