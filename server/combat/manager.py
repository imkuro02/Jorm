import random

import systems.utils
from combat.combat_event import CombatEvent
from combat.damage_event import Damage
from configuration.config import SKILLS
from configuration.constants.actor_status_type import ActorStatusType
from configuration.constants.message_type import MessageType
from configuration.constants.color import Color
#from configuration.constants.damage_type import DamageType
from configuration.constants.stat_type import StatType
from systems.utils import unload
from systems.utils import REFTRACKER, unload
from copy import deepcopy
from configuration.constants.tickrate import TICKRATE
import uuid

class CombatHistoryPacket:
    def __init__(self, skill_object):
        REFTRACKER.add_ref(self)
        actor = skill_object.user
        self.actor_id =        actor.id
        self.combat =          actor.room.combat
        self.skill_id =        skill_object.skill_id
        self.target_id =       skill_object.other
        self.round =           deepcopy(int(self.combat.round))

class CombatHistory:
    def __init__(self, combat):
        self.combat = combat
        self.history = []

    def add_to_combat_history(self, skill_object):
        #print('appended')
        self.history.append(CombatHistoryPacket(skill_object))
        #msg = str(self.history)
        #self.combat.current_actor.simple_broadcast(msg,msg)

    def fetch_combat_history(self):
        #print('fetched', len(self.history))
        return self.history

