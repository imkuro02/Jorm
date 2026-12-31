import random

import systems.utils
from configuration.config import ENEMIES, ITEMS, NPCS, QUESTS
from configuration.constants.color import Color
from configuration.constants.stat_type import StatType
from configuration.constants.audio import Audio

from items.manager import load_item
from systems.utils import unload

class OBJECTIVE_TYPES:
    KILL_X = "kill_x"  # kill x amount of mobs
    COLLECT_X = "collect_x"  # collect x amount of y items
    CONVERSATION = "conversation"  # npcs can trigger this upon correct dialogue
    TURNED_IN = "turned_in"  # whether this quest has been turned_in or not
    FAILED = 'failed'

class QUEST_STATE_TYPES:
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    TURNED_IN = "turned_in"
    NOT_STARTED = "not_started"
    FAILED = "failed"

class QuestManager:
    def __init__(self, actor):
        self.actor = actor
        self.quests = {}

    def unload(self):
        self.actor = None
        self.quests = {}
        unload(self)

    def get_quest_id_from_quest_name(self, quest_name):
        quest_id = None

        if len(self.quests) == 0:
            return quest_id

        quest_name = systems.utils.match_word(
            quest_name, [quest.name for quest in self.quests.values()]
        )

        for quest in self.quests.values():
            if quest.name == quest_name:
                quest_id = quest.id
                break

        return quest_id

    def fail(self, quest_name):
        quest_id = self.get_quest_id_from_quest_name(quest_name)

        if quest_id not in self.quests:
            return False

        proposal = ObjectiveCountProposal(
            OBJECTIVE_TYPES.FAILED, OBJECTIVE_TYPES.FAILED, 1
        )
        proposal_accepted = self.quests[quest_id].propose_objective_count_addition(
            proposal
        )

    def quest_fail(self, quest_id):
        if quest_id not in self.quests:
            return False

        proposal = ObjectiveCountProposal(
            OBJECTIVE_TYPES.FAILED, OBJECTIVE_TYPES.FAILED, 1
        )
        proposal_accepted = self.quests[quest_id].propose_objective_count_addition(
            proposal
        )

    def drop(self, quest_name):
        quest_id = self.get_quest_id_from_quest_name(quest_name)
        if quest_id == None:
            self.actor.send_line("Drop what quest?")
            return

        self.actor.send_line(f"{Color.BAD}Quest failed{Color.NORMAL}: {self.quests[quest_id].name}")
        #self.actor.send_line(f"You drop {self.quests[quest_id].name}")
        del self.quests[quest_id]

    def drop_quest(self, quest_id):
        if quest_id not in self.quests:
            return
        self.actor.send_line(f"{Color.BAD}Quest failed{Color.NORMAL}: {self.quests[quest_id].name}")
        #self.actor.send_line(f"You drop {self.quests[quest_id].name}")
        del self.quests[quest_id]

    def check_quest_state(self, quest_id):
        if quest_id not in self.quests:
            return QUEST_STATE_TYPES.NOT_STARTED
        return self.quests[quest_id].get_state()

    def turn_in_quest(self, quest_id):
        if quest_id not in self.quests:
            #self.actor.send_line("You can't turn in a quest you dont have")
            return False

        proposal = ObjectiveCountProposal(
            OBJECTIVE_TYPES.TURNED_IN, OBJECTIVE_TYPES.TURNED_IN, 1
        )
        proposal_accepted = self.quests[quest_id].propose_objective_count_addition(
            proposal
        )

        # turn in quest items
        if proposal_accepted:
            items = {}

            for item in self.actor.inventory_manager.items.values():
                items[item.id] = item

            for objective in self.quests[quest_id].objectives.values():
                if objective.type != OBJECTIVE_TYPES.COLLECT_X:
                    continue

                stacks_to_remove = objective.goal
                removed = self.actor.inventory_manager.remove_items_by_id(
                    objective.requirement_id, stacks_to_remove
                )


                if not removed:
                    # if failed to remove quest items, reset it again
                    proposal = ObjectiveCountProposal(
                        OBJECTIVE_TYPES.TURNED_IN, OBJECTIVE_TYPES.TURNED_IN, -1
                    )
                    proposal_accepted = self.quests[
                        quest_id
                    ].propose_objective_count_addition(proposal)
                    return False

        return True

    def start_quest(self, quest_id, silent=False):
        # if quest is already in your quests, skip and throw an error
        # unless its a daily quest, then delete that quest
        # and create new daily quest
        if quest_id in self.quests:
            if quest_id != "daily_quest":
                if not silent:
                    self.actor.send_line("You already have this quest")
                return False
            else:
                # remove daily_quest so it can be re-added
                del self.quests[quest_id]

        quest = create_quest(quest_id, self.actor)
        if quest == None:
            self.actor.send_line(
                f'{Color.BAD}Error starting quest{Color.NORMAL}: "{quest_id}"'
            )
            return False

        quest.quest_manager = self
        for objective in quest.objectives.values():
            objective.quest_manager = self

        self.quests[quest_id] = quest
        if silent == False:
            self.actor.send_line(f"{Color.GOOD}New quest{Color.NORMAL}: {quest.name}")
            self.actor.sendSound(Audio.QUEST_STARTED)
            # self.view(quest.name)
        self.actor.inventory_manager.count_quest_items()

        return True  # if quest was started succesfully

    def view(self, quest_name):
        if len(self.quests) == 0:
            self.actor.send_line("You got no quests")
            return

        quest_id = self.get_quest_id_from_quest_name(quest_name)
        if quest_id == None:
            self.send_line("View what quest?")
            return

        quest_view = self.quests[quest_id].view()
        self.actor.send_line(quest_view)
        # for objective in self.quests[quest_id].objectives.values():
        #    self.actor.send_line(objective.__dict__)

    def check_for_quest_completion(self, quest_id):
        if quest_id not in self.quests:
            return False
        if not self.quests[quest_id].is_completed():
            return False
        return True

    def propose_objective_count_addition(
        self, objective_count_proposal: "ObjectiveCountProposal"
    ):
        proposal_accepted = False
        for quest in self.quests.values():
            if quest.objectives[OBJECTIVE_TYPES.TURNED_IN].is_completed():
                continue
            proposal_accepted = quest.propose_objective_count_addition(
                objective_count_proposal
            )
            if proposal_accepted:
                break
        return proposal_accepted


