import random

import systems.utils
from combat.damage_event import Damage
from combat.combat_event import CombatEvent
from configuration.constants.actor_status_type import ActorStatusType
from configuration.constants.damage_type import DamageType
from configuration.constants.stat_type import StatType

class Affect:
    def __init__(
        self,
        affect_source_actor,
        affect_target_actor,
        name,
        description,
        turns,
        resisted_by=None,
        get_prediction_string_append=None,
        get_prediction_string_clear=False,
        dispellable=True,
        hidden = False,
        silent = False,
        priority = 0,

        *args, **kwargs
    ):
        # used for pretty_name and pretty_broadcast 
        self.id = 'affect_id-'+name
        
        self.affect_target_actor = affect_target_actor
        self.affect_source_actor = affect_source_actor

        self.affect_manager = self.affect_target_actor.affect_manager

        # self.affect_manager = affect_manager
        # self.affect_target_actor = self.affect_manager.actor

        self.name = name
        self.description = description
        # the armor type to resist
        self.resisted_by = resisted_by
        # get prediction string will append this text
        self.get_prediction_string_append = get_prediction_string_append
        # if this is true, the prediction string will be empty and only include affects
        self.get_prediction_string_clear = get_prediction_string_clear
        self.turns = turns

        self.dispellable = dispellable
        self.hidden = hidden
        self.silent = silent

    def pretty_name(self, identifier = None, text_override = None):
        name = self.name
        if text_override:
            name = text_override
        if self.turns <= 1:
            return f'{name}'
        return f'{name} x{self.turns}' 

    def merge_request(self, affect_to_merge):
        return False

    # def info(self):
    #    return f'{self.name:<15} {self.turns:<3} {self.description}\n'

    # called when applied
    def on_applied(self, silent = False):
        if self.resisted_by != None:
            roll = random.randint(1, 100)
            chance = 0
            if (
                self.affect_manager.actor.stat_manager.stats[StatType.MAGARMOR] <= 0
                and self.affect_manager.actor.stat_manager.stats[StatType.PHYARMOR] <= 0
            ):
                chance += 100
            elif self.affect_manager.actor.stat_manager.stats[self.resisted_by] <= 0:
                chance += 50

            if roll >= chance:
                # self.affect_manager.actor.simple_broadcast(
                #    f'You resist {self.name} (rolled {roll}/100 when need under {chance})',
                #    f'{self.affect_manager.actor.pretty_name()} resists {self.name} (rolled {roll}/100 when need under {chance})',
                # )
                list_pretty_name_objects = [self.affect_manager.actor, self]
                self.affect_manager.actor.pretty_broadcast(
                    f"{self.affect_manager.actor.id}#You resist {self.id}#",
                    f"{self.affect_manager.actor.id}# resists {self.id}#",
                    list_pretty_name_objects = list_pretty_name_objects,
                )
                self.affect_manager.pop_affect(self)
                return

        if silent:
            return

        if self.hidden:
            return

        if self.silent:
            return
            
        list_pretty_name_objects = [self.affect_manager.actor, self]
        self.affect_manager.actor.pretty_broadcast(
            f"{self.affect_manager.actor.id}#You are {self.id}#",
            f"{self.affect_manager.actor.id}# is {self.id}#",
            list_pretty_name_objects = list_pretty_name_objects
        )

    # called when effect is over
    def on_finished(self, silent=False):
        if not silent and not self.hidden and not self.silent:
            list_pretty_name_objects = [self.affect_manager.actor, self]
            self.affect_manager.actor.pretty_broadcast(
                f"{self.affect_manager.actor.id}#You are no longer {self.id}#",
                f"{self.affect_manager.actor.id}# is no longer {self.id}#",
                list_pretty_name_objects = list_pretty_name_objects
            )
        self.affect_manager.pop_affect(self)

    # called at start of turn
    def set_turn(self):
        self.turns -= 1
        pass

    # called at end of turn
    def finish_turn(self):
        pass

    # called whenever hp updates in any way
    def take_damage_before_calc(self, damage_obj):
        return damage_obj

    def take_damage_after_calc(self, damage_obj):
        return damage_obj

    def deal_damage(self, damage_obj):
        return damage_obj

    def dealt_damage(self, damage_obj):
        return damage_obj

    def join_combat(self):
        pass
    
    def on_skill_used(self, skill_object):
        return skill_object

class AffectWellRested(Affect):
    def set_turn(self):
        # only count if not dead and not in combat
        if self.affect_target_actor.status == ActorStatusType.NORMAL:
            self.turns -= 1
        pass

    def take_damage_after_calc(self, damage_obj):
        if self.affect_target_actor.status != ActorStatusType.FIGHTING:
            return damage_obj
        # print(self.affect_target_actor.room.combat.round)
        if self.affect_target_actor.room.combat.round != 2:
            return damage_obj
        if damage_obj.damage_type == DamageType.HEALING:
            return damage_obj
        damage_obj.damage_value = int(damage_obj.damage_value / 2)
        return damage_obj


