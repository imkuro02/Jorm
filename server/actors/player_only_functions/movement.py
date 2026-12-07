from actors.player_only_functions.checks import check_not_in_party, check_not_in_party_or_is_party_leader, check_your_turn, check_alive, check_no_empty_line, check_not_in_combat
from configuration.config import ITEMS
from configuration.constants.actor_status_type import ActorStatusType
from configuration.constants.faction_type import FactionType
from configuration.constants.audio import Audio
from configuration.constants.stat_type import StatType
from configuration.constants.room_constant import RoomConstant
from affects.affects import Affect
from configuration.constants.tickrate import TICKRATE
from configuration.constants.message_type import MessageType
def add_explored_room(actor):
    if hasattr(actor, 'explored_rooms'):
        if actor.room.get_real_id() not in actor.explored_rooms:
            actor.explored_rooms.append(actor.room.get_real_id())

    if hasattr(actor, 'explored_rooms_this_session'):
        if actor.room.get_real_id() not in actor.explored_rooms_this_session:
            actor.explored_rooms_this_session.append(actor.room.get_real_id())

            
import random
@check_not_in_party_or_is_party_leader
@check_your_turn
@check_alive
def command_flee(self, line):
    self.send_line('@redFleeing is temporarely disabled in game sorry...@normal')
    return

    if self.room.combat == None:
        self.send_line(f'{self.pretty_name(identifier = self)} are not in combat, you don\'t need to flee')
        return
    #self.simple_broadcast(
    #    None,
    #    f'{self.pretty_name()} flees!'
    #)
    #self.protocol.factory.world.rooms[self.recall_site].move_actor(self, silent = True)
    self.status = ActorStatusType.NORMAL
    #self.simple_broadcast(
    #    f'You have fled back to {self.room.pretty_name()}',
    #    f'{self.pretty_name()} comes running in a panic!',
    #    sound = Audio.BUFF
    #)

    #if self.status != ActorStatusType.FIGHTING:
    #    self.send_line('You must be fighting to flee!')
    #    return

    list_pretty_name_objects = [self]
    self.pretty_broadcast('You flee!', f'{self.id} flees!', 
        list_pretty_name_objects = list_pretty_name_objects, sound = Audio.BUFF)

    for par in self.room.combat.participants.values():


        if par.party_manager.get_party_id() != self.party_manager.get_party_id():
            continue

        if par == self:
            continue
        # if dead, they get ressed afterwards so dont need to set status to normal
        # if fighting, set to normal otherwise combat will continue even without being there
        if par.status == ActorStatusType.FIGHTING:
            par.status = ActorStatusType.NORMAL
        par.send_line('You flee too!')
        #par.protocol.factory.world.rooms[self.recall_site].move_actor(par, silent = True)

def move_party_leader(self, room_id, no_new_room_look = False, silent = False):
    old_room = self.room
    new_room = room_id
    world = self.room.world

    world.rooms[new_room].move_actor(self, silent = False)
    self.finish_turn(force_cooldown=True)

    self.sendSound(Audio.walk())
    

    # move cringe followers
    def move_followers(followed_actor):
        pars = []
        for par in old_room.actors.values():
            pars.append(par)
        for par in pars:
            if par == followed_actor:
                continue
            if par.room != old_room:
                continue
            if par.party_manager.get_actor_to_follow() != followed_actor:
                continue

            followed_actor.room.move_actor(par, silent = False)
            followed_actor.room.move_actor_after(par)
            followed_actor.finish_turn(force_cooldown=True)

            #par.pretty_broadcast(f'You follow {followed_actor.id}', None, list_pretty_name_objects=[followed_actor])

            if type(par).__name__ == 'Player':
                par.sendSound(Audio.walk())
                par.update_checker.map_tick()

            move_followers(par)
            add_explored_room(par)

    move_followers(self)
    add_explored_room(self)

    '''    
    delay = 0
    if self.factory.delayed_functions.remove_delayed_functions_by_caller_and_tag(caller = self, tag = 'new_room_look') >= 1:
        delay = 2

    self.factory.delayed_functions.add_delayed_function(
        caller = self, tag = 'new_room_look', delay = delay,
        func=lambda: self.new_room_look(),
    )

    self.factory.delayed_functions.add_delayed_function(
        caller = self, tag = 'new_room_look', delay = 1,
        func=lambda: None,
    )
    '''
        
    self.new_room_look()
    self.room.move_actor_after(self)


    if (self.recall_site != RoomConstant.TAVERN and self.recall_site != RoomConstant.CROSSROAD) and self.room.id == RoomConstant.CROSSROAD:
        #self.rest_set('')
        # crossroad is not a valid resting spot so doing this
        self.recall_site = RoomConstant.CROSSROAD
    if self.recall_site != RoomConstant.TAVERN and self.room.id == RoomConstant.TAVERN:
        self.rest_set('')

