import uuid

from configuration.config import SKILLS
from configuration.constants.item_type import ItemType
from items.misc import Item
from skills.manager import get_skills, construct_skill #use_skill_from_consumable, 
from systems.utils import get_object_parent
from items.manager import load_item
from configuration.constants.audio import Audio

class Consumable(Item):
    def __init__(self):
        super().__init__()
        if hasattr(self, 'skills'):
            return

        #self.skill_id = None
        #self.skill_level = 0
        self.skills = {}
            
        self.item_type = ItemType.CONSUMABLE
        self.stack_max = 1

        # if true, delete one stack when consumed
        self.item_del_on_use = True
        # if not none, add one of premade_id item to inv
        self.item_add_on_use = None

        self.sounds = {
            'eat': Audio.EAT,
            'drink': Audio.DRINK,
        }

    def identify(self, identifier=None):
        output = super().identify(identifier)

        id_to_name, name_to_id = get_skills()
        
        skills_to_use = ''
        for s in self.skills:
            skills_to_use += f'{SKILLS[s]["name"]} {self.skills[s]["skill_lv"]}\n'
        
        if skills_to_use != '':
            output += f"\nContents:\n{skills_to_use}"
            if self.trigger_manager.triggers != {}:
                output2 = ''
                for i in self.trigger_manager.triggers:
                    if self.trigger_manager.triggers[i]['trigger_action'].__name__ == 'trigger_consume':
                        output2 += f'{i} '

            if output2 != '':
                output +='Can be consumed with: '+output2
        return output


    def to_dict(self):
        my_dict = {"skills": self.skill_manager.skills} | super().to_dict()

        return my_dict


    def trigger_consume(self, player, line):
        if len(line.split())<=1:
            return False

        old_line = line
        items = player.get_item(line = " ".join(line.split()[1:]).strip(), search_mode='self_and_room')
        
        if items == None:
            return False

        if items[0] not in player.inventory_manager.items.values():
            attempting_var = 'can_'+old_line.split()[0]
            attempting = old_line.split()[0]
            player.send_line(f'{items[0].pretty_name(identifier = player)} must be in your inventory for you to {attempting} it.')
            return True
            

        if items[0] == self:
            attempting_var = 'can_'+old_line.split()[0]
            attempting = old_line.split()[0]

            self.new = False

            sound = self.sounds.get(attempting, None)

            list_pretty_name_objects = [self, player]
            
            player.pretty_broadcast(
                f'{player.id}#You {attempting} the {self.id}#', 
                f'{player.id}# {attempting}s the {self.id}#', 
                list_pretty_name_objects = list_pretty_name_objects,
                sound = sound)

            self.use(player, player)
            player.finish_turn()
            return True

    def use(self, user, target):
        if get_object_parent(target) != "Actor":
            super().use(user, target)
            return

        # do these checks if the user is attempting to use the item on something else
        if user is not target:
            return
        
        combat_event = CombatEvent()
        for skill in self.skills.values():
            skill_obj = construct_skill(skill['skill_id'])(skill_id = skill['skill_id'], user = user)
            skill_obj.users_skill_level = skill['skill_lv']
            skill_obj.name = self.name
            skill_obj.other = user
            skill_obj.no_cooldown = True
            skill_obj.silent_use = True
            skill_obj.combat_event = combat_event
            skill_obj.use()
        combat_event.run()

        #user.inventory_manager.remove_item(self, stack=1)


        if self.item_del_on_use != 0:
            user.inventory_manager.remove_item(self, 1)

        if self.item_add_on_use != None:
            item_add_on_use = load_item(self.item_add_on_use)
            user.inventory_manager.add_item(item_add_on_use)

        return True

from combat.combat_event import CombatEvent