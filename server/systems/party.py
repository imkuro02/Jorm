import uuid

import systems.utils
from configuration.constants.actor_status_type import ActorStatusType
from configuration.constants.faction_type import FactionType
party_commands = {
    "create": "party_create",  # create a party
    "invite": "party_invite",  # invite to party
    "join": "party_join",  # accept party invite "party join NAME OF WHO INVITED YOU"
    "kick": "party_kick",  # kick from party
    "leave": "party_leave",  # leave current party
    "promote": "party_leader",  # promote someone else to party leader
    "look": "party_look",  # get stats for party
}


class Party:
    def __init__(self, actor):
        self.actor = actor
        self.participants = {}
        self.party_id = str(uuid.uuid4())
        self.invited = {}
        self.add_participant(self.actor)

    def add_participant(self, participant):
        # self.actor.simple_broadcast('You join the party', f'{participant.pretty_name()} joins the party', send_to = 'room_party')
        # for par in self.participants.values():
        #    par.send_line(f'{participant.pretty_name()} joins the party')

        self.participants[participant.id] = participant
        participant.party_manager.party = self

        if self.actor != participant:
            list_pretty_name_objects = [self.actor, participant]
            participant.pretty_broadcast(
                f'{participant.id}#You join {self.actor.id}#\'s party. You will automatically follow, and fight with your party.\n(help party for more information)',
                f'{participant.id}# joins the party',
                list_pretty_name_objects = list_pretty_name_objects,
                send_to="room_party",
            )

    def remove_participant(self, participant):
        if participant.id not in self.participants:
            return

        list_pretty_name_objects = [participant]
        participant.pretty_broadcast(
            f"{participant.id}#You leave the party",
            f"{participant.id}# leaves the party",
            list_pretty_name_objects = list_pretty_name_objects,
            send_to="room_party",
        )
        # for par in self.participants.values():
        #    par.send_line(f'{participant.pretty_name()} leaves the party')

        if participant == self.actor:
            to_remove = []
            for i in self.participants.values():
                if i == self.actor:
                    continue
                to_remove.append(i)
            for i in to_remove:
                self.remove_participant(i)

        del self.participants[participant.id]
        participant.party_manager.party = None

        if participant.room.is_an_instance():
            if participant.recall_site not in participant.protocol.factory.world.rooms:
                participant.recall_site = "tutorial"
            participant.protocol.factory.world.rooms[
                participant.recall_site
            ].move_actor(participant)
            participant.send_line(f"{participant.pretty_name(identifier = participant)} were in an instance and have been kicked out")


