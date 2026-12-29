from actors.npcs import Npc
from configuration.constants.room_constant import RoomConstant
import copy
from configuration.config import NPCS
import random

class CustomCitizenStruckInTree(Npc):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.dialog_0 = copy.deepcopy(NPCS['event_stuck_in_tree_citizen_dialog_0']["tree"])
        self.dialog_1 = copy.deepcopy(NPCS['event_stuck_in_tree_citizen_dialog_1']["tree"])
        self.dialog_tree = self.dialog_0
        self.original_desc = self.description
        self.original_name = self.name
        self.dont_join_fights = True

    def stuck_in_tree(self):
        is_stuck = False
        for i in self.room.actors.values():
            if i.npc_id not in [self.npc_id, 'player']:
                is_stuck = True

        if is_stuck:
            self.dialog_tree = self.dialog_0
            self.description = self.original_desc + '\nThey have climbed up a tree to get away from the monsters below.'
            self.name = self.original_name.replace('Citizen','Tree Stuck Citizen')
        else:
            self.name = self.original_name.replace('Tree Stuck Citizen','Citizen')
            self.dialog_tree = self.dialog_1
            self.description = self.original_desc
        return is_stuck

    def tick(self):
        from scripts.greet_message import greet_message
        if self.stuck_in_tree():
            greet_message(
                self = self, 
                message = f'{self.id}# yells "hey over here! im stuck in the tree!"',
            )
        else:
            greet_message(
                self = self, 
                message = f'{self.id}# nods at you',
            )

    def talk_to(self, talker, start = 'start'):
        self.stuck_in_tree()
            
        super().talk_to(talker, start = start)

#event_stuck_in_tree_citizen_dialog_1
#tree = copy.deepcopy(NPCS[npc_id]["tree"])