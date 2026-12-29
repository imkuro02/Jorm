import random

import systems.utils
from affects.affects import Affect
from configuration.config import SKILLS
from configuration.constants.actor_status_type import ActorStatusType
#from configuration.constants.message_type import MessageType
#from configuration.constants.room_constant import RoomConstant
from configuration.constants.stat_type import StatType
from custom import loader
from skills.manager import construct_skill, check_if_skill_can_be_used#, #use_skill, get_user_skill_level_as_index
from systems.utils import REFTRACKER
from configuration.constants.color import Color
from actors.player_only_functions.settings import SETTINGS
from configuration.constants.tickrate import TICKRATE

class AI:
    def __init__(self, actor):
        self.actor = actor
        # self.target = None
        self.prediction = None
        self.prediction_override = ""
        
        # some skills can be used without ending your turn, for example most buffs
        # if this value is true, then you are allowed to use multiple skills per turn
        # if its false then your turn ends regardless
        self.can_use_skills_without_ending_turn = False
        # all AI is set to false, except player AI'

        self.target = None # used only for players 


        REFTRACKER.add_ref(self)

    def initiative(self):
        history = self.actor.fetch_combat_history()
        first_round = True
        for packet in history:
            if packet.actor_id == self.actor.id:
                first_round = False
                break

        if first_round:
            if self.actor.on_start_skills_use != None:
                skill, lvl = self.actor.on_start_skills_use.split("=")
                skill = str(skill).strip("")
                lvl = int(lvl)
                self.actor.skill_manager.learn(skill_id=skill, amount=lvl)
                self.predict_use_best_skill(skill_override=skill)
                self.use_prediction(no_checks=True)
                self.actor.skill_manager.unlearn(skill_id=skill, amount=lvl)
                #self.clear_prediction()
                self.predict_use_best_skill()
                return
        
        
        self.predict_use_best_skill()

        #roll = random.choice([0,1])
        #if roll == 0:
        #    self.clear_prediction()
        
        # debug = f'{self.actor.name}, {self.prediction_skill}, {self.prediction_target}'
        # self.actor.simple_broadcast(debug,debug)

    def die(self):
        if self.actor.on_death_skills_use != None:
            if self.actor.room.combat == None:
                return False
            if self.actor not in self.actor.room.combat.participants:
                return False
            br = f'{self.actor.id}# is dying!'
            self.actor.pretty_broadcast(br, br, list_pretty_name_objects = [self.actor])
            skill, lvl = self.actor.on_death_skills_use.split("=")

            self.actor.on_death_skills_use = None

            skill = str(skill).strip("")
            lvl = int(lvl)
            self.actor.skill_manager.learn(skill_id=skill, amount=lvl)
            self.predict_use_best_skill(skill_override=skill)
            self.use_prediction(no_checks=True)
            self.actor.skill_manager.unlearn(skill_id=skill, amount=lvl)
            self.clear_prediction()
            #return 'DO NOT CONTINUE'
        return False

    def has_prediction(self):
        if self.prediction == None:
            return False
        return True

    def override_prediction(self, prediction_string=""):
        self.prediction_override = prediction_string

    def get_prediction_string(self, who_checks):
        # return ''
        if self.prediction_override != "":
            return self.prediction_override

        aff_appends = []
        include_prediction = True
        for aff in self.actor.affect_manager.affects.values():
            # affects like stun when at 0 will not do anything but display
            # the aff is over, so when something is at 0 it wont trigger on actor turn
            # and therefor should not display
            # if aff.turns == 0:
            #    continue
            if aff.get_prediction_string_append != None:
                aff_appends.append(aff.get_prediction_string_append)
            if aff.get_prediction_string_clear == True:
                include_prediction = False

        prediction_string = ""
        if include_prediction:
            if type(self.actor).__name__ == "Player":
                # if self.actor.status == ActorStatusType.DEAD:
                #    line = random.choice(['is cooked','wont get up anytime soon','rests in peace'])
                # else:
                #    line = random.choice(['is angry','will do something maybe','will win probably','wont lose','is ready to kill'])
                # prediction_string = line
                prediction_string = ""
            else:
                if not self.has_prediction():
                    prediction_string = ""
                else:
                    prediction_string = (
                        f"(will use {self.prediction.pretty_name(identifier = who_checks)})"
                    )

                    # if self.prediction_target == self.actor:
                    #    prediction_string = f'will use {SKILLS[self.prediction_skill]["name"]}'
                    # elif self.prediction_target == who_checks:
                    #    prediction_string = f'will use {SKILLS[self.prediction_skill]["name"]} on you'
                    # else:
                    #    prediction_string = f'will use {SKILLS[self.prediction_skill]["name"]} on {self.prediction_target.pretty_name()}'
            #
            prediction_string = prediction_string + " "

        return prediction_string + f"{' + '.join(aff_appends)}"

    def get_skills(self, for_prediction=False, combat_only_skills=True):
        skills = []
        # if for prediction is true, be able to pick skills that are available NEXT TURN
        for skill_id in self.actor.skill_manager.skills:
            if combat_only_skills and not SKILLS[skill_id]["can_use_in_combat"]:
                continue
            if skill_id in self.actor.skill_manager.cooldowns:
                if (
                    for_prediction
                    and self.actor.skill_manager.cooldowns[skill_id] > 1
                ):
                    # systems.utils.debug_print('WHAT,,',self.actor.skill_manager.cooldowns[skill_id])
                    continue
                if not for_prediction:
                    # systems.utils.debug_print('not for prediction!_')
                    continue
            if self.actor.skill_manager.skills[skill_id] <= 0:
                # systems.utils.debug_print('WHAT')
                continue
            skills.append(skill_id)
        return skills

    def clear_prediction(self):
        self.prediction = None

    def use_prediction(self, no_checks=False):
        
        if self.prediction == None:
            return False

        if no_checks == False and not check_if_skill_can_be_used(self.prediction):
            return False

        self.prediction = self.actor.affect_manager.on_skill_used(self.prediction)
        self.prediction.pre_use()
        self.prediction.combat_event.run()
        self.prediction.after_use()
        self.prediction.combat_event.run()
        


        used_prediction = self.prediction
        self.clear_prediction()


        if used_prediction.dont_finish_turn:
            return True
        
        if self.can_use_skills_without_ending_turn:
            if SKILLS[used_prediction.skill_id]["end_turn"]:
                self.actor.finish_turn()
            self.predict_use_best_skill()
        else:
            self.actor.finish_turn()

        return True


    def predict_use_best_skill(
        self, offensive_only=False, for_prediction=True, skill_override=None
    ):

        if self.actor.room == None:
            return False

        if self.actor.room.combat == None:
            return False

        skills = self.get_skills(for_prediction=for_prediction, combat_only_skills=True)

        highest = None

        if skill_override != None:
            skills = [skill_override]

        for i in skills:
            skill_obj = construct_skill(i)
            if skill_obj == None:
                continue
            skill_obj = skill_obj(skill_id = i, user = self.actor)
            skill_obj.evaluation = skill_obj.evaluate()
            
            

            #systems.utils.debug_print(self.actor.name, skill_obj.id, skill_obj.evaluation)

            if skill_override == None and skill_obj.evaluation <= 0:
                continue

            skill_obj.evaluation += random.randint(0,1)

            if highest == None:
                highest = skill_obj
            if skill_obj.evaluation > highest.evaluation :
                highest = skill_obj

        if highest == None:
            return False

        self.prediction = highest
        return True
        

    def tick(self):
        if self.actor.factory.ticks_passed <= 3:
            return False

        # if none of these checks exit the loop, then that indicates this enemy is in combat
        if self.actor.room == None:
            return False

        if self.actor.status == ActorStatusType.NORMAL:
            # self.wander()
            return False

        if self.actor.room.combat == None:
            return False

        if self.actor.room.combat.current_actor != self.actor:
            return False

        #if self.actor.room.combat.time_since_turn_finished <= int(TICKRATE*1):
        #    return False

        return True