# this affect takes a skill object before its ran and runs it when affect runs outta time
class AffectDelayedAction(Affect):
    def __init__(self, *args, **kwargs):
        self.skills_to_use_objects = kwargs['skills_to_use_objects']
        del kwargs['skills_to_use_objects']
        super().__init__(*args, **kwargs)

        self.get_prediction_string_append = f"will {self.skills_to_use_objects[0].pretty_name()} in {self.turns + 1} turn{'s' if self.turns > 1 else ''}"
        self.get_prediction_string_clear = True
        self.name = f'Charging {self.skills_to_use_objects[0].pretty_name()}'

    def set_turn(self):
        super().set_turn()
        self.get_prediction_string_append = f"will {self.skills_to_use_objects[0].pretty_name()} in {self.turns + 1} turn{'s' if self.turns > 1 else ''}"
        self.get_prediction_string_clear = True
        list_pretty_name_objects = [self.affect_target_actor, self.skills_to_use_objects[0]]
        self.affect_target_actor.pretty_broadcast(
            f"{self.affect_target_actor.id}#You are Charging {self.skills_to_use_objects[0].id}#",
            f"{self.affect_target_actor.id}# is Charging {self.skills_to_use_objects[0].id}#",
            list_pretty_name_objects = list_pretty_name_objects
        )
        self.affect_target_actor.finish_turn()

    def take_damage_before_calc(self, damage_obj: Damage):
        if damage_obj.damage_type not in [DamageType.HEALING, DamageType.CANCELLED]:
            # collect skills to cancel
            skills_to_cancel = []
            for i in self.skills_to_use_objects:
                skills_to_cancel.append(i)

            # reset skills to use on finished 
            self.skills_to_use_objects = []
            # finish the charging
            self.on_finished()

            # run delay use got cancelled on all cancelled skills
            for i in skills_to_cancel:
                i.delay_use_got_cancelled()
                i.combat_event.run()

            
        # return the damage object for some reason    
        return damage_obj

    def on_finished(self, silent=False):
        super().on_finished(silent)
        if self.affect_target_actor.status != ActorStatusType.FIGHTING:
            return

        for i in self.skills_to_use_objects:
            if i.other.status != ActorStatusType.FIGHTING:
                continue
            i.pre_use(no_delay=True)
            i.combat_event.run()


        self.affect_target_actor.finish_turn()

# XD stuns stunned 

class AffectStunned(Affect):
    # called at start of turn
    def __init__(self, *args, **kwargs):
        if 'priority' not in kwargs:
            kwargs['priority'] = 1
        super().__init__(*args, **kwargs)

    def set_turn(self):
        super().set_turn()
        list_pretty_name_objects = [self.affect_target_actor]
        self.affect_target_actor.pretty_broadcast(
            f"{self.affect_target_actor.id}#You are too stunned to act!",
            f"{self.affect_target_actor.id}# is too stunned to act!",
            list_pretty_name_objects = list_pretty_name_objects
        )
        self.affect_target_actor.finish_turn()

class AffectSapped(Affect):
    # called at start of turn
    def __init__(self, *args, **kwargs):
        if 'priority' not in kwargs:
            kwargs['priority'] = 1
        super().__init__(*args, **kwargs)

    def set_turn(self):
        super().set_turn()
        list_pretty_name_objects = [self.affect_target_actor]
        self.affect_target_actor.pretty_broadcast(
            f"{self.affect_target_actor.id}#You are too sapped to act!",
            f"{self.affect_target_actor.id}# is too sapped to act!",
            list_pretty_name_objects = list_pretty_name_objects
        )
        self.affect_target_actor.finish_turn()

    def take_damage_before_calc(self, damage_obj: Damage):
        if damage_obj.damage_type not in [DamageType.HEALING, DamageType.CANCELLED]:
            self.on_finished()
        return damage_obj 

class AffectPrimed(Affect):
    def __init__(self, *args, **kwargs):
        self.power = kwargs['power']
        del kwargs['power']
        super().__init__(*args, **kwargs)

    def pretty_name(self, identifier = None, text_override = None):
        name = self.name
        if text_override:
            name = text_override
        return f'{name} for {self.power} damage'

class AffectGuarding(Affect):
    def __init__(self, *args, **kwargs):
        self.heal_power = kwargs['heal_power']
        del kwargs['heal_power']
        super().__init__(*args, **kwargs)
        self.stored_damage = 0
        self.got_hit = False

    def set_turn(self):
        super().set_turn()
        
        list_pretty_name_objects = [self.affect_target_actor]
        self.affect_target_actor.pretty_broadcast(
            f"{self.affect_target_actor.id}#You are guarding and cannot act!",
            f"{self.affect_target_actor.id}# is guarding and cannot act!",
            list_pretty_name_objects = list_pretty_name_objects
        )
        self.affect_target_actor.finish_turn()

    def take_damage_before_calc(self, damage_obj: Damage):
        if (
            damage_obj.damage_type != DamageType.HEALING
            and damage_obj.damage_type != DamageType.CANCELLED
            and damage_obj.damage_type != DamageType.PURE
        ):
            self.stored_damage += damage_obj.damage_value
            damage_obj.damage_type = DamageType.CANCELLED
            # damage_obj.damage_taker_actor.room.combat.current_actor = damage_obj.damage_taker_actor
            self.got_hit = True
            if not self.affect_target_actor.skill_manager.has_skill('guardian_angel'):
                self.on_finished()
            # damage_obj.damage_taker_actor.set_turn()
        return damage_obj
        

    def on_finished(self, silent=False):
        if self.got_hit:
            if self.affect_target_actor.skill_manager.has_skill('bash'):
                affect = AffectPrimed(
                    affect_source_actor=self.affect_target_actor,
                    affect_target_actor=self.affect_target_actor,
                    name=f"Primed",
                    description=f"{self.stored_damage} damage is primed",
                    turns = 1,
                    power = self.stored_damage,
                    dispellable = True,
                )
                self.affect_target_actor.affect_manager.set_affect_object(affect)

            return super().on_finished(silent)
        else:
            power = self.heal_power
            damage_obj1 = Damage(
                damage_taker_actor=self.affect_target_actor,
                damage_source_action=self,
                combat_event=None,
                damage_source_actor=self.affect_target_actor,
                damage_value=int(
                    self.affect_target_actor.stat_manager.stats[StatType.PHYARMORMAX] * power
                ),
                damage_type=DamageType.HEALING,
                damage_to_stat=StatType.PHYARMOR,
                dont_proc = True,
            )

            damage_obj2 = Damage(
                damage_taker_actor=self.affect_target_actor,
                damage_source_action=self,
                combat_event=damage_obj1.combat_event,
                damage_source_actor=self.affect_target_actor,
                damage_value=int(
                    self.affect_target_actor.stat_manager.stats[StatType.MAGARMORMAX] * power
                ),
                damage_type=DamageType.HEALING,
                damage_to_stat=StatType.MAGARMOR,
                silent = True,
                dont_proc = True,
            )

            damage_obj1.run()
            return super().on_finished(silent)