class Quest:
    def __init__(self, _id, _name, _description):
        self.id = _id
        self.quest_manager = None
        self.name = _name
        self.description = _description
        self.objectives = {}

    def view(self):
        output = ""
        output += f"{Color.IMPORTANT}" + self.name + f"{Color.NORMAL}" + "\n"
        if 'in_progress' in self.description:
            output += (
                f"{Color.DESC_QUEST}"
                + self.description["in_progress"]
                + f"{Color.NORMAL}\n"
            )
        if self.is_completed() and not self.is_turned_in():
            if 'completed' in self.description:
                output += (
                    f"{Color.DESC_QUEST}"
                    + self.description["completed"]
                    + f"{Color.NORMAL}\n"
                )
        if self.is_turned_in():
            if 'completed' in self.description:
                output += (
                    f"{Color.DESC_QUEST}"
                    + self.description["completed"]
                    + f"{Color.NORMAL}\n"
                )
            if 'turned_in' in self.description:
                output += (
                    f"{Color.DESC_QUEST}"
                    + self.description["turned_in"]
                    + f"{Color.NORMAL}\n"
                )

        for objective in self.objectives.values():
            # systems.utils.debug_print(objective.__dict__)
            if objective.type == OBJECTIVE_TYPES.TURNED_IN:
                continue

            if objective.hidden_objective_forever:
                continue

            if not self.objectives[OBJECTIVE_TYPES.TURNED_IN].is_completed():
                if (
                    not objective.hidden_objective_until_completed
                    or objective.count >= objective.goal
                ):
                    match objective.type:
                        case OBJECTIVE_TYPES.KILL_X:
                            enemy_name = ENEMIES[objective.requirement_id]["name"]
                            output += (
                                f"{objective.name}; Kill {Color.IMPORTANT}{enemy_name}{Color.NORMAL}: {objective.count}/{objective.goal}"
                                + "\n"
                            )
                        case OBJECTIVE_TYPES.COLLECT_X:
                            enemy_name = ITEMS[objective.requirement_id]["name"]
                            output += (
                                f"{objective.name}; Collect {Color.IMPORTANT}{enemy_name}{Color.NORMAL}: {objective.count}/{objective.goal}"
                                + "\n"
                            )
                        case OBJECTIVE_TYPES.CONVERSATION:
                            # npc = NPCS[objective.requirement_id]['name']
                            output += (
                                f"{objective.name}: {f'{Color.GOOD}Completed{Color.NORMAL}' if objective.count >= objective.goal else f'{Color.IMPORTANT}In Progress{Color.NORMAL}'}"
                                + "\n"
                            )
                else:
                    pass
                    output += f"{objective.name}; Uknown Objective\n"

        output += "Quest state: " + self.get_state(as_string=True) + ""
        return output

    def get_state(self, as_string=False):
        if self.objectives[OBJECTIVE_TYPES.FAILED].is_completed():
            if as_string:
                return f"{Color.BAD}Failed{Color.NORMAL}"
            else:
                return QUEST_STATE_TYPES.FAILED

        if as_string:
            if self.objectives[OBJECTIVE_TYPES.TURNED_IN].is_completed():
                return f"{Color.GOOD}Turned in{Color.NORMAL}"
            if self.is_completed():
                return f"{Color.GOOD}Completed{Color.NORMAL}"
            return f"{Color.IMPORTANT}In Progress{Color.NORMAL}"
        else:
            if self.objectives[OBJECTIVE_TYPES.TURNED_IN].is_completed():
                return QUEST_STATE_TYPES.TURNED_IN
            if self.is_completed():
                return QUEST_STATE_TYPES.COMPLETED
            return QUEST_STATE_TYPES.IN_PROGRESS

    def get_progress_percentage(self):
        count = 0
        goal = 0
        for objective in self.objectives.values():
            if objective.type == OBJECTIVE_TYPES.TURNED_IN:
                continue
            _count = objective.count
            _goal = objective.goal
            if _count > _goal:
                _count = _goal
            count += _count
            goal += _goal

        if goal == 0:
            return "ERROR"
        return int((count / goal) * 100)

    def is_turned_in(self):
        if self.objectives[OBJECTIVE_TYPES.TURNED_IN].is_completed():
            return True
        return False

    def is_completed(self):
        for objective in self.objectives.values():
            if objective.type == OBJECTIVE_TYPES.TURNED_IN:
                continue
            if objective.type == OBJECTIVE_TYPES.FAILED:
                continue
            if not objective.is_completed():
                return False
        return True

    def propose_objective_count_addition(
        self, objective_count_proposal: "ObjectiveCountProposal"
    ):
        proposal_accepted = False
        for objective in self.objectives.values():
            completed = objective.is_completed()
            proposal_accepted = objective.propose_objective_count_addition(
                objective_count_proposal
            )
            if (
                completed == False
                and objective.is_completed()
                and objective.type != OBJECTIVE_TYPES.TURNED_IN 
                and objective.type != OBJECTIVE_TYPES.FAILED 
            ):
                # this is buggy cuz it displays quest completed BEFORE stuff actually happnes
                # like before loot is displayed as picked up for example
                self.quest_manager.actor.send_line(
                    f"{Color.GOOD}Task completed{Color.BACK}: {objective.name}"
                )
                if self.is_completed():
                    self.quest_manager.actor.send_line(
                        f"{Color.GOOD}Quest completed{Color.BACK}: {QUESTS[objective.quest_id]['name']}"
                    )
                    self.quest_manager.actor.sendSound(Audio.QUEST_STARTED)

                    
            if proposal_accepted:
                break

        return proposal_accepted

    def add_objective(self, objective: "Objective"):
        objective.manager = self.quest_manager
        self.objectives[objective.name] = objective