class PartyManager:
    def __init__(self, actor):
        self.actor = actor
        self.party = None
        self.invitations = []
        self.actor_to_follow = None
        self.override_faction_id = None

    def get_actor_to_follow(self):
        if self.party != None:
            return self.party.actor
        return self.actor_to_follow

    def get_is_friendly(self, who_to_check):
        '''
        The best way to explain party and faction ID
        if you either share a party or a faction with an actor, you are allied
        if you share neither, you are enemies
        '''
        if self.actor.party_manager.get_party_id() == who_to_check.party_manager.get_party_id():
            return True

        if (self.actor.room.combat != None
        and self.actor in self.actor.room.combat.participants.values()
        and self.actor.room.combat.pvp):
            return False
        
        if self.actor.party_manager.get_faction_id() == who_to_check.party_manager.get_faction_id():  # noqa: SIM103
            return True

        return False
    
    def get_faction_id(self):
        if self.override_faction_id:
            return self.override_faction_id

        if type(self.actor).__name__ != "Player":
            return FactionType.ENEMY
        if type(self.actor).__name__ == "Player":
            return FactionType.PLAYER 
            
    def get_party_id(self):
        #if self.override_party_id:
        #    return self.override_party_id
            
        if self.party != None:
            return self.party.party_id  # self.party.actor.id
        else:
            return self.actor.id
        '''
            # all enemies will get party id enemies
            # as their party id, this is so they dont
            # start whacking eachother
            #
            # players will get their actor id
            # that is so pvp functions as expected
            # when not in party
            if type(self.actor).__name__ != "Player":
                return FactionType.ENEMY
            if type(self.actor).__name__ == "Player":
                # return 'party id players' #self.actor.id #'party id players'
                return self.actor.id
        '''

    def clear_invites(self):
        self.invitations = []

    def party_create(self, line):
        if self.party != None:
            self.actor.send_line(f"{self.actor.pretty_name(identifier = self.actor)} are already in a party")
            return
        self.party = Party(self.actor)
        self.actor.send_line(f"{self.actor.pretty_name(identifier = self.actor)} create a party")
        self.clear_invites()

    def party_invite(self, line):
        if self.party == None:
            self.party_create(line)
            #self.actor.send_line("You are not in a party")
            #return
        if self.party.actor != self.actor:
            self.actor.send_line(f"{self.actor.pretty_name(identifier = self.actor)} are not the leader")
            return
        invited = self.actor.get_actor(line)

        if invited == None:
            self.actor.send_line("Invite who?")
            return
        if invited.party_manager.party != None:
            self.actor.send_line(f"{invited.pretty_name(identifier = self.actor)} is already in a party")
            return
        if invited == self.actor:
            self.actor.send_line("You can't invite yourself")
            return
        if self.party in invited.party_manager.invitations:
            self.actor.send_line(f"{invited.pretty_name(identifier = self.actor)} already invited.")
            return
        # lazy way of making sure its a player you are inviting
        if type(invited).__name__ != "Player":
            self.actor.send_line(f"{invited.pretty_name(identifier = self.actor)} cannot be invited")
            return
        invited.party_manager.invitations.append(self.party)
        self.actor.send_line(f"{invited.pretty_name(identifier = self.actor)} invited")
        invited.send_line(
            f'{self.actor.pretty_name(identifier = invited)} invited you to their party, "party join {self.actor.pretty_name(identifier = invited)}" to accept'
        )

        pass

    def party_join(self, line):
        if self.party != None:
            self.actor.send_line(f"{self.actor.pretty_name(identifier = self.actor)} are already in a party")
            return

        inviter = self.actor.get_actor(line)
        if inviter == None:
            return

        for i in self.invitations:
            if i.actor == inviter:
                i.add_participant(self.actor)
                self.clear_invites()

    def party_kick(self, line):
        if self.party == None:
            self.actor.send_line(f"{self.actor.pretty_name(identifier = self.actor)} are not in a party")
            return
        if self.party.actor != self.actor:
            self.actor.send_line(f"{self.actor.pretty_name(identifier = self.actor)} are not the leader")
            return
        best_match, best_score = systems.utils.match_word(
            line, [par.name for par in self.party.participants.values()], get_score=True
        )
        if best_score < 75:
            self.actor.send_line("Kick who from party?")
            return
        if best_match == self.actor.name:
            self.actor.send_line(f"{self.actor.pretty_name(identifier = self.actor)} kick yourself in the butt!")
            return
        par = systems.utils.get_match(line, self.party.participants)
        if par in self.party.participants.values():
            list_pretty_name_objects = [par]
            par.pretty_broadcast(
                f"{par.id}#You have been kicked from the party",
                f"{par.id}# has been kicked from the party",
                list_pretty_name_objects = list_pretty_name_objects
            )
            self.party.remove_participant(par)

    def party_leave(self, line=""):
        if self.party == None:
            self.actor.send_line(f"{self.actor.pretty_name(identifier = self.actor)} are not in a party")
            return
        self.party.remove_participant(self.actor)
        # self.actor.send_line('You left the party')
        self.clear_invites()

    def party_leader(self, line):
        if self.party == None:
            self.actor.send_line(f"{self.actor.pretty_name(identifier = self.actor)} are not in a party")
            return
        if self.party.actor != self.actor:
            self.actor.send_line(f"{self.actor.pretty_name(identifier = self.actor)} are not the leader")
            return
        best_match, best_score = systems.utils.match_word(
            line, [par.name for par in self.party.participants.values()], get_score=True
        )
        if best_score < 75:
            self.actor.send_line("Promote who to party leader?")
            return
        if best_match == self.actor.name:
            self.actor.send_line(f"{self.actor.pretty_name(identifier = self.actor)} are the party leader now... Good job...")
            return
        par = systems.utils.get_match(line, self.party.participants)
        if par in self.party.participants.values():
            list_pretty_name_objects = [par]
            par.pretty_broadcast(
                f"{par.id}#You have been promoted to party leader",
                f"{par.id}# has been promoted to party leader",
                list_pretty_name_objects = list_pretty_name_objects
            )
            transferred_rooms = []
            for i in self.party.actor.instanced_rooms:
                transferred_rooms.append(i)
            self.party.actor.instanced_rooms = []
            self.party.actor = par
            for i in transferred_rooms:
                self.party.actor.instanced_rooms.append(i)
        pass

    def party_look(self, line):
        if self.party == None:
            self.actor.send_line(f"{self.actor.pretty_name(identifier = self.actor)} are not in a party")
            self.actor.command_send_prompt("")
            return

        output = ""
        t = systems.utils.Table(2, 1)
        t.add_data("Party")
        t.add_data("Stats")
        # t.add_data('Magicka')
        for i in self.party.participants.values():
            t.add_data(i.pretty_name())
            t.add_data(i.prompt(self.actor))
        output = t.get_table()
        # output = self.get_party_id() + output
        self.actor.send_line(output)

    def handle_party_message(self, line):
        # empty lines are handled as resend last line
        if not line:
            line = "look"

        # if self.actor.status != ActorStatusType.NORMAL and line != 'look':
        #    self.actor.send_line('You can only do "party" in combat.')
        #    return

        command = line.split()[0]
        line = " ".join(line.split()[1::]).strip()

        best_match, best_score = systems.utils.match_word(
            command, list(party_commands.keys()), get_score=True
        )
        if best_score < 75:
            self.actor.send_line(
                f'{self.actor.pretty_name(identifier = self.actor)} wrote "{command}" did you mean "{best_match}"?\nUse "help party" to learn more about this command.'
            )
            return

        script = getattr(self, party_commands[best_match])
        script(line)