class AffectNightmare(Affect):
    def set_turn(self):
        super().set_turn()
        list_pretty_name_objects = [self.affect_target_actor]
        self.affect_target_actor.pretty_broadcast(
            f"{self.affect_target_actor.id}#You are sleeping and cannot act!",
            f"{self.affect_target_actor.id}# is sleeping and cannot act!",
            list_pretty_name_objects = list_pretty_name_objects
        )
        self.affect_target_actor.finish_turn()

    def take_damage_after_calc(self, damage_obj: Damage):
        if (
            damage_obj.damage_type != DamageType.HEALING
            and damage_obj.damage_type != DamageType.CANCELLED
        ):
            #damage_obj.damage_taker_actor.room.combat.order.insert(
            #    0, damage_obj.damage_taker_actor
            #)
            
            # not tried yet
            #damage_obj.damage_taker_actor.ai.predict_use_best_skill()
            
            if damage_obj.damage_source_action.id != 'skill_id-brain_sap':
                damage_obj.damage_taker_actor.room.combat.current_actor = damage_obj.damage_taker_actor
                self.on_finished()
                damage_obj.damage_taker_actor.set_turn()

        return damage_obj

    def on_finished(self, silent=False):
        return super().on_finished(silent)


class Leech(Affect):
    def __init__(self, *args, **kwargs):
        self.leech_power = kwargs['leech_power']  # how much in % to reflect
        del kwargs['leech_power']
        super().__init__(*args, **kwargs)

    def dealt_damage(self, damage_obj):
        if damage_obj.damage_type != DamageType.PHYSICAL:
            return damage_obj

        if damage_obj.damage_value <= 0:
            return damage_obj

        damage_value = round(damage_obj.damage_value * self.leech_power)

        leech_heal_damage_obj = Damage(
            damage_source_actor=self.affect_target_actor,
            damage_taker_actor=self.affect_target_actor,
            damage_source_action=self,
            damage_value=damage_value,
            damage_type=DamageType.HEALING,
            combat_event=damage_obj.combat_event,
            dont_proc = True,
        )


        return damage_obj


class AffectThorns(Affect):
    def __init__(self, *args, **kwargs):
        self.damage_reflected_power = kwargs['damage_reflected_power']  # how much in % to reflect
        del kwargs['damage_reflected_power']
        super().__init__(*args, **kwargs)

    def take_damage_after_calc(self, damage_obj):
        if damage_obj.damage_type != DamageType.PHYSICAL:
            return damage_obj

        # if damage_obj.damage_value > 0:
        #    return damage_obj

        thorns_damage = Damage(
            damage_source_actor=self.affect_source_actor,
            damage_taker_actor=damage_obj.damage_source_actor,
            damage_source_action=self,
            damage_value=abs(
                int(damage_obj.damage_value * self.damage_reflected_power)
            ),
            damage_type=DamageType.PURE,
            combat_event=damage_obj.combat_event,
            dont_proc = True,
        )
        return damage_obj


class AffectArmorReduceToZero(Affect):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.armor = 0
        self.marmor = 0

    def on_applied(self, silent = False):
        super().on_applied(silent = silent)
        self.armor = self.affect_target_actor.stat_manager.stats[StatType.PHYARMOR]
        #self.affect_target_actor.stat_manager.stats[StatType.PHYARMOR] = 0
        self.marmor = self.affect_target_actor.stat_manager.stats[StatType.MAGARMOR]
        #self.affect_target_actor.stat_manager.stats[StatType.MAGARMOR] = 0

        combat_event = CombatEvent()
        damage_obj = Damage(
            damage_source_actor=self.affect_source_actor,
            damage_taker_actor=self.affect_target_actor,
            damage_source_action=self,
            damage_value=self.armor,
            damage_type=DamageType.PURE,
            damage_to_stat=StatType.PHYARMOR,
            dont_proc=True,
            combat_event = combat_event,
        )

        #damage_obj.run()

        damage_obj = Damage(
            damage_source_actor=self.affect_source_actor,
            damage_taker_actor=self.affect_target_actor,
            damage_source_action=self,
            damage_value=self.marmor,
            damage_type=DamageType.PURE,
            damage_to_stat=StatType.MAGARMOR,
            dont_proc=True,
            combat_event = combat_event,
        )

        #damage_obj.run()
        combat_event.run()

    def on_finished(self, silent=False):
        if self.affect_target_actor.status == ActorStatusType.DEAD:
            return super().on_finished(silent)

        #self.affect_target_actor.stat_manager.stats[StatType.PHYARMOR] += self.armor
        #self.affect_target_actor.stat_manager.stats[StatType.MAGARMOR] += self.marmor

        combat_event = CombatEvent()
        damage_obj = Damage(
            damage_source_actor=self.affect_source_actor,
            damage_taker_actor=self.affect_target_actor,
            damage_source_action=self,
            damage_value=self.armor,
            damage_type=DamageType.HEALING,
            damage_to_stat=StatType.PHYARMOR,
            dont_proc=True,
            combat_event = combat_event,
        )

        #damage_obj.run()

        damage_obj = Damage(
            damage_source_actor=self.affect_source_actor,
            damage_taker_actor=self.affect_target_actor,
            damage_source_action=self,
            damage_value=self.marmor,
            damage_type=DamageType.HEALING,
            damage_to_stat=StatType.MAGARMOR,
            dont_proc=True,
            combat_event = combat_event,
        )

        #damage_obj.run()
        combat_event.run()
        return super().on_finished(silent)