# this is the object killing, or ooting items, will create, and send to players quest managers
# to see if any quests can go up in objective_count
class ObjectiveCountProposal:
    def __init__(self, _type, _requirement_id, _to_add=1):
        self.type = _type  # what kind of objective this is
        self.requirement_id = _requirement_id  # the id of whatever is required
        self.to_add = _to_add  # how much to add


# a singular objective of a quest
class Objective:
    def __init__(
        self,
        _quest_id,
        _name,
        _type,
        _requirement_id,
        _goal,
        _hidden_objective_until_completed = False,
        _hidden_objective_forever = False, 
    ):
        self.quest_id = _quest_id  # the quest id for the quest
        self.manager = None  # quest manager
        self.name = _name  # the name of the objective for db purposes
        self.type = _type  # the type of objective
        self.requirement_id = _requirement_id  # the "objective" like an item etc
        self.goal = _goal  # the value of when this objective is is_completed
        self.count = 0  # the current value of the objective
        self.hidden_objective_until_completed = _hidden_objective_until_completed
        self.hidden_objective_forever = _hidden_objective_forever

    def is_completed(self):
        if self.goal <= self.count:
            return True

        return False

    def propose_objective_count_addition(
        self, objective_count_proposal: "ObjectiveCountProposal"
    ):
        # systems.utils.debug_print(self.__dict__, objective_count_proposal.__dict__)
        if objective_count_proposal.requirement_id != self.requirement_id:
            return False
        if objective_count_proposal.type != self.type:
            return False
        self.count += objective_count_proposal.to_add
        return True


