import random
import uuid

from configuration.config import (
    EQUIPMENT_REFORGES,
    ITEMS,
    get_icon,
)
from configuration.constants.color import Color
from configuration.constants.item_type import ItemType
from configuration.constants.stat_type import StatType

from configuration.constants.bonus_type import BonusType
from systems.utils import REFTRACKER, get_object_parent, unload, add_godot_url_items
from systems.triggers import TriggerManager
from configuration.constants.tickrate import TICKRATE

import context
from actors.player_only_functions.settings import SETTINGS
from configuration.config import get_icon

class Item:
    def __init__(self):
        self.factory = context.FACTORY

        self.icon_id = 'eq_body'
        self.icon_scheme = '@red @red @red'
        
        if hasattr(self, 'id'):
            return
        
        self.id = str(uuid.uuid4())
        
        self.item_properties = {}

        self.premade_id = None
        self.item_type = ItemType.MISC
        self.name = "Name of item"
        self.description = "Description here"
        self.description_room = None
        self.stack = 1
        self.stack_max = 100
        self.keep = False
        self.inventory_manager = None  # the inventory manager of this item
        self.room = None
        self.new = True  # show if item is newly added to inv
        self.time_dropped_on_ground = 0

        self.ambience = None
        self.ambience_sfx = None

        # scenery stuff
        self.can_pick_up = True
        # if invisible is true, then the room wont display it in the list of items on ground
        # but if description_room is anything but false, that will still be displayed
        self.invisible = False

        # crafting
        self.crafting_recipe_ingredients = []
        self.crafting_ingredient_for = []

        self.trigger_manager = TriggerManager(self)

        REFTRACKER.add_ref(self)

    # some objects use this (corpses)
    def after_init(self):
        return

    def unload(self):
        #self.name = None
        if self.inventory_manager == None:
            unload(self)
            return
            
        if self in self.inventory_manager.items.values():
            self.inventory_manager.remove_item(self)
            
        unload(self)
        
    def can_tinker_with(self):
        if self.keep:
            #
            return False
        if self.item_type == ItemType.EQUIPMENT:
            if self.equiped:
                #
                return False

        return True

    def tick(self):
        return True
        '''
        if self.ambience == None:
            return

        self.ticks_until_ambience -= 1

        if self.ticks_until_ambience <= 0:
            self.ticks_until_ambience = random.randint(TICKRATE * 60, TICKRATE * 120)

            owner = self.inventory_manager.owner
            if get_object_parent(owner) == "Room":
                owner = owner
            else:
                owner = owner.room

            if len(owner.actors) >= 1:
                ac = random.choice(list(owner.actors.values()))
                ac.simple_broadcast(
                    self.ambience, self.ambience, sound=self.ambience_sfx
                )
        '''

    def pretty_name(self, identifier = None, rank_only=False, show_affixes=False, text_override = None):
        # if text_override is not empty, replace the name with whatever the text says
        name = self.name

        if text_override:
            name = text_override

        def get_article(word):  # chatGPT
            vowels = "aeiou"
            if word == "":
                return "a"  # fallback
            if word[0].lower() in vowels:
                return "an"
            if "the " in word.lower():
                return ""
            return "a"

        col = "@white"
        match self.item_type:
            case "misc":
                if self.crafting_ingredient_for == []:
                    col = "@white"
                else:
                    col = "@white"

            case "equipment":
                col = "@white"

            case "consumable":
                col = "@white"

        output = f"{col}{name}@normal"

        if self.item_type == ItemType.EQUIPMENT:
            reforge_id = self.get_reforge_id()
            if reforge_id in EQUIPMENT_REFORGES:
                reforge_name = EQUIPMENT_REFORGES[reforge_id]["name"]
                if reforge_name != None:
                    #output = f"@byellow{reforge_name} {col}{self.name}@normal"
                    output = f"{col}{reforge_name.lower().capitalize()} {name.lower()}@normal"

        if identifier != None:
            if identifier.ai.target == self:
                output = f'@normal(target) {output}'

        # if rank_only:
        #    if self.item_type == ItemType.EQUIPMENT:
        #        if self.rank != 0:
        #            if self.rank > 0:
        #                output = output + f' (@green+{self.rank}@normal)'
        #            else:
        #                output = output + f' (@red{self.rank}@normal)'
        #        return output
        if show_affixes:
            _equipped = False
            _kept = False
            _traded = False
            _new = False

            owner = self.inventory_manager.owner
            if get_object_parent(owner) == "Player":
                if owner.trade_manager.trade != None:
                    if (
                        self.id in owner.trade_manager.trade.offers1
                        or self.id in owner.trade_manager.trade.offers2
                    ):
                        _traded = True
            
            if self.item_type == ItemType.EQUIPMENT:
                _equipped = self.equiped

            _kept = self.keep

            _new = self.new

            _prefixes = []

            if _kept: _prefixes.append(f'{Color.ITEM_KEEP}K')
            if _equipped: _prefixes.append(f'{Color.ITEM_EQUIPPED}E')
            if _new: _prefixes.append(f'{Color.ITEM_NEW}N')
            if _traded: _prefixes.append(f'{Color.ITEM_TRADING}Trading away')
            prefix = f'@bblack({"@bblack/".join(_prefixes)}@bblack){Color.NORMAL} '

            if _prefixes == [] or show_affixes == False:
                prefix = ''

            if self.stack != 1:
                output = output + ' ' + f'x{self.stack}'


            output = prefix + '' + output
            
            if self.item_type == ItemType.EQUIPMENT:
                lvl = self.stat_manager.reqs[StatType.LVL]
                output = output + f" @bblack({lvl}Lv {self.slot.capitalize()}){Color.NORMAL}" 
            else:
                output = output + f" @bblack({ItemType.name[self.item_type]}){Color.NORMAL}" 

        output = add_godot_url_items(self, identifier, output)
            
        return output

    def to_dict(self):
        my_dict = {
            "id": self.id,
            "premade_id": self.premade_id,
            "item_type": self.item_type,
            "name": self.name,
            "description": self.description,
            "keep": self.keep,
        }
        return my_dict

    # function used to save to db
    def save(self):
        my_dict = {
            "premade_id": self.premade_id,
            "id": self.id,
            "item_type": self.item_type,
            "name": self.name,
            "description": self.description,
            "keep": self.keep,
        }
        return my_dict

    def get_icon(self, who_checks = None, center = True):
        return get_icon(obj = self, center = center)

    def identify(self, identifier=None):
        output = f"{self.pretty_name(identifier)}"
        if identifier != None: 
            if identifier.inventory_manager == self.inventory_manager:
                output += ' (in your inventory)'

            if identifier.settings_manager.get_value(SETTINGS.VIEW_ASCII_ART):
                icon = get_icon(obj = self)
                if icon != '':
                    output += '\n'+icon
        output += '\n'

        # output += get_icon(self.premade_id)

        output += f"{Color.DESCRIPTION}{self.description}{Color.NORMAL}\n"

        """
        if self.crafting_ingredient_for != []:
            output += "\n"
            output += f"Ingredient for: "
            for i in self.crafting_ingredient_for:
                output = output + ITEMS[i]["name"] + ", "

            output = output[:-2]
            output += "\n"

        if self.crafting_recipe_ingredients != []:
            output += f"Recipes: \n"
            for recipe in self.crafting_recipe_ingredients:
                for ingredient in recipe:
                    output += f"{recipe[ingredient]} {ITEMS[ingredient]['name']}, "
                output = output[:-2] + "\n"
                # output = output + str(recipe) + '\n'
            # output = output[:-2]
            output += "\n"
        """
        output = output.strip()
        self.new = False

        # just an idea im floating around but might not get implemented

        #
        return output

    def use(self, user, target):
        list_pretty_name_objects = [self, user]
        if user != target:
            user.pretty_broadcast(
                f"{user.id}#You rub {self.id}# on {target.id}#... Nothing happens.",
                f"{user.id}# rubs {self.id}# on {target.id}#... Nothing happens.",
                list_pretty_name_objects = list_pretty_name_objects
            )
        else:
            user.pretty_broadcast(
                f"{user.id}#You rub {self.id}# on yourself... Nothing happens.",
                f"{user.id}# rubs {self.id}# on themselves... Nothing happens.",
                list_pretty_name_objects = list_pretty_name_objects
            )
        return False

    # called at start of turn
    def set_turn(self):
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

    # called when exp is gained
    def gain_exp(self, exp):
        return exp

    def join_combat(self):
        return 