class Combat:
    def __init__(self, room, participants):
        systems.utils.debug_print("combat started")

        REFTRACKER.add_ref(self)
        self.id = str(uuid.uuid4())
        room.combat = self
        self.room = room
        self.participants = {}
        self.order = []
        self.current_actor = None
        self.time_since_turn_finished = 0
        self.round = 0
        self.turn = 0
        self.combat_active = True
        self.combat_history = CombatHistory(self)

        # if this is true, actors only see others as friendly / allies when sharing a party id
        self.pvp = False

        #self.participants = participants
        for p in participants.values():
            self.add_participant(p)
            
        # reset threat
        for p in self.participants.values():
            #self.add_participant(p)
            if type(p).__name__ == "Player":
                pass
            else:
                pass
                #p.set_base_threat()
                #p.stat_manager.stats[StatType.INITIATIVE] = 0
                #for skill_id in p.skill_manager.skills:
                #    cool = SKILLS[skill_id]["script_values"]["cooldown"][0] - 1
                #    p.skill_manager.add_cooldown(skill_id, cool)
                # p.predict_use_best_skill()
            #p.ai.clear_prediction()

        for p in self.room.actors.values():
            if type(p).__name__ == "Player":
                p.send_line(f"{Color.COMBAT_IMPORTANT}A fight has started!{Color.BACK}")

    def add_to_combat_history(self, actor):
        self.combat_history.add_to_combat_history(actor)

    def unload(self):
        for p in self.participants.values():
            p.ai.clear_prediction()
        self.room.combat = None
        for i in self.combat_history.history:
            unload(i)
        unload(self.combat_history)
        unload(self)

    def add_participant(self, participant):
        participant.status = ActorStatusType.FIGHTING
        participant.join_combat()

        if participant.id in self.participants:
            return  # already participating in combat
        self.participants[participant.id] = participant
        list_pretty_name_objects = [participant]
        participant.pretty_broadcast(
            f"{participant.id}#You join the combat",
            f"{participant.id}# joins the combat",
            list_pretty_name_objects = list_pretty_name_objects
        )
        # reset threat to 0 at start of combat
        #participant.set_base_threat()
        #participant.ai.clear_prediction()
        

    def tick(self):
        
            
        if self.current_actor == None:
            return

        self.time_since_turn_finished += 1

        participating_parties = []
        for i in self.participants.values():
            if (
                i.status == ActorStatusType.FIGHTING
                and i.party_manager.get_party_id() not in participating_parties
            ):
                participating_parties.append(i.party_manager.get_party_id())

        if len(participating_parties) <= 1:
            self.combat_over()
            return
        # if len(self.participants) == 0:
        #    self.combat_over()
        #    return

        # systems.utils.debug_print(self.time_since_turn_finished, len(self.participants))
        if self.time_since_turn_finished == TICKRATE * 20:
            if type(self.current_actor).__name__ == "Player":
                self.current_actor.simple_broadcast(
                    "@yellowYour turn is over in 10 seconds.@normal",
                    f"{self.current_actor.name}'s turn is over in 10 seconds.",
                )

        if self.time_since_turn_finished >= TICKRATE * 30:
            if type(self.current_actor).__name__ == "Player":
                self.current_actor.simple_broadcast(
                    "@yellowYou missed your turn.@normal",
                    f"{self.current_actor.name} missed their turn.",
                )

            self.time_since_turn_finished = 0
            self.next_turn()

        """
        team1_died = True
        team2_died = True
        for i in self.participants.values():
            if i.status != 'dead' and type(i).__name__ == "Player":
                team1_died = False
            if i.status != 'dead' and type(i).__name__ == "Enemy":
                team2_died = False
            i.tick()
        """
        participants = []
        for i in self.participants.values():
            if i.room != self.room:
                continue
            participants.append(i)

        #for i in participants:
        #    if i in self.participants.values():
        #        i.tick()
        #    else:
        #        systems.utils.debug_print(
        #            f"combat manager cannot find participant: {i} is not here"
        #        )

        # if team1_died or team2_died:
        #    self.combat_over()

        # if self.current_actor.room != self.room:

        if self.current_actor not in self.participants.values():
            systems.utils.debug_print(self.current_actor, "not here")
            self.next_turn()
            return

        if self.current_actor.status == ActorStatusType.NORMAL:
            systems.utils.debug_print(self.current_actor.name, "removed from combat")
            if self.current_actor.id in self.participants:
                # self.participants[self.current_actor.id].status = ActorStatusType.NORMAL
                del self.participants[self.current_actor.id]
            self.next_turn()
            return

        if self.current_actor.status == ActorStatusType.DEAD:
            self.next_turn()
            return

    def combat_over(self):
        if self.combat_active:
            self.combat_active = False
        else:
            self.combat_active = False
            return

        

        participants = list(self.participants.values()).copy() 
        #for i in self.participants.values():
        #   participants.append(i)
        
        for i in participants:
            if i.status != ActorStatusType.DEAD and i.reset_stats_after_combat == True:
                i.stat_manager.stats[StatType.HP] = 9999999999999
                # i.heal(value = 99999)
                i.skill_manager.unload_all_cooldowns()
                i.affect_manager.unload_all_affects()
                i.heal(value=99999)
            

            if (self.pvp
            and i.status == ActorStatusType.DEAD):
                i.stat_manager.stats[StatType.HP] = 1
                i.status = ActorStatusType.NORMAL
                i.send_line('The duel is over, and you get up again')

            if i.party_manager.party != None:
                one_alive = False
                for par in i.party_manager.party.participants.values():
                    if par.status != ActorStatusType.DEAD:
                        one_alive = True
                if one_alive:
                    for par in i.party_manager.party.participants.values():
                        if i.status == ActorStatusType.DEAD:
                            i.stat_manager.stats[StatType.HP] = 1
                            i.status = ActorStatusType.NORMAL
                            i.send_line('A party member helps you get up')

                # if one_alive and self.round:
                #    if i.status == ActorStatusType.DEAD:
                #        i.stat_manager.stats[StatType.HP] = 1
                #        i.simple_broadcast(f'You get up again.', f'{i.pretty_name()} gets up again.')
                #        i.status = ActorStatusType.NORMAL
                #        i.affect_manager.unload_all_affects(forced = False)
                #        #i.set_turn()

            if i.status != ActorStatusType.DEAD:
                i.status = ActorStatusType.NORMAL
                # threat = i.stat_manager.stats[StatType.THREAT]
                # threat = int(threat/2)
                # i.heal(value = threat, silent = True)
                # i.heal(heal_hp = False, heal_mp = False, value = 10000, silent = True)

        self.room.combat = None
        systems.utils.debug_print("combat over")

        for i in self.room.actors.values():
            if type(i).__name__ != "Player":
                continue
            i.send_line("@yellowCombat over!@normal")
        for i in self.participants.values():
            if type(i).__name__ != "Player":
                continue
            from actors.player_only_functions.settings import SETTINGS
            if i.settings_manager.get_value(SETTINGS.VIEW_ASCII_ART_COMBAT):
                i.send_line('\n'.join(i.get_packed_icons()))
        # self.unload()

    def next_turn(self):
        # systems.utils.debug_print('next turn', self.turn)
        actors = []
        for actor in self.participants.values():
            actors.append(actor)
        for actor in actors:
            if actor.status == ActorStatusType.DEAD:
                continue
            actor.stat_manager.hp_mp_clamp_update()

        participating_parties = []
        for i in self.participants.values():
            if not self.pvp:
                if (
                    i.status == ActorStatusType.FIGHTING
                    and i.party_manager.get_faction_id() not in participating_parties
                ):
                    participating_parties.append(i.party_manager.get_faction_id())
            else:
                if (
                    i.status == ActorStatusType.FIGHTING
                    and i.party_manager.get_party_id() not in participating_parties
                ):
                    participating_parties.append(i.party_manager.get_party_id())

        if len(participating_parties) <= 1:

            # this is exclusively here in cases where an enemy
            # kills themselves on their turn start instantly
            # if i remove this check, then they will display
            # as alive on the combat over screen, because they didnt die yet? 
            # idk
            if self.time_since_turn_finished > 1 or self.turn <= 0:
                self.combat_over()

            # self.combat_over()
            return

        # systems.utils.debug_print(participating_parties)
        # if len(participating_parties) <= 1 and self.turn >= 1:
        #   self.combat_over()
        #   return

        self.time_since_turn_finished = 0
        if len(self.order) == 0:
            self.initiative()
            return

        if self.order[0].status == ActorStatusType.DEAD:
            self.order.pop(0)
            self.next_turn()
            return

        self.current_actor = self.order[0]
        self.order.pop(0)

        if self.current_actor.room != self.room:
            self.next_turn()
            return

        self.current_actor.set_turn()
        self.turn += 1

    def initiative(self):
        show_turns_and_stuff = True
        show_prompts_and_stuff = False

        for i in self.participants.values():
            if i.status != ActorStatusType.DEAD:
                self.order.append(i)
        self.order.sort(
            key=lambda x: random.randint(0, x.stat_manager.stats[StatType.FLOW]),
            reverse=True,
        )

        if self.order == []:
            self.combat_over()
            return


        # this whole thing is weird
        order = ""
        list_pretty_name_objects = []
        if show_turns_and_stuff:
            for par in self.participants.values():
                if type(par).__name__ != "Player":
                    continue
                for i in self.order:
                    order = order + i.id+'#' + " -> "
                    list_pretty_name_objects.append(i)
                
                # par.send_line(('#'*80)+'\n'+order)
                
                order = (
                    '\n' +
                    f"{Color.COMBAT_TURN}ROUND {self.round+1}...{Color.NORMAL} "
                    + "".join(order.rsplit(" -> ", 1)) 
                )
                par.pretty_broadcast(order, order, list_pretty_name_objects = list_pretty_name_objects, msg_type = [MessageType.COMBAT])
                break

        for i in self.order:
            if i.room != self.room:
                continue
            i.status = ActorStatusType.FIGHTING

        # if len(self.order) == 0:
        #    self.combat_over()
        #    return

        # only add predictions at the very first round of combat
        # after that predictions get rolled after turn end
        for par in self.participants.values():
            par.ai.initiative()

            # par.ai.predict_use_best_skill()
        if show_prompts_and_stuff:
            for par in self.participants.values():
                par.show_prompts(self.participants.values())
                par.send_line("")

        self.round += 1
        
        self.next_turn()
        # self.current_actor = self.order[0]
        # self.current_actor.set_turn()