def create_daily_quest(quest_id, actor):
    quest_dict = QUESTS[quest_id]

    def create_objective(player_level):
        possible_enemies = [
            enemy
            for enemy in ENEMIES
            if ENEMIES[enemy]["stats"]["lvl"] <= player_level + 3
            and ENEMIES[enemy]["include_in_daily_quests"]
        ]
        enemy = random.choice(possible_enemies)
        return {
            "Daily bounty": {
                "type": OBJECTIVE_TYPES.KILL_X,
                "objective": enemy,
                "completed_at": random.randint(1, 1 + (player_level)),
            }
        }

    player_level = actor.stat_manager.stats[StatType.LVL]
    random_quest_objective = create_objective(player_level)

    objectives = {}
    quest = Quest(quest_id, QUESTS[quest_id]["name"], QUESTS[quest_id]["description"])
    for objective_name in random_quest_objective:
        objective = random_quest_objective[objective_name]
        quest.add_objective(
            Objective(
                quest_id,
                objective_name,
                objective["type"],
                objective["objective"],
                objective["completed_at"],
                False,
                False,
            )
        )

    quest.add_objective(
        Objective(
            quest_id,
            OBJECTIVE_TYPES.TURNED_IN,
            OBJECTIVE_TYPES.TURNED_IN,
            OBJECTIVE_TYPES.TURNED_IN,
            1,
            False,
            False,
        )
    )

    quest.add_objective(
        Objective(
            quest_id,
            OBJECTIVE_TYPES.FAILED,
            OBJECTIVE_TYPES.FAILED,
            OBJECTIVE_TYPES.FAILED,
            1,
            False,
        )
    )

    return quest


def create_quest(quest_id, actor):
    if quest_id == "daily_quest":
        quest = create_daily_quest(quest_id, actor)
        return quest

    if quest_id not in QUESTS:
        systems.utils.debug_print(
            quest_id, "does not exist in configuration.config QUESTS"
        )
        return

    quest_dict = QUESTS[quest_id]

    objectives = {}
    quest = Quest(quest_id, QUESTS[quest_id]["name"], QUESTS[quest_id]["description"])
    
    if 'objectives' in quest_dict:

        for objective_name in quest_dict["objectives"]:
            objective = quest_dict["objectives"][objective_name]
            quest.add_objective(
                Objective(
                    quest_id,
                    objective_name,
                    objective["type"],
                    objective["objective"],
                    objective["completed_at"],
                    bool(objective["hidden_objective_until_completed"])
                    if "hidden_objective_until_completed" in objective
                    else False,
                    bool(objective["hidden_objective_forever"])
                    if "hidden_objective_forever" in objective
                    else False,
                )
            )

    # these objectives get added regardless
    # they are meta objectives
    # so even if a quest is out of date this gets created upon player joining
    quest.add_objective(
        Objective(
            quest_id,
            OBJECTIVE_TYPES.TURNED_IN,
            OBJECTIVE_TYPES.TURNED_IN,
            OBJECTIVE_TYPES.TURNED_IN,
            1,
            False,
        )
    )

    quest.add_objective(
        Objective(
            quest_id,
            OBJECTIVE_TYPES.FAILED,
            OBJECTIVE_TYPES.FAILED,
            OBJECTIVE_TYPES.FAILED,
            1,
            False,
        )
    )
    return quest


if __name__ == "__main__":
    from configuration.config import load

    load()
    quest = create_quest("debug_quest")
    systems.utils.debug_print(quest.quest_id)
    systems.utils.debug_print(quest.objectives)
    for obj in quest.objectives:
        systems.utils.debug_print(obj, quest.objectives)
        systems.utils.debug_print(quest.objectives[obj].__dict__)