class AffectDisoriented(Affect):
    def take_damage_before_calc(self, damage_obj: Damage):
        if self.affect_target_actor.stat_manager.stats[StatType.PHYARMOR] <= 0:
            return damage_obj

        if damage_obj.damage_type == DamageType.PHYSICAL:
            #combat_event = CombatEvent()
            damage_obj2 = Damage(
                damage_source_actor=self.affect_source_actor,
                damage_taker_actor=self.affect_target_actor,
                damage_source_action=self,
                damage_value=damage_obj.damage_value,
                damage_type=DamageType.PURE,
                damage_to_stat=StatType.HP,
                dont_proc=True,
                combat_event = damage_obj.combat_event,
            )
            #combat_event.run()
        return damage_obj 
"""
class AffectOvercharge(Affect):
    def __init__(self, affect_source_actor, affect_target_actor, name, description, turns, bonus = 1):
        super().__init__(affect_source_actor, affect_target_actor, name, description, turns)
        self.mp_percentage_lost_damage = bonus
        self.mp_start = 0
        self.mp_end = 0

    def on_applied(self, silent = False):
        super().on_applied(silent = silent)
        self.mp_start = self.affect_source_actor.stat_manager.stats[StatType.MPMAX]
        self.affect_source_actor.stat_manager.stats[StatType.MP] = self.affect_source_actor.stat_manager.stats[StatType.MPMAX]

    def on_finished(self, silent=False):
        if self.affect_target_actor.status == ActorStatusType.DEAD:
            return super().on_finished(silent)

        self.mp_end = self.affect_source_actor.stat_manager.stats[StatType.MP]

        dmg = int((self.mp_start - self.mp_end) * self.mp_percentage_lost_damage)
        damage_obj = Damage(
            damage_source_actor = self.affect_source_actor,
            damage_taker_actor = self.affect_target_actor,
            damage_source_action = self,
            damage_value = dmg,
            damage_type = DamageType.MAGICAL
        )

        damage_obj.run()
        return super().on_finished(silent)
"""


class AffectDeflectMagic(Affect):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def take_damage_before_calc(self, damage_obj: Damage):
        if damage_obj.damage_type == DamageType.MAGICAL:
            damage_obj.damage_taker_actor = damage_obj.damage_source_actor
            damage_obj.damage_source_action = self
            damage_obj.damage_type = DamageType.PURE
        return damage_obj


class AffectEthereal(Affect):
    def __init__(self, *args, **kwargs):
        self.dmg_amp = kwargs['dmg_amp']
        del kwargs['dmg_amp']
        super().__init__(*args, **kwargs)

    def take_damage_before_calc(self, damage_obj: Damage):
        if damage_obj.damage_type == DamageType.PHYSICAL:
            damage_obj.damage_type = DamageType.CANCELLED
            list_pretty_name_objects = [damage_obj.damage_taker_actor]
            damage_obj.damage_taker_actor.pretty_broadcast(
                f"{damage_obj.damage_taker_actor.id}#You take no damage because you are ethereal",
                f"{damage_obj.damage_taker_actor.id}# takes no damage because they are ethereal",
                list_pretty_name_objects = list_pretty_name_objects
            )

        if damage_obj.damage_type == DamageType.MAGICAL:
            damage_obj.damage_value = int(damage_obj.damage_value * self.dmg_amp)

        return damage_obj

    def deal_damage(self, damage_obj: Damage):
        if damage_obj.damage_type == DamageType.PHYSICAL:
            damage_obj.damage_type = DamageType.CANCELLED
            list_pretty_name_objects = [damage_obj.damage_source_actor]
            damage_obj.damage_source_actor.pretty_broadcast(
                f"{damage_obj.damage_source_actor.id}#You cannot deal damage since you are ethereal",
                f"{damage_obj.damage_source_actor.id}# cannot deal damage since they are ethereal",
                list_pretty_name_objects = list_pretty_name_objects
            )
        return damage_obj


class AffectFlashed(Affect):
    def __init__(self, *args, **kwargs):
        self.dmg_amp = kwargs['dmg_amp']
        super().__init__(*args, **kwargs)

    def take_damage_before_calc(self, damage_obj: Damage):
        if damage_obj.damage_type == DamageType.PHYSICAL:
            damage_obj.damage_value = int(damage_obj.damage_value * self.dmg_amp)
        
        #if damage_obj.damage_type == DamageType.MAGICAL:
        #    self.turns += 2
        #if damage_obj.damage_type != DamageType.HEALING:
        #    damage_obj.damage_value += 2 * self.turns
        return damage_obj

    def deal_damage(self, damage_obj: Damage):
        if damage_obj.damage_type == DamageType.PHYSICAL:
            damage_obj.damage_type = DamageType.CANCELLED
            damage_obj.damage_value = 0
            list_pretty_name_objects = [damage_obj.damage_source_actor]
            damage_obj.damage_source_actor.pretty_broadcast(
                f"{damage_obj.damage_source_actor.id}#You cannot deal physical damage since {damage_obj.damage_source_actor.id}#you are flashed",
                f"{damage_obj.damage_source_actor.id}# cannot deal physical damage since they are flashed",
                list_pretty_name_objects = list_pretty_name_objects
            )
            self.on_finished()
        return damage_obj