'''
def move_party_leader(self, room_id, no_new_room_look = False, silent = False):
    old_room = self.room
    new_room = room_id
    world = self.room.world

    #self.simple_broadcast(None,f'You follow {self.pretty_name()}', send_to = 'room_party', sound = Audio.walk())

    world.rooms[new_room].move_actor(self, silent = False)
    self.sendSound(Audio.walk())

    if self.recall_site != RoomConstant.TAVERN and self.recall_site != RoomConstant.CROSSROAD and self.room.id == RoomConstant.CROSSROAD:
        self.recall_site = RoomConstant.CROSSROAD
    if self.recall_site != RoomConstant.TAVERN and self.room.id == RoomConstant.TAVERN:
        self.rest_set('')


    # move cringe followers
    def move_followers(followed_actor):
        for par in old_room.actors.copy().values():
            if hasattr(par, 'party_manager.actor_to_follow'):
                if par.party_manager.party != None:
                    if not par.is_not_in_party_or_is_party_leader():
                        self.send_line('You can only follow your party leader')
                        del par.party_manager.actor_to_follow
                        continue
                if par.party_manager.actor_to_follow != followed_actor:
                    continue
                if par == self:
                    continue
                if par.room != old_room:
                    continue
                #par.command_go(line)
                followed_actor.room.move_actor(par, silent = True)
                par.pretty_broadcast(f'You follow {followed_actor.id}',None, list_pretty_name_objects=[followed_actor], sound = Audio.walk())
                #####################
                par.finish_turn(force_cooldown = True)
                par.sendSound(Audio.walk())
                move_followers(par)


        if followed_actor.party_manager.party != None:
            if followed_actor.party_manager.party.actor == followed_actor:
                for par in followed_actor.party_manager.party.participants.values():
                    if par == followed_actor:
                        continue
                    if par.room != old_room:
                        continue
                    #par.command_go(line)
                    followed_actor.room.move_actor(par, silent = True)
                    par.pretty_broadcast(f'You follow {followed_actor.id}',None, list_pretty_name_objects=[followed_actor], sound = Audio.walk())
                    #par.finish_turn(force_cooldown = True)
                    par.sendSound(Audio.walk())
                    move_followers(par)
    move_followers(self)
    

    # move party members
    


    # finish turns
    self.finish_turn(force_cooldown = True)
    if self.party_manager.party != None:
        if self.party_manager.party.actor == self:
            for par in self.party_manager.party.participants.values():
                if par == self:
                    continue
                #if par.room != old_room:
                #    continue
                par.finish_turn(force_cooldown = True)

    # show participants and or yourself the room
    if self.party_manager.party != None:
        if self.party_manager.party.actor == self:
            for par in self.party_manager.party.participants.values():
                if par == self:
                    par.new_room_look()
                add_explored_room(par)
    else:
        if not no_new_room_look: 
            self.new_room_look()
        add_explored_room(self)

    # do the rest with cringe followers
    for par in self.room.actors.copy().values():
        if hasattr(par, 'party_manager.actor_to_follow'):
            if par.party_manager.actor_to_follow != self:
                continue
            add_explored_room(par)
            par.finish_turn(force_cooldown = True)
            self.pretty_broadcast(f'{par.id} is following you',None, list_pretty_name_objects=[par], sound = Audio.walk())
'''
    


def find_direction_for_command_go(self, line):
    direction = None

    exits = self.room.get_active_exits(self)
    for _exit in exits:
        if ' '+line.lower() in ' '+_exit.direction.lower():
            room_obj = _exit.get_room_obj()
            if room_obj != None:
                direction = _exit

    return direction

@check_not_in_party_or_is_party_leader
def command_follow(self, line = ''):
    _actor = self.get_actor(line)

    if _actor == self:
        self.party_manager.actor_to_follow = None
        self.send_line('You follow no one.')
        return

    if _actor != None and line != '':
        self.party_manager.actor_to_follow = _actor
        self.pretty_broadcast(f'You begin following {_actor.id}',None, list_pretty_name_objects=[_actor], sound = Audio.walk())
    else:
        self.party_manager.actor_to_follow = None
        self.send_line('You follow no one.')
    


