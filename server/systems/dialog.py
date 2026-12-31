import random

from configuration.constants.color import Color
from configuration.constants.stat_type import StatType
from items.manager import load_item
from systems.quest import QUEST_STATE_TYPES, ObjectiveCountProposal
from configuration.constants.room_constant import RoomConstant
from configuration.constants.audio import Audio

class Dialog:
    def __init__(self, _player, _npc, _dialog_tree, start = 'start'):
        self.player = _player
        self.npc = _npc
        self.dialog_tree = _dialog_tree

        self.current_line = start

    def send_output(self, output):

        list_pretty_name_objects = [self.npc, self.player]
        # output = output.replace('<npc>',self.npc.pretty_name().replace('<player>',self.player.pretty_name()))
        self.player.send_line(
            output.replace("<npc>", self.npc.pretty_name(identifier = self.player)).replace(
                "<player>", self.player.pretty_name(identifier = self.player)
            )
        )

    def get_valid_options(self):
        options = []
        if "options" not in self.dialog_tree[self.current_line]:
            # dont return anything if this is the last line bcuz
            # the players wont be able to access it because of end_dialog() anyway
            if self.current_line == "end":
                return options
            # options.append({'index':0, 'say': 'Bye', 'goto': 'end'})
            return options

        i = 1
        for option in self.dialog_tree[self.current_line]["options"]:
            dic = {}
            if "player_has_astleast_x_of_item_id_check" in option:
                this_option_is_good = True
                for item_check in option['player_has_astleast_x_of_item_id_check']:
                    item_id = item_check['item']
                    item_amount = item_check['amount']
                    if item_amount == 0:
                        if self.player.inventory_manager.get_stacks_of_premade_id(item_id) != 0:
                            this_option_is_good = False
                    else:
                        if not item_amount <= self.player.inventory_manager.get_stacks_of_premade_id(item_id):
                            this_option_is_good = False

                if not this_option_is_good:
                    continue

            if "quest_check" in option:
                this_option_is_good = True
                for check in option["quest_check"]:
                    quest_id = check["id"]
                    quest_state = check["state"]

                    if not "NOT" in check:
                        if (
                            not self.player.quest_manager.check_quest_state(quest_id)
                            == quest_state
                        ):
                            this_option_is_good = False
                    else:
                        if (
                            self.player.quest_manager.check_quest_state(quest_id)
                            == quest_state
                        ):
                            this_option_is_good = False

                if not this_option_is_good:
                    continue

            if "quest_objective_check" in option:
                this_option_is_good = True
                for check in option["quest_objective_check"]:
                    quest_id = check["id"]
                    quest_objective_id = check["objective_id"]
                    quest_objective_count = check["objective_count"]

                    if (
                        self.player.quest_manager.check_quest_state(quest_id)
                        == "not_started"
                    ):
                        this_option_is_good = False
                        break

                    if (
                        quest_objective_id
                        not in self.player.quest_manager.quests[quest_id].objectives
                    ):
                        this_option_is_good = False
                        break

                    if (
                        self.player.quest_manager.quests[quest_id]
                        .objectives[quest_objective_id]
                        .count
                        != quest_objective_count
                    ):
                        this_option_is_good = False
                        break

                if not "NOT" in check:
                    if not this_option_is_good:
                        continue
                else:
                    if this_option_is_good:
                        continue

            dic["index"] = i

            # this might get messy
            # godot urls for dialog are added here
            if "line" in option:
                if self.player.protocol.enabled_godot:
                    dic["line"] = f'[url={i}]'+option["line"].replace('\n','[/url]\n')
                else:
                    dic["line"] = option["line"]

            if "line_room_party" in option:
                dic["line_room_party"] = option["line_room_party"]
            if "line_room_not_party" in option:
                dic["line_room_not_party"] = option["line_room_not_party"]

            dic["goto"] = option["goto"]

            if "check_not_in_party_or_is_party_leader" in option:
                if option["check_not_in_party_or_is_party_leader"] == 0:
                    if self.player.is_not_in_party_or_is_party_leader():
                        continue
                else:
                    if not self.player.is_not_in_party_or_is_party_leader():
                        continue

            if "trade" in option:
                dic["trade"] = option["trade"]

            if "teleport_player" in option:
                dic["teleport_player"] = option["teleport_player"]

            if "quest_turn_in" in option:
                quest_ids = option["quest_turn_in"]
                #if (
                #    not self.player.quest_manager.check_quest_state(quest_id)
                #    == QUEST_STATE_TYPES.COMPLETED
                #):
                #    continue
                for quest_id in quest_ids:
                    dic["quest_turn_in"] = {"id": quest_id}
                    if "reward" in option["quest_turn_in"]:
                        dic["reward"] = option["quest_turn_in"]["reward"]
                    if "reward_exp" in option["quest_turn_in"]:
                        dic["reward_exp"] = option["quest_turn_in"]["reward_exp"]
                    if "reward_practice_points" in option["quest_turn_in"]:
                        dic["reward_practice_points"] = option["quest_turn_in"][
                            "reward_practice_points"
                        ]

            if "quest_start" in option:
                #quest_id = option["quest_start"]["id"]
                dic["quest_start"] = option["quest_start"]

            if "quest_drop" in option:
                #quest_id = option["quest_start"]["id"]
                dic["quest_drop"] = option["quest_drop"]

            if "quest_fail" in option:
                #quest_id = option["quest_start"]["id"]
                dic["quest_fail"] = option["quest_fail"]

            if "quest_objective" in option:
                # self.type =             _type               # what kind of objective this is
                # self.requirement_id =   _requirement_id     # the id of whatever is required
                # self.to_add =           _to_add             # how much to add
                requirement_id = option["quest_objective"]["requirement_id"]
                objective_count_proposal = ObjectiveCountProposal(
                    "conversation", requirement_id, 1
                )
                dic["quest_objective_count_proposal"] = objective_count_proposal

            if 'npc_leaves' in option:
                dic['npc_leaves'] = 1

            options.append(dic)

            i += 1

        # if len(options) >= 1:
        #    options.append({'index':0, 'say': 'Bye', 'goto': 'end'})
        return options

    def print_dialog(self):
        dialog_line = self.dialog_tree[self.current_line]["dialog"]

        available_dialogs = []
        for option in self.dialog_tree[self.current_line]["dialog"]:
            dic = {}
            if "player_has_astleast_x_of_item_id_check" in option:
                this_option_is_good = True
                for item_check in option['player_has_astleast_x_of_item_id_check']:
                    item_id = item_check['item']
                    item_amount = item_check['amount']
                    if item_amount == 0:
                        if self.player.inventory_manager.get_stacks_of_premade_id(item_id) != 0:
                            this_option_is_good = False
                    else:
                        if not item_amount <= self.player.inventory_manager.get_stacks_of_premade_id(item_id):
                            this_option_is_good = False

                if not this_option_is_good:
                    continue

            #if 'check_tavern_is_recall_spot' in option:
            #    _invert = 'NOT' in option['tavern_is_recall_spot']
            #    _correct = self.player.recall_site == RoomConstant.TAVERN
            #    if _correct == _invert:
            #        continue
            if 'check_tavern_is_recall_spot' in option:
                _is_true = self.player.recall_site == RoomConstant.TAVERN
                if _is_true != option['check_tavern_is_recall_spot']:
                    continue
                    

            if "quest_check" in option:
                this_option_is_good = True
                for check in option["quest_check"]:
                    quest_id = check["id"]
                    quest_state = check["state"]

                    if not "NOT" in check:
                        if (
                            not self.player.quest_manager.check_quest_state(quest_id)
                            == quest_state
                        ):
                            this_option_is_good = False
                    else:
                        if (
                            self.player.quest_manager.check_quest_state(quest_id)
                            == quest_state
                        ):
                            this_option_is_good = False

                if not this_option_is_good:
                    continue

            if "quest_objective_check" in option:
                this_option_is_good = True
                for check in option["quest_objective_check"]:
                    quest_id = check["id"]
                    quest_objective_id = check["objective_id"]
                    quest_objective_count = check["objective_count"]

                    if (
                        self.player.quest_manager.check_quest_state(quest_id)
                        == "not_started"
                    ):
                        this_option_is_good = False
                        continue

                    if (
                        quest_objective_id
                        not in self.player.quest_manager.quests[quest_id].objectives
                    ):
                        this_option_is_good = False
                        continue

                    if (
                        self.player.quest_manager.quests[quest_id]
                        .objectives[quest_objective_id]
                        .count
                        != quest_objective_count
                    ):
                        this_option_is_good = False
                        continue

                if not "NOT" in check:
                    if not this_option_is_good:
                        continue
                else:
                    if this_option_is_good:
                        continue

            if "check_not_in_party_or_is_party_leader" in option:
                if not self.actor.is_not_in_party_or_is_party_leader():
                    continue

            available_dialogs.append(option)

        # ####################################################
        _line = ''
        top_first = 'top_first' in self.dialog_tree[self.current_line]
        if available_dialogs != []:
            _line = random.choice(available_dialogs)
            if top_first:
                _line = available_dialogs[0]

        output_line = None
        output_line_room_party = None
        output_line_room_not_party = None

        if "line" in _line:
            output_line = _line["line"].strip("\n")
        if "line_room_party" in _line:
            output_line_room_party = _line["line_room_party"].strip("\n")
        if "line_room_not_party" in _line:
            output_line_room_not_party = _line["line_room_not_party"].strip("\n")

        if len(self.get_valid_options()) >= 1:
            output_line += "\n"
        for i in self.get_valid_options():
            output_line += f"{Color.NORMAL}{i['index']}: {i['line']}"

        if output_line != None:
            output_line = output_line.replace("<npc>", self.npc.pretty_name(identifier = self.player)).replace(
                "<player>", self.player.pretty_name(identifier = self.player)
            )
            self.player.send_line(output_line.strip())

        if output_line_room_party != None:
            list_pretty_name_objects = [self.npc, self.player]
            output_line_room_party = output_line_room_party.replace(
                "<npc>", self.npc.id
            ).replace("<player>", self.player.id)
            self.player.pretty_broadcast(
                None, output_line_room_party.strip(), send_to="room_party", list_pretty_name_objects = list_pretty_name_objects
            )

        if output_line_room_not_party != None:
            list_pretty_name_objects = [self.npc, self.player]
            output_line_room_not_party = output_line_room_not_party.replace(
                "<npc>", self.npc.id
            ).replace("<player>", self.player.id)
            self.player.pretty_broadcast(
                None,
                output_line_room_not_party.strip().strip(),
                send_to="room_not_party",
                list_pretty_name_objects = list_pretty_name_objects
            )
        # self.player.send_line(f'{output}')
        # ####################################################

        # if this is the end, or there is only one option
        # end dialogue
        if len(self.get_valid_options()) <= 0:
            self.end_dialog()
        if self.current_line == "end":
            self.end_dialog()

    def answer(self, line):
        try:
            line = int(line)
        except ValueError:
            line = -1

        options = self.get_valid_options()
        #self.player.send_line(f'{line <= len(options) and line >= 1}')
        if line == 0 or line == -1:
            self.end_dialog()
            self.player.send_line(f'You stop talking to {self.npc.pretty_name(identifier = self.player)}')
            return False

        if not(line <= len(options) and line >= 1):
            self.player.send_line(f'Type a valid number between 0 and {len(self.get_valid_options())}\nTyping 0 will end the conversation\nYou can leave dialog with any non numerical command')
            return True

        

        answer = None
        

        for index, option in enumerate(options):
            if line == option["index"]:
                answer = option
                break

        # return False if the answer is invalid
        # or True if answer is valid and dialog continues
        if answer == None:
            # last_index = len(options)-1
            # answer = options[last_index]
            self.end_dialog()
            return False

        # ####################################################
        # self.player.send_line('You '+answer['line'])

        output_line = None
        output_line_room_party = None
        output_line_room_not_party = None

        _line = answer
        if "line" in _line:
            output_line = "> " + _line["line"].strip("\n") + Color.NORMAL
        if "line_room_party" in _line:
            output_line_room_party = (
                "> " + _line["line_room_party"].strip("\n") + Color.NORMAL
            )
        if "line_room_not_party" in _line:
            output_line_room_not_party = (
                "> " + _line["line_room_not_party"].strip("\n") + Color.NORMAL
            )

        if output_line != None:
            output_line = output_line.replace("<npc>", self.npc.pretty_name(identifier = self.player)).replace(
                "<player>", self.player.pretty_name(identifier = self.player)
            )
            self.player.send_line(output_line.strip())
        if output_line_room_party != None:
            list_pretty_name_objects = [self.npc, self.player]
            output_line_room_party = output_line_room_party.replace(
                "<npc>", self.npc.id
            ).replace("<player>", self.player.id)
            self.player.pretty_broadcast(
                None, output_line_room_party.strip(), send_to="room_party",
                list_pretty_name_objects = list_pretty_name_objects
            )
        if output_line_room_not_party != None:
            list_pretty_name_objects = [self.npc, self.player]
            output_line_room_not_party = output_line_room_not_party.replace(
                "<npc>", self.npc.id
            ).replace("<player>", self.player.id)
            self.player.pretty_broadcast(
                None, output_line_room_not_party.strip(), send_to="room_not_party",
                list_pretty_name_objects = list_pretty_name_objects
            )
        # ####################################################

        self.current_line = answer["goto"]

        if "trade" in answer:
            escape = False
            if "give_to_player" in answer["trade"]:
                if self.player.inventory_manager.get_amount_of_free_item_slots() < len(
                    answer["trade"]["give_to_player"]
                ):
                    escape = True
            if "give_to_npc" in answer["trade"]:
                for i in answer["trade"]["give_to_npc"]:
                    if (
                        self.player.inventory_manager.get_stacks_of_premade_id(
                            i["item"]
                        )
                        < i["amount"]
                    ):
                        escape = True

            if escape:
                self.player.send_line(
                    f"{self.player.pretty_name(identifier = self.player)} either lack items to give or item slots to receive."
                )
                self.end_dialog()
                return True

            if "give_to_npc" in answer["trade"]:
                for i in answer["trade"]["give_to_npc"]:
                    removed = self.player.inventory_manager.remove_items_by_id(
                        i["item"], i["amount"]
                    )
                    if not removed:
                        self.player.send_line("Could not remove items requested")
                        self.end_dialog()
                        return True
                self.player.send_line(f"{self.player.pretty_name(identifier = self.player)} give away the items requested")

            if "give_to_player" in answer["trade"]:
                for i in answer["trade"]["give_to_player"]:
                    item = load_item(i["item"])
                    if item == None:
                        continue
                    item.stack = i["amount"]
                    self.player.inventory_manager.add_item(item, stack_items=False)
                    self.player.send_line(f"{self.player.pretty_name(identifier = self.player)} got: {item.pretty_name(identifier = self.player)}")


        if "quest_start" in answer:
            for i in answer['quest_start']:
                self.player.quest_manager.start_quest(i['id'])

        if "quest_drop" in answer:
            for i in answer['quest_drop']:
                self.player.quest_manager.drop_quest(i['id'])

        if "quest_fail" in answer:
            for i in answer['quest_fail']:
                self.player.quest_manager.quest_fail(i['id'])

        if "quest_objective_count_proposal" in answer:
            # self.print_dialog()
            
            if self.player.party_manager.party == None:
                self.player.quest_manager.propose_objective_count_addition(
                answer["quest_objective_count_proposal"]
                )
            else:
                for i in self.player.party_manager.party.participants.values():
                    i.quest_manager.propose_objective_count_addition(
                        answer["quest_objective_count_proposal"]
                    )
            # return True

        

        if "quest_turn_in" in answer:
            for _answer in answer['quest_turn_in'].values():
                if "reward" in _answer:
                    if (
                        len(_answer["reward"])
                        > self.player.inventory_manager.get_amount_of_free_item_slots()
                    ):
                        self.player.send_line(f"{self.player.pretty_name(identifier = self.player)} need more space in your inventory")
                        self.end_dialog()
                        return True

                # self.print_dialog()
                turned_in_successfully = self.player.quest_manager.turn_in_quest(
                    _answer["id"]
                )

                if turned_in_successfully:
                    self.player.send_line(
                        f"{Color.GOOD}Quest turned in{Color.NORMAL}: {self.player.quest_manager.quests[_answer['id']].name}"
                    )
                    self.player.sendSound(Audio.QUEST_TURNED_IN)

                else:
                    self.player.send_line(
                        f"{Color.BAD}Quest failed to turn in{Color.NORMAL}: {_answer['id']}"
                    )
                    self.end_dialog()
                    return True

                if "reward" in _answer:
                    for item_id in _answer["reward"]:
                        item = load_item(item_id["item"])

                        if item == None:
                            continue
                        item.stack = item_id["amount"]
                        self.player.inventory_manager.add_item(item, stack_items=True)
                        self.player.send_line(f"{self.player.pretty_name(identifier = self.player)} got: {item.pretty_name(identifier = self.player)}")

                if "reward_exp" in _answer:
                    self.player.stat_manager.stats[StatType.EXP] += _answer["reward_exp"]
                    self.player.send_line(f"{self.player.pretty_name(identifier = self.player)} got: {_answer['reward_exp']} Experience")

                if "reward_practice_points" in _answer:
                    self.player.stat_manager.stats[StatType.PP] += _answer[
                        "reward_practice_points"
                    ]
                    self.player.send_line(
                        f"{self.player.pretty_name(identifier = self.player)}got: {_answer['reward_practice_points']} Practice point"
                        + ("s" if _answer["reward_practice_points"] >= 2 else "")
                    )

        self.print_dialog()

        if "teleport_player" in answer:
            if self.player.party_manager.party == None:
                self.player.command_go(line="", room_id=answer["teleport_player"])
            else:
                self.player.party_manager.party.actor.command_go(
                    line="", room_id=answer["teleport_player"]
                )

        if "npc_leaves" in answer:
            self.npc.room.world.rooms[RoomConstant.LOADING].move_actor(self.npc)
            self.npc.die()

        return True

    def end_dialog(self):
        self.player.current_dialog = None
        return
        # self.player = None