class AffectBoostStat(Affect):
    def __init__(self, *args, **kwargs):
        self.stat = kwargs['stat']
        del kwargs['stat']
        self.bonus = kwargs['bonus']
        del kwargs['bonus']
        super().__init__(*args, **kwargs)
        #super().__init__(
        #    affect_source_actor, affect_target_actor, name, description, turns
        #)
        self.new_stat = 0

    def on_applied(self, silent = False):
        super().on_applied(silent = silent)
        self.new_stat = int(
            self.affect_target_actor.stat_manager.stats[self.stat] * self.bonus
        )
        # self.affect_target_actor.stat_manager.stats[self.stat] += self.new_stat
        self.affect_target_actor.stat_manager.gain_stat_points(self.stat, self.new_stat)

    def on_finished(self, silent=False):
        self.affect_target_actor.stat_manager.gain_stat_points(
            self.stat, -self.new_stat
        )
        self.affect_target_actor.stat_manager.hp_mp_clamp_update()
        return super().on_finished(silent)


class AffectStealth(Affect):
    def __init__(self, *args, **kwargs):
        self.bonus = kwargs['bonus']
        del kwargs['bonus']
        super().__init__(*args, **kwargs)
        self.new_stat = 0

    def on_applied(self, silent = False):
        super().on_applied(silent = silent)
        self.new_stat = int(
            self.affect_target_actor.stat_manager.stats[StatType.FLOW] * self.bonus
        )
        self.affect_target_actor.stat_manager.stats[StatType.FLOW] += self.new_stat

    def deal_damage(self, damage_obj: "Damage"):
        #self.on_finished(silent=False)
        #if damage_obj.damage_type != DamageType.PHYSICAL:
        #    return damage_obj

        # systems.utils.debug_print(systems.utils.get_object_parent(damage_obj.damage_source_action))
        # return damage_obj
        if systems.utils.get_object_parent(damage_obj.damage_source_action) != "Skill":
            return damage_obj

        if damage_obj.damage_source_action.skill_id != "stab":
            damage_obj.damage_value = int(damage_obj.damage_value * .5)
            return damage_obj

        damage_obj.damage_value += int(damage_obj.damage_value * self.bonus)
        return damage_obj

    def take_damage_before_calc(self, damage_obj: "Damage"):
        if damage_obj.damage_type != DamageType.HEALING:
            if damage_obj.damage_type == DamageType.PHYSICAL:
                damage_obj.damage_value -= int(damage_obj.damage_value * self.bonus)
            broken = random.randint(0,100) >= max(self.bonus * 100, 90)
            if broken:
                self.on_finished(silent=False)
        return damage_obj

    def on_finished(self, silent=False):
        self.affect_target_actor.stat_manager.stats[StatType.FLOW] -= self.new_stat
        self.affect_target_actor.stat_manager.hp_mp_clamp_update()
        return super().on_finished(silent)


class AffectBleed(Affect):
    def __init__(self, *args, **kwargs):
        self.damage = kwargs['damage']
        del kwargs['damage']
        super().__init__(*args, **kwargs)
        

    # def take_damage_after_calc(self, damage_obj):
    #    if damage_obj.damage_type == DamageType.HEALING:
    #        self.on_finished()
    #    return damage_obj

    def merge_request(self, affect_to_merge):
        # if affect_to_merge.turns > self.turns:
        # if self.damage < affect_to_merge.damage:
        #    self.damage = affect_to_merge.damage
        self.damage += affect_to_merge.damage
        self.turns = affect_to_merge.turns
        # if affect_to_merge.damage < self.damage:
        #    return False
        return True

    def set_turn(self):
        super().set_turn()
        damage_obj = Damage(
            damage_source_actor = self.affect_source_actor,
            damage_taker_actor = self.affect_target_actor,
            damage_source_action = self,
            damage_value = self.damage,
            damage_type = DamageType.PHYSICAL,
            dont_proc = True,
        )

        # self.damage = int(self.damage*0.5)

        damage_obj.run()


class AffectDOT(Affect):
    def __init__(self, *args, **kwargs):
        self.damage_value = kwargs['damage_value']
        del kwargs['damage_value']
        self.damage_type = kwargs['damage_type']
        del kwargs['damage_type']
        self.damage_to_stat = kwargs['damage_to_stat']
        del kwargs['damage_to_stat']
        super().__init__(*args, **kwargs)

    def set_turn(self):
        super().set_turn()
        damage_obj = Damage(
            damage_source_actor=self.affect_source_actor,
            damage_taker_actor=self.affect_target_actor,
            damage_source_action=self,
            damage_value=self.damage_value,
            damage_type=self.damage_type,
            damage_to_stat=self.damage_to_stat,
            dont_prc = True,
        )

        damage_obj.run()