@check_not_in_combat
@check_alive
@check_not_in_party_or_is_party_leader
def command_go(self, line = '', room_id = None):
    skip_delay_text = False
    if self.factory.delayed_functions.remove_delayed_functions_by_caller_and_tag(caller = self, tag = 'movement') >= 1:
        #self.send_line('Traveling Cancelled')
        skip_delay_text = True

    #if room_id is not none, skip checks, this means that its probably a teleport
    world = self.protocol.factory.world
    if room_id == None:
        if line == '':
            self.send_line('Go where?')
            return

        direction = self.find_direction_for_command_go(line)
        
        if direction == None:
            self.pretty_broadcast(
                f'You walk into a wall',
                f'{self.id} walks into a wall',
                sound = Audio.ERROR, send_to = 'room',
                list_pretty_name_objects = [self],
                msg_type = [MessageType.MOVEMENT],
                )
            roll = random.randint(0,100)
            if roll == 0:
                aff = Affect(
                    affect_source_actor = self,
                    affect_target_actor = self,
                    name='Bumpy',
                    description='You have a large stupid bump on your head',
                    turns=100
                    )
                self.affect_manager.set_affect_object(aff)
            return

        # check for combat
        yes_any_can_start_fights = False
        highest_can_start_fights_level = 0
        for actor in self.room.actors.values():
            if actor.party_manager.get_faction_id() != FactionType.ENEMY:
                continue
            if not actor.party_manager.get_is_friendly(self):
                yes_npcs = True
                if actor.can_start_fights and actor.status == ActorStatusType.NORMAL:
                    yes_any_can_start_fights = True
                    if highest_can_start_fights_level < actor.stat_manager.stats[StatType.LVL]:
                        highest_can_start_fights_level = actor.stat_manager.stats[StatType.LVL]



        # if aggressive enemies are present while you cannot go to a new room, but you can still return to previous room
        if yes_any_can_start_fights:
            roll = 1
            if direction.get_room_obj().get_real_id() == self.room_previous:
                roll = 0
            #if direction.get_room_obj().get_real_id() in self.explored_rooms_this_session:
            #    roll = 0
            #if self.stat_manager.stats[StatType.LVL] < (highest_can_start_fights_level+3):
            #    roll = 1#random.randint(0,5)
            #if self.room.is_an_instance():
            #    roll = 1
            #if self.room.world.game_time.TIME_OF_DAY['night']:
            #    roll = random.randint(0,2)
            #print(self.room.is_enemy_present())
            if self.check_if_godmode():
                roll = 0

            if roll == 1:
                if self.party_manager.party != None:
                    if self.party_manager.party.actor == self:
                        self.send_line(f'{self.room.is_enemy_present().pretty_name()} is in the way', sound=Audio.ERROR) #self.command_fight('')
                        return
                else:
                    self.send_line(f'{self.room.is_enemy_present().pretty_name()} is in the way', sound=Audio.ERROR) #self.command_fight('')
                    return

        if direction.blocked and self.room.is_enemy_present() and self.room.combat == None:
            self.send_line(f'{self.room.is_enemy_present().pretty_name()} is blocking the path', sound=Audio.ERROR)
            return

        if direction.item_required != None:
            item = self.inventory_manager.get_item_by_premade_id(direction.item_required)
            if item == None:
                self.send_line(f'You need {ITEMS[direction.item_required]["name"]}',sound=Audio.ERROR)
                return
            else:
                if direction.item_required_consume == True:
                    self.send_line(f'{item.name} crumbles to dust')
                    self.inventory_manager.remove_item(item,1)



        old_room = self.room
        new_room = direction.get_room_obj().id
    else:
        old_room = self.room
        new_room = room_id

    if direction == None:
        self.move_party_leader(room_id = new_room)
        return

    if direction.delay_text == None or skip_delay_text:
        self.move_party_leader(room_id = new_room)
    else:
        delayed = direction.delay_text.split('\n')
        delay = 2
        i = -delay
        for d in delayed:
            i += delay
            self.factory.delayed_functions.add_delayed_function(
                caller = self, tag = 'movement', delay = TICKRATE*i,
                func=lambda d=d: self.send_line(d, sound = Audio.walk()),
            )
        self.factory.delayed_functions.add_delayed_function(
            caller = self, tag = 'movement', delay = TICKRATE*(i+delay),
            func=lambda: self.move_party_leader(room_id=new_room),
        )

    '''
    if direction.is_one_way_exit():
        self.factory.delayed_functions.add_delayed_function(
            caller = self, tag = 'movement', delay = TICKRATE*0,
            func=lambda: self.send_line('Traveling somewhere with no return...'),
        )
        self.factory.delayed_functions.add_delayed_function(
            caller = self, tag = 'movement', delay = TICKRATE*1,
            func=lambda: self.send_line('3...', sound = Audio.walk()),
        )
        self.factory.delayed_functions.add_delayed_function(
            caller = self, tag = 'movement', delay = TICKRATE*2,
            func=lambda: self.send_line('2...', sound = Audio.walk()),
        )
        self.factory.delayed_functions.add_delayed_function(
            caller = self, tag = 'movement', delay = TICKRATE*3,
            func=lambda: self.send_line('1...', sound = Audio.walk()),
        )
        self.factory.delayed_functions.add_delayed_function(
            caller = self, tag = 'movement', delay = TICKRATE*4,
            func=lambda: self.move_party_leader(room_id=new_room),
        )
    else:
        self.move_party_leader(room_id = new_room)
    '''
    
    
    