class PlayerAI(AI):
    def __init__(self, actor):
        super().__init__(actor)
        self.can_use_skills_without_ending_turn = True
        self.target = None
        self.prediction_queue = []

    def use_prediction(self, no_checks=False):
        if super().use_prediction(no_checks=no_checks):
            return True
        return False

    def die(self):
        return

    def initiative(self):
        return

    def tick(self):
        if self.actor.settings_manager.get_value(SETTINGS.AUTO_BATTLER):
            if self.actor.room.combat != None:
                if self.actor.room.combat.current_actor == self.actor:
                    if self.actor.room.combat.time_since_turn_finished >= TICKRATE*1:
                        self.predict_use_best_skill(offensive_only = True, for_prediction=False)

        if self.actor.status != ActorStatusType.FIGHTING:
            self.prediction_queue = []

        if not super().tick():
            return

        if self.prediction_queue != []:
            self.prediction = self.prediction_queue[0]
            self.prediction_queue.pop(0)

        self.use_prediction()
        self.clear_prediction()
    '''
    def tick(self):
        # early return if not in combat
        #if not super().tick():
        #    return

        
        if self.has_prediction():
            print(self.prediction)
            self.use_prediction()
        #    self.clear_prediction()

        return
    '''


class EnemyAI(AI):
    def use_prediction(self, no_checks=False):
        if super().use_prediction(no_checks=no_checks):
            return True
        list_pretty_name_objects = [self.actor]
        self.actor.pretty_broadcast(
            f"{self.actor.id}#You do nothing!", f"{self.actor.id}# does nothing!",
            list_pretty_name_objects = list_pretty_name_objects
        )
        # self.predict_use_best_skill()
        self.actor.finish_turn()
        return False

    def tick(self):
        if not super().tick():
            return False

        if self.actor.room.combat.time_since_turn_finished <= int(TICKRATE*.5):
            return False

        
        self.use_prediction()


def get_ai(ai_name):
    _ai = AI(None)
    available_ai = loader.load_custom_object(object = _ai)
    available_ai.append(PlayerAI)
    available_ai.append(EnemyAI)
    for i in available_ai:
        # print(f"{ai_name}AI", i.__name__)
        if f"{ai_name}AI" == i.__name__:
            # print(f"{ai_name}AI FOUND")
            return i
    # systems.utils.debug_print(f"cannot find {ai_name}AI, returning EnemyAI")
    return EnemyAI