class AffectPromise(Affect):
    # def merge_request(self, affect_to_merge):
    #    return True

    def on_applied(self, silent = False):
        super().on_applied(silent = silent)
        self.accumulated_damage = 0
        self.hp = self.affect_target_actor.stat_manager.stats[StatType.HP]
        self.pa = self.affect_target_actor.stat_manager.stats[StatType.PHYARMOR]
        self.ma = self.affect_target_actor.stat_manager.stats[StatType.MAGARMOR]

    def set_turn(self):
        super().set_turn()
        i = self.affect_target_actor
        if self.accumulated_damage >= 0:
            br = f'{i.id}#You will take {self.accumulated_damage} pure damage in {self.turns+1} turn{"s" if self.turns>1 else ""} from {self.name}'
        else:
            br = f'{i.id}#You will heal {self.accumulated_damage*-1} life in {self.turns+1} turn{"s" if self.turns>1 else ""} from {self.name}'
        i.pretty_broadcast(br,br,list_pretty_name_objects=[i, self])

    def on_finished(self, silent=False):
        super().on_finished(silent=False)
        if self.accumulated_damage <= 0:
            damage_obj = Damage(
            damage_source_actor=self.affect_target_actor,
            damage_taker_actor=self.affect_target_actor,
            damage_source_action=self,
            damage_value=self.accumulated_damage*-1,
            damage_type=DamageType.HEALING,
            dont_proc = True,
            )

            damage_obj.run()
            return

        damage_obj = Damage(
            damage_source_actor=self.affect_target_actor,
            damage_taker_actor=self.affect_target_actor,
            damage_source_action=self,
            damage_value=self.accumulated_damage,
            damage_type=DamageType.PURE,
            dont_proc = True,
        )

        damage_obj.run()

    def take_damage_after_calc(self, damage_obj):
        # self.affect_target_actor.simple_broadcast('absorbed','absorbed')
        # if self.turns <= 0:
        #    return damage_obj
        i = self.affect_target_actor
        damage_obj.damage_value = abs(damage_obj.damage_value)
        if damage_obj.damage_type == DamageType.HEALING:
            self.accumulated_damage -= damage_obj.damage_value
            br = f'{self.name} absorbs {damage_obj.damage_value} {DamageType.name[damage_obj.damage_type]}'
        elif damage_obj.damage_type != DamageType.CANCELLED:
            br = f'{self.name} absorbs {damage_obj.damage_value} {DamageType.name[damage_obj.damage_type]}'
            self.accumulated_damage += damage_obj.damage_value
        i.pretty_broadcast(br,br,list_pretty_name_objects=[i, self])

        self.affect_target_actor.stat_manager.stats[StatType.HP] = self.hp
        self.affect_target_actor.stat_manager.stats[StatType.PHYARMOR] = self.pa
        self.affect_target_actor.stat_manager.stats[StatType.MAGARMOR] = self.ma

        # out = f'accumulated damage is {self.accumulated_damage}'
        # self.affect_target_actor.simple_broadcast(out,out)

        return damage_obj

class AffectSummoner(Affect):
    def __init__(self, *args, **kwargs):
        self.summoned_actor = kwargs['summoned_actor']
        del kwargs['summoned_actor']

        self.stackable = False
        if 'stackable' in kwargs:
            self.stackable = kwargs['stackable']
            del kwargs['stackable']

        super().__init__(*args, **kwargs)
        self.summoned_actor.party_manager.actor_to_follow = self.affect_target_actor
        
    def summon_checks(self):
        if self.summoned_actor == None:
            return False
        if self.summoned_actor.status == ActorStatusType.DEAD:
            return False
        if self.summoned_actor.room == None:
            return False
        return True

    def set_turn(self):
        super().set_turn()
        if not self.summon_checks():
            self.on_finished()
            return

        """
        if self.summoned_actor.room != self.affect_target_actor.room:
            self.affect_target_actor.room.move_actor(self.summoned_actor, silent = True)
            self.summoned_actor.finish_turn(force_cooldown = True)
        """
        

    # super hacky, but basically add a seperate affect with another name 
    # this is so that multiple summons can be active at once but have different timers
    def merge_request(self, affect_to_merge):
        if affect_to_merge.stackable and self.stackable:
            affect_to_merge.name += 'I'
            self.affect_target_actor.affect_manager.set_affect_object(affect_to_merge)
            return True

    def on_finished(self,silent=False):
        super().on_finished(silent=silent)
        if not self.summon_checks():
            return
        self.summoned_actor.die()
        
    def join_combat(self):
        if self.affect_target_actor.room.combat == None:
            return
        if self.summoned_actor.room != self.affect_target_actor.room:
            return
            
        self.affect_target_actor.room.join_combat(self.summoned_actor)

class AffectAreaOfEffectDamageOnFinished(Affect):
    def set_turn(self):
        super().set_turn()
        msg = f'Detonating in... {self.turns+1}'
        self.affect_target_actor.simple_broadcast(msg, msg)

    def on_finished(self, silent = False):
        super().on_finished(silent = silent)
        if self.affect_target_actor.status == ActorStatusType.FIGHTING:
            self.turns = 0 # set turns to 0 to make sure the affect doesnt print remaining turns as that is ugly
            pars = []
            for p in self.affect_target_actor.room.combat.participants.values():
                pars.append(p)

            for actor in pars:
                if actor == self.affect_target_actor or self.affect_target_actor.party_manager.get_is_friendly(actor):
                    continue
                
                damage_obj = Damage(
                    damage_source_actor=self.affect_target_actor,
                    damage_taker_actor=actor,
                    damage_source_action=self,
                    damage_value=self.affect_target_actor.stat_manager.stats[StatType.HPMAX],
                    damage_type=DamageType.PURE,
                    dont_proc = True,
                )

                damage_obj.run()

            damage_obj = Damage(
                damage_source_actor=self.affect_target_actor,
                damage_taker_actor=self.affect_target_actor,
                damage_source_action=self,
                damage_value=self.affect_target_actor.stat_manager.stats[StatType.HPMAX],
                damage_type=DamageType.PURE,
                dont_proc = True,
            )

            damage_obj.run()


# XD Reforges


class AffectReforge(Affect):
    def __init__(self, *args, **kwargs):
        self.source_item = kwargs['source_item']
        del kwargs['source_item']
        self.reforge_variables = kwargs['reforge_variables']
        del kwargs['reforge_variables']
        super().__init__(*args, **kwargs)
        # need to double check if afflictions get messed up when unequipping shit
        # during "practice" and "skills" commands
        # import random
        # self.description = str(random.randint(0,99999))

    def merge_request(self, affect_to_merge):
        # check if has this attribute, if so then the affliction is caused by an equipment
        if hasattr(affect_to_merge, "source_item"):
            # if the items are different, dont merge but overwrite
            if self.source_item != affect_to_merge.source_item:
                return False

        # if same affliction but new one has more turns, add more turns
        if affect_to_merge.turns > self.turns:
            self.turns = affect_to_merge.turns
        return True

    # called when applied
    def on_applied(self, silent = False):
        affects = self.affect_target_actor.affect_manager.affects

        # Move this affect to the front of the dict
        if self in affects.values():
            # Remove and reinsert at the beginning
            for key, value in list(affects.items()):
                if value == self:
                    affects.pop(key)
                    # Reinsert at the front (Python 3.7+ keeps insertion order)
                    affects = {key: self, **affects}
                    break

            # Update the original dict reference
            self.affect_target_actor.affect_manager.affects = affects
        super().on_applied(silent=True)
        # systems.utils.debug_print('aff applied')

    # called when effect is over
    def on_finished(self, silent=False):
        super().on_finished(silent=True)

    # called at start of turn
    def set_turn(self):
        self.turns -= 1
        pass

    # called at end of turn
    def finish_turn(self):
        pass

    # called whenever hp updates in any way
    def take_damage_before_calc(self, damage_obj):
        return damage_obj

    def take_damage_after_calc(self, damage_obj):
        return damage_obj

    def deal_damage(self, damage_obj):
        return damage_obj

    def dealt_damage(self, damage_obj):
        return damage_obj


class ReforgeTest(AffectReforge):
    def finish_turn(self):
        pass


class ReforgeStatBonusPerItemLevel(AffectReforge):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # self.stat = self.reforge_variables['var_a']
        # self.bonus = float(self.reforge_variables['var_b'])
        # self.bonus = self.bonus * self.source_item.stat_manager.reqs[StatType.LVL]
        # self.source_item.stat_manager.reqs[self.stat] += 1 * self.bonus
        # self.source_item.stat_manager.stats[self.stat] += 1 * self.bonus

        # self.bonus = int(self.bonus * self.source_item.stat_manager.reqs[StatType.LVL])

        # 2 - 5 = -3
        # if self.affect_target_actor.stat_manager.stats[self.stat] - self.bonus <= 0:
        #    self.bonus = self.bonus - self.affect_target_actor.stat_manager.stats[self.stat]

    def on_applied(self, silent = False):
        super().on_applied(silent = silent)
        # self.affect_target_actor.stat_manager.stats[self.stat] += self.bonus

    def on_finished(self, silent=False):
        # self.affect_target_actor.stat_manager.stats[self.stat] -= self.bonus
        return super().on_finished(silent)


class ReforgePlusDamageTypeMinusDamageTypes(AffectReforge):
    def deal_damage(self, damage_obj):
        # systems.utils.debug_print(damage_obj.damage_value)
        if damage_obj.damage_type == self.reforge_variables["var_a"]:
            damage_obj.damage_value = int(
                (damage_obj.damage_value * float(self.reforge_variables["var_b"])) +1
            )
        else:
            damage_obj.damage_value = int(
                (damage_obj.damage_value * float(self.reforge_variables["var_c"])) -1
            )
        # systems.utils.debug_print(damage_obj.damage_value)
        return damage_obj


class ReforgeConvertDamageType(AffectReforge):
    def deal_damage(self, damage_obj):
        #print(self.reforge_variables["var_a"],damage_obj.damage_type)
        if 'dmg_'+self.reforge_variables["var_a"] == damage_obj.damage_type:
            damage_obj.damage_type = 'dmg_'+self.reforge_variables["var_b"]
        return damage_obj


class ReforgeSkillDamageBonus(AffectReforge):
    def deal_damage(self, damage_obj):
        if systems.utils.get_object_parent(damage_obj.damage_source_action) == "Skill":
            if (
                damage_obj.damage_source_action.skill_id
                == self.reforge_variables["var_a"]
            ):
                damage_obj.damage_value = int(
                    damage_obj.damage_value * float(self.reforge_variables["var_b"])
                )

        return damage_obj

"""

# this can make indirect healing like leech heal you for less...
class ReforgeRandomTargetBonus(AffectReforge):
    def __init__(
        self,
        affect_source_actor,
        affect_target_actor,
        name,
        description,
        turns,
        source_item=None,
        reforge_variables=None,
    ):
        super().__init__(
            affect_source_actor,
            affect_target_actor,
            name,
            description,
            turns,
            source_item=source_item,
            reforge_variables=reforge_variables,
            dispellable=dispellable,
        )
        self.target = None

    def set_turn(self):
        super().set_turn()
        if self.affect_target_actor.status != ActorStatusType.FIGHTING:
            return
        self.target = random.choice(
            list(self.affect_target_actor.room.combat.participants.values())
        )
        if self.target == self.affect_target_actor:
            self.affect_target_actor.send_line(f"You are your own target")
        else:
            self.affect_target_actor.send_line(
                f"Your target is {self.target.pretty_name()}"
            )

    def deal_damage(self, damage_obj):
        if damage_obj.damage_taker_actor == self.target:
            damage_obj.damage_value = int(
                damage_obj.damage_value * float(self.reforge_variables["var_a"])
            )
        else:
            damage_obj.damage_value = int(
                damage_obj.damage_value * float(self.reforge_variables["var_b"])
            )
        return damage_obj

# not fully working
# enemies that have spent their round do not count as targetting you
class ReforgePureDamageBonusToNonTargettingEnemies(AffectReforge):
    def __init__(self,
            affect_source_actor,
            affect_target_actor,
            name, description, turns,
            source_item = None,
            reforge_variables = None
        ):
        super().__init__(affect_source_actor, affect_target_actor, name, description, turns, source_item = source_item, reforge_variables = reforge_variables)

    def deal_damage(self, damage_obj):
        #systems.utils.debug_print('damage_obj.damage_taker_actor.ai.prediction_target == damage_obj.damage_source_actor:',damage_obj.damage_taker_actor.ai.prediction_target == damage_obj.damage_source_actor)
        if damage_obj.damage_taker_actor.ai.prediction_target != damage_obj.damage_source_actor:
            damage_obj.damage_value = int(damage_obj.damage_value * 1.1)
            damage_obj.damage_source_actor.simple_broadcast('HOLY MOLY','HOLY MOLY')
        else:
            damage_obj.damage_value = int(damage_obj.damage_value * 0.5)
            damage_obj.damage_source_actor.simple_broadcast('unHOLY MOLY','unHOLY MOLY')
        return damage_obj
"""

class ReforgeChanceDontEndTurnOnHeal(AffectReforge):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.combat_round = -1 
        self.combat_id = -1

    def dealt_damage(self, damage_obj):
        _p = self.affect_target_actor
        _c = self.affect_target_actor.room.combat


        if damage_obj.damage_type != DamageType.HEALING:
            #_p.send_line('dealt damage, but not healing')
            return damage_obj
        

        # this magic snipped of code makes sure to only try to continue once per round
        to_return = damage_obj
        if _c == None:
            return to_return
        if self.affect_target_actor not in _c.participants.values():
            return to_return
        if _c.id != self.combat_id:
            self.combat_round = -1
            self.combat_id = _c.id
        if self.combat_round == _c.round:
            return to_return
        self.combat_round = _c.round

        if systems.utils.get_object_parent(damage_obj.damage_source_action) != "Skill":
            #_p.send_line('healing not from skill')
            return damage_obj
        
        _succ = random.randint(0,100) <= float(self.reforge_variables["var_a"])*100

        if not _succ:
            #_p.send_line('roll chance failed')
            return damage_obj
        
        if damage_obj.damage_source_action.dont_finish_turn == False:
            damage_obj.damage_source_action.dont_finish_turn = True
            #_p.send_line('success, skill wont end turn')
            list_pretty_name_objects = [self.source_item]
            _p.pretty_broadcast(f'Your {self.source_item.id}# makes this turn last longer',None,list_pretty_name_objects = list_pretty_name_objects)
            return damage_obj
        


class ReforgeChanceDontEndTurnOnUseStealth(AffectReforge):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.combat_id = -1

    def on_skill_used(self, skill_obj):
        _p = self.affect_target_actor
        _c = self.affect_target_actor.room.combat
    

        if systems.utils.get_object_parent(skill_obj) != "Skill":
            return skill_obj
        
        if skill_obj.skill_id != 'stealth':
            return skill_obj

        _succ = random.randint(0,100) <= float(self.reforge_variables["var_a"])*100

        if not _succ:
            return skill_obj
        
        if skill_obj.dont_finish_turn == False:
            skill_obj.dont_finish_turn = True
            #_p.send_line('success, skill wont end turn')
            list_pretty_name_objects = [self.source_item]
            _p.pretty_broadcast(f'Your {self.source_item.id}# makes this turn last longer', None, list_pretty_name_objects = list_pretty_name_objects)
            return skill_obj

    def take_damage_before_calc(self, damage_obj):
        if damage_obj.damage_type != DamageType.HEALING:
            damage_obj.damage_value += int(damage_obj.damage_value*float(self.reforge_variables["var_b"]))
        return damage_obj

class ReforgeChanceToUseSkill(AffectReforge):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.combat_round = -1 
        self.combat_id = -1
        self.used = False

    def on_skill_used(self, skill_obj):
        _s = self.affect_source_actor
        _p = self.affect_target_actor
        _c = self.affect_target_actor.room.combat

       # this magic snipped of code makes sure to only try to continue once per round
        to_return = skill_obj
        if _c == None:
            return to_return
        if self.affect_target_actor not in _c.participants.values():
            return to_return
        if _c.id != self.combat_id:
            self.combat_round = -1
            self.combat_id = _c.id
        if self.combat_round == _c.round:
            return to_return
        self.combat_round = _c.round

        _succ = random.randint(0,100) <= float(self.reforge_variables["var_a"])*100
        if _succ:
            from skills.manager import construct_skill
            _skill_obj = construct_skill(self.reforge_variables["var_b"])
            _skill_obj = _skill_obj(skill_id = self.reforge_variables["var_b"], user = _s, other = skill_obj.other)
            br = f'{self.source_item.id}#You used {_skill_obj.id}# on {skill_obj.other.id}#'
            br2 = f'{self.source_item.id}# used {_skill_obj.id}# on {skill_obj.other.id}#'
            _s.pretty_broadcast(br, br2, list_pretty_name_objects = [self.source_item, _skill_obj, skill_obj.other])

            _skill_obj.dont_finish_turn = True
            _skill_obj.no_cooldown = True
            _skill_obj.silent_use = True
            _s.ai.prediction = _skill_obj
            _s.ai.use_prediction(no_checks=True)
        return skill_obj


