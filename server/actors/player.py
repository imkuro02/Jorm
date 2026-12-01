
# import the commands module so all functions can be imported and assigned to player class
import actors.player_only_functions.commands
import systems.utils
from actors.actor import Actor

# from actors.enemy_ai import AIBasic
from actors.ai import PlayerAI

#from actors.player_only_functions.charging_mini_game import ChargingMiniGame
# import commands maps
from actors.player_only_functions.commands import (
    commands,
    one_letter_commands,
    shortcuts_to_commands,
    translations,
)
from actors.player_only_functions.settings import SETTINGS, Settings
from configuration.constants.actor_status_type import ActorStatusType
from configuration.constants.color import Color
from configuration.constants.message_type import MessageType
from configuration.constants.stat_type import StatType
from configuration.constants.tickrate import TICKRATE
from configuration.constants.screen import SCREEN
from systems.trade import TradeManager

_len = SCREEN.WIDTH #len('**********************************************************************************')
QUEUED_LINES_LIMIT = 20

class FriendManager:
    def __init__(self, owner):
        self.owner = owner
        self.friends = []

    def find_actor_id_from_actor_name(self, username):
        return self.owner.room.world.factory.db.find_actor_id_from_actor_name(username)

    def find_actor_name_from_actor_id(self, _id):
        return self.owner.room.world.factory.db.find_actor_name_from_actor_id(_id)

    def friend_add(self, friend_to_add_username, silent=False):
        found = self.find_actor_id_from_actor_name(friend_to_add_username)
        if found == None:
            self.owner.send_line("Cannot add friend, they do not exist")
            return
        if found[0] in self.friends:
            self.owner.send_line("Cannot add friend, already befriended")
            return
        if found[0] == self.owner.id:
            self.owner.send_line("Cannot add friend, kinda sad you tried")
            return
        self.owner.send_line(f"{str(found[1])} added as your friend!")
        self.friends.append(found[0])

    def friend_remove(self, friend_to_remove_username, silent=False):
        found = self.find_actor_id_from_actor_name(friend_to_remove_username)
        if found != None:
            if found[0] in self.friends:
                self.friends.remove(found[0])
                self.owner.send_line("removed 1 friend")
            else:
                self.owner.send_line(
                    "Cannot remove friend, either they are not your friend or do not exist"
                )

    def friend_list(self):
        self.owner.send_line("Friend list:")
        t = systems.utils.Table(2, 3)
        t.add_data("Name")
        t.add_data("Status")
        online = False
        is_friend = True
        for i in self.friends:
            name = str(self.find_actor_name_from_actor_id(i)[1])

            online = False
            for prot in self.owner.room.world.factory.protocols:
                if prot.actor == None:
                    continue
                if prot.actor.id == i:
                    online = True
                    name = prot.actor.name
                    if self.owner.id not in prot.actor.friend_manager.friends:
                        is_friend = False

            col = Color.BAD
            status = "Unknown"
            if online:
                col = Color.GOOD
            if online:
                status = "Online"
            else:
                status = "Offline"

            if is_friend == False:
                status = "Not Friend"
                col = Color.BAD

            t.add_data(name)
            t.add_data(f"{status}", col)

        output = t.get_table()
        self.owner.send_line(output)

    def friend_broadcast_login(self):
        for prot in self.owner.room.world.factory.protocols:
            if prot.actor == None:
                continue
            if prot.actor.id in self.friends:
                if self.owner.id in prot.actor.friend_manager.friends:
                    list_pretty_name_objects = [self.owner]
                    prot.actor.send_line(
                        f"Your friend {self.owner.id} has logged in",
                        list_pretty_name_objects = list_pretty_name_objects,
                        msg_type=[MessageType.GOSSIP],
                    )

    def friend_broadcast_logout(self):
        for prot in self.owner.room.world.factory.protocols:
            if prot.actor == None:
                continue
            if prot.actor.id in self.friends:
                if self.owner.id in prot.actor.friend_manager.friends:
                    list_pretty_name_objects = [self.owner]
                    prot.actor.send_line(
                        f"Your friend {self.owner.id} has logged out",
                        list_pretty_name_objects = list_pretty_name_objects,
                        msg_type=[MessageType.GOSSIP],
                    )

    def friend_broadcast(self, line):
        self.owner.send_line(
            f'You gossip "@important{line}@normal"',
            msg_type=[MessageType.CHAT, MessageType.GOSSIP],
        )
        for prot in self.owner.room.world.factory.protocols:
            if prot.actor == None:
                continue
            if prot.actor.id in self.friends:
                if self.owner.id in prot.actor.friend_manager.friends:
                    list_pretty_name_objects = [self.owner]
                    prot.actor.send_line(
                        f'{self.owner.id} gossips "@important{line}@normal"',
                        list_pretty_name_objects = list_pretty_name_objects,
                        msg_type=[MessageType.CHAT, MessageType.GOSSIP],
                    )


class UpdateChecker:
    def __init__(self, actor):
        self.actor = actor
        self.protocol = actor.protocol

        self.last_room = None
        self.last_grid = None

        self.cache = {}

    def tick_show_actors(self):
        if not self.actor.factory.ticks_passed % TICKRATE / 10 == 0:
            return

        output = "Entities:\n"
        _list = self.actor.room.actors.values()
        
        for par in _list:
            if par == self.actor:
                continue
            output = output + par.pretty_name(self) + "\n" + par.prompt(self) + "\n"

        output = output[:-1] if output.endswith("\n") else output
        # output = output + self.actor.get_affects(self.actor)
        
        # output = {"actors":output}

        


        output = systems.utils.add_color(output)
        self.actor.protocol.send_gmcp(output, "Actors")

    def tick_send_exp(self):
        exp_cur = self.actor.stat_manager.stats[StatType.EXP]
        exp_max = self.actor.get_exp_needed_to_level()
        lvl = self.actor.stat_manager.stats[StatType.LVL]
        self.actor.protocol.send_gmcp(
            {"exp_cur": exp_cur, "exp_max": exp_max, 'lvl': lvl}, "ExpBar"
        )

    def tick_send_time(self):
        time = self.actor.room.world.game_time.get_game_time()
        self.actor.protocol.send_gmcp(
            {"hour": time["hour"], "minute": time["minute"]}, "Time"
        )

    def map_tick(self):
        _map = self.actor.command_map("", return_gmcp = True)
        self.actor.protocol.send_gmcp(systems.utils.add_color(_map), "MAP")

    def tick(self):
        if self.actor == None:
            return

        if self.actor.protocol == None:
            return

        #self.tick_send_exp()
        #self.tick_send_time()

        _split = '-' * _len
        _map = _split

        # limit this somehow
        if self.actor.status != ActorStatusType.FIGHTING:
            
            
            _map += '\n' + self.actor.show_prompts(
                #order=self.actor.room.actors.values(),
                order=[self.actor],
                no_predictions=True,
                return_gmcp=True,
            ) + _split
            
        else:
            
            _map += '\n' + self.actor.show_prompts(
                order=None, no_predictions=False, return_gmcp=True, status = self.actor.status
            ) + _split

            _map += '\n' + str(self.actor.command_skills('', return_gmcp = True)) + _split

        #if self.actor.status == ActorStatusType.FIGHTING:
        #    _map = _map + '\n' + str(self.actor.command_skills('', return_gmcp = True)) + _split

        _map = systems.utils.add_godot_url_fight_etc(self.actor, self.actor, _map)
        if self.cache.get('prompts', None) != _map:
            self.actor.protocol.send_gmcp(systems.utils.add_color(_map)+'\n'+_split, "OUTPUT_COMBAT")
            self.cache['prompts'] = _map
        
        if self.cache.get('status', None) != self.actor.status:
            self.actor.protocol.send_gmcp(self.actor.status, "ACTOR_STATUS")
            self.cache['status'] = self.actor.status

        #_look = self.actor.command_look("", return_gmcp=True)
        #self.actor.protocol.send_gmcp(systems.utils.add_color(_look), "ROOM_DESCRIPTIONS")

        #self.tick_show_map()
        


class Player(Actor):
    def __init__(self, protocol, name, room, _id=None):
        self.npc_id = 'player'
        self.loaded = False
        self.protocol = protocol
        self.admin = 0
        self.queued_lines = []
        self.msg_history = {}
        # right now, nothing but plain text uses send buffer
        # so gmcp messages using send_gmcp deliver instantly, and if there is text in send_buffer
        # that text might be delivered out of sync from the gmcp 
        self.send_buffer = []
        self.last_line_handled = 0
        self.recently_send_message_count = 0
        self.instanced_rooms = []
        self.collect_lost_exp_rooms = {}
        self.tracked_npcs_killed = {}

        super().__init__(name=name, room=room, _id=_id)

        self.last_line_sent = None
        # self.last_line_received = None
        self.last_command_used = None

        self.check_if_admin()

        self.recall_site = "tutorial#tutorial"
        self.trade_manager = TradeManager(self)
        self.current_dialog = None

        # meta data
        self.date_of_creation = systems.utils.get_unix_timestamp()
        self.date_of_last_login_previous = systems.utils.get_unix_timestamp()
        self.date_of_last_login = systems.utils.get_unix_timestamp()
        self.time_in_game = 0

        self.explored_rooms = []
        self.explored_rooms_this_session = []

        self.settings_manager = Settings(self)
        self.ai = PlayerAI(self)

        self.reset_stats_after_combat = False

        #self.charging_mini_game = ChargingMiniGame(self)

        self.update_checker = UpdateChecker(self)
        self.friend_manager = FriendManager(self)

        self.loaded = True

        self.update_checker.tick()

        self.priority = 0
        self.best_cache = {}



    def add_tracked_npcs_killed(self, npc_id, amount):
        if npc_id in self.tracked_npcs_killed:
            self.tracked_npcs_killed[npc_id] += amount
        else:
            self.tracked_npcs_killed[npc_id] = amount

    def get_tracked_npcs_killed(self, npc_id):
        if npc_id in self.tracked_npcs_killed:
            return self.tracked_npcs_killed[npc_id]
        else:
            return 0
        
    def get_tracked_npcs_killed_total(self):
        total = 0
        for i in self.tracked_npcs_killed:
            total += self.tracked_npcs_killed[i]
        return total
    
    def get_tracked_npcs_killed_most_of(self):
        total = 0
        most = None
        for i in self.tracked_npcs_killed:
            if total <= self.tracked_npcs_killed[i]:
                total = self.tracked_npcs_killed[i]
                most = i

        if most == None:
            return 'Nothing'
        from configuration.config import ENEMIES

        returning = ENEMIES[most]['name'] + f' ({self.get_tracked_npcs_killed(most)})'
        return returning

    def die(self, unload=False):
        super().die(unload=False)

        _last_words = False
        if _last_words:
            questions = {
                'last words':    'What are your last words?',
            }
            from custom.utils import CustomDialogQuestionList
            class DeathDialog(CustomDialogQuestionList):
                def question_list_dialog_answers(self, dialog_obj):
                    if self.player.status != ActorStatusType.DEAD:
                        return True
                    br = f'"{dialog_obj.answers['last words']}" - {self.player.id}'
                    self.player.pretty_broadcast(br, br, list_pretty_name_objects = [self.player], send_to = 'world')
                    self.player.command_rest('')
                    return True


                def answer(self, line):
                    if self.player.status != ActorStatusType.DEAD:
                        return False
                    super().answer(line)
                    return True
                    
            self.current_dialog = DeathDialog(self, _npc = self, _dialog_tree = None, questions = questions)
            self.current_dialog.npc = self.current_dialog
            self.current_dialog.print_dialog()
        

        '''
        self.stat_manager.stats[StatType.FATIGUE] += 3
        if self.stat_manager.stats[StatType.FATIGUE] >= 12:
            self.stat_manager.stats[StatType.FATIGUE] = 12
        ''' 

        #lost_exp = int(self.stat_manager.stats[StatType.EXP] * 0.025)
        #self.collect_lost_exp_rooms[self.room.id] = lost_exp
        #self.gain_exp(-lost_exp)

    def unload(self):
        self.loaded = False
        self.status = ActorStatusType.NORMAL
        self.affect_manager.unload_all_affects(silent=True)
        self.trade_manager.trade_stop()
        self.duel_manager.duel_stop()

        self.party_manager.party_leave()

        super().unload()

    def check_if_godmode(self):
        return self.admin > 0 and self.settings_manager.get_value(SETTINGS.GODMODE)

    def check_if_admin(self):
        if self.protocol == None:
            return False

        admins = self.protocol.factory.db.read_admins(self)

        if admins == None:
            self.admin = 0
        else:
            self.admin = admins[1]

        self.inventory_manager.can_pick_up_anything = self.admin >= 1


    def set_admin(self, admin_level):
        self.admin = admin_level

    def send_queued_lines(self):

        
        self.queued_lines = self.queued_lines[:20]

        if not self.settings_manager.get_value(SETTINGS.ECHO):
            return
            #self.send_line(f'@bblack> {line}@normal')

        if len(self.queued_lines) == 0:
            return

        class Task:
            def __init__(self, cmd, count):
                self.cmd = cmd
                self.count = count

        _list = []
        for i in self.queued_lines:
            if ';' in i:
                return
            count = 1
            i = i.strip()
            if len(_list)<=0:
                if i == '':
                    i = self.last_line_handled


            if len(_list)>=1:
                if i == _list[-1].cmd or i == '':
                    count = count + _list[-1].count
                    i = _list[-1].cmd 
                    _list.pop(-1)

            _list.append(Task(i, count))

        
        _text_list = []
        for i in _list:
            x = 12
            if len(i.cmd) >= x:
                i.cmd = i.cmd[:x-3] + '...'
            if i.count > 1:
                _text_list.append(f'"{i.cmd}" x{i.count}')
            else:
                _text_list.append(f'"{i.cmd}"')

        _list = _text_list
        _list = list(reversed(_list))

        output_gmcp = '\n'.join(_list)

        if len(_list) > 5:
            _list = _list[:5]+['and more...']
            
        output = ' <- '.join(_list)

        self.send_line(f'@bblackNEXT: {output}{Color.NORMAL}')
        #self.protocol.send_gmcp(output_gmcp, "Queue")

    def tick(self):
        if not self.loaded:
            return

        super().tick()

        # regain lost exp
        if (self.status != ActorStatusType.DEAD
        and self.room.id in self.collect_lost_exp_rooms):
                self.gain_exp(self.collect_lost_exp_rooms[self.room.id])
                del self.collect_lost_exp_rooms[self.room.id]

        if self.ai != None:
            self.ai.tick()

        if self.recently_send_message_count > 0:
            self.recently_send_message_count -= 1
        
        if self.priority <= TICKRATE:
            if len(self.queued_lines) >= 1:
                self.priority += TICKRATE
                
                to_handle = self.queued_lines[0]
                self.queued_lines.pop(0)
                self.handle(to_handle)
                self.send_queued_lines()


            if self.update_checker != None:
                self.update_checker.tick()

        self.priority -= int(TICKRATE / 5)
        #self.priority -= 100
        self.priority = max(0, self.priority)

        
        """
        if self.send_buffer:
            try:
                self.protocol.transport.write(b"".join(self.send_buffer))

                #self.protocol.transport.write(b"".join(self.send_buffer))
                self.send_buffer.clear()

                '''
                data = b"".join(self.send_buffer)
                self.send_buffer.clear()

                CHUNK_SIZE = 16 * 1024  # 16 KB

                for i in range(0, len(data), CHUNK_SIZE):
                    self.protocol.transport.write(data[i:i + CHUNK_SIZE])
                '''

            except AttributeError as e:
                print(str(e) + 'FUCK FUCK FUCK')
                pass
        """
        for _ in range(min(10, len(self.send_buffer))):
            if self.protocol == None:
                break
                
            '''
            import time
            __s = time.time()
            self.send_buffer = ['fdsa fdsa fdsa' * 100]
            __e = time.time()
            self.protocol.factory.reactor.callFromThread(self.protocol.transport.write, self.send_buffer.pop(0).encode("utf-8"))
            self.send_buffer = ['fdsa fdsa fdsa' * 100]
            _s = time.time()
            self.protocol.transport.write(self.send_buffer.pop(0).encode("utf-8"))
            _e = time.time()
            print(_e-_s, __e-__s, (_e-_s)>(__e-__s))
            '''
            self.protocol.factory.reactor.callFromThread(self.protocol.transport.write, self.send_buffer.pop(0).encode("utf-8"))


            
        

    def sendSound(self, sfx):
        self.protocol.send_gmcp({"name": sfx}, "Client.Media.Play")
        #self.send_line(f'>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>  {sfx}')


    def send_line(self, line, color=True, sound=None, msg_type: [] = None):
        #line = '@normal'+line
        if not self.protocol.enabled_godot:
            line = systems.utils.remove_jump(line)

        if msg_type != None:
            _msg_type = msg_type
            msg_type = " ".join(_msg_type)
            self.msg_history[len(self.msg_history)] = {"type": msg_type, "line": line}

            if self.settings_manager.get_value(SETTINGS.MUTE_WALK):
                if MessageType.MOVEMENT in msg_type:
                    return

        if (
            self.settings_manager.get_value(SETTINGS.DEBUG) == False
            and msg_type == MessageType.DEBUG
        ):
            return

        if sound != None:
            self.sendSound(sound)
            
        if len(self.send_buffer) >= 100:
            return

        if color:
            # this line is responsible for making the length of text 28 chars or smth
            line = systems.utils.add_line_breaks(line)

            line = systems.utils.add_color(
                line, color_settings=self.settings_manager.get_value(SETTINGS.COLOR)
            )

            if self.settings_manager.get_value(SETTINGS.DEBUG):
                line = str(msg_type) + '->' +line
            # line += f'\n'

            self.protocol.transport.write(line.encode("utf-8"))
            #self.send_buffer.append(line)
        else:
            # self.protocol.transport.write(b'\x00\x00\x00\x00\x00' + line.encode('utf-8'))
            self.protocol.transport.write(line.encode("utf-8"))
            #self.send_buffer.append(line)
        return

    def gain_exp(self, exp):

        if self.stat_manager.stats[StatType.FATIGUE] >= 1:
            self.stat_manager.stats[StatType.FATIGUE] -= 1
            if self.stat_manager.stats[StatType.FATIGUE] >= 1:
                self.send_line(f'{Color.GOOD}{self.pretty_name(identifier = self)} lost one fatigue{Color.NORMAL}')
            else:
               self.send_line(f'{Color.GOOD}{self.pretty_name(identifier = self)} are no longer fatigued{Color.NORMAL}')


        exp = self.inventory_manager.gain_exp(exp)
        
        self.stat_manager.stats[StatType.EXP] += exp
        if self.stat_manager.stats[StatType.EXP] == 0:
            self.stat_manager.stats[StatType.EXP] = 0
        if exp < 0:
            self.send_line(
                f"{self.pretty_name(identifier=self)} lost {Color.BAD}" + str(abs(exp)) + f" experience{Color.BACK}"
            )
        if exp > 0:
            self.send_line(
                f"{self.pretty_name(identifier=self)} got {Color.GOOD}" + str(abs(exp)) + f" experience{Color.BACK}"
            )

        self.update_checker.tick_send_exp()
        

    def gain_practice_points(self, pp):
        self.update_checker.tick_send_exp()
        
        self.stat_manager.stats[StatType.PP] += pp
        if self.stat_manager.stats[StatType.PP] == 0:
            self.stat_manager.stats[StatType.PP] = 0

        if pp < 0:
            if abs(pp) >= 2:
                self.send_line(
                    f"You lost {Color.BAD}"
                    + str(abs(pp))
                    + f" Practice points{Color.BACK}"
                )
            else:
                self.send_line(
                    f"You lost {Color.BAD}"
                    + str(abs(pp))
                    + f" Practice point{Color.BACK}"
                )
        if pp > 0:
            if abs(pp) >= 2:
                self.send_line(
                    f"You got {Color.GOOD}"
                    + str(abs(pp))
                    + f" Practice points{Color.BACK}"
                )
            else:
                self.send_line(
                    f"You got {Color.GOOD}"
                    + str(abs(pp))
                    + f" Practice point{Color.BACK}"
                )

    def queue_handle(self, line):
        #if self.settings_manager.get_value(SETTINGS.ECHO):
        #    self.send_line(f'@bblack> {line}@normal')

        if len(self.queued_lines) >= QUEUED_LINES_LIMIT:
            self.send_line('Cannot queue more')
            return

        

        if line == '':
            line = self.last_line_sent

        #if self.settings_manager.get_value(SETTINGS.ECHO):
        #    self.send_line(f'@bblack> {line}@normal')

        self.queued_lines.append(line)
        #self.send_queued_lines()

    def try_to_use(self, line):
        from skills.manager import get_skills

        all_words = line.split(" ")
        print("all words:", all_words)

        id_to_name, name_to_id = get_skills()
        list_of_skill_names = [skill for skill in name_to_id.keys()]

        for i in range(0, len(all_words)):
            best_match, best_score = systems.utils.match_word(
                " ".join(all_words[i::]), name_to_id.keys(), get_score=True
            )

            print("matching:", all_words, "found:", best_match, "score:", best_score)

    def handle(self, line):

        if line != '':
            self.last_line_handled = line

        if (self.status == ActorStatusType.FIGHTING
        and self.settings_manager.get_value(SETTINGS.AUTO_BATTLER)
        and line != 'set autobattler off'
        and self.room.combat != None):
            self.send_line(Color.ERROR + 'Autobattler turning off' + Color.NORMAL)
            self.handle('set autobattler off')

        if not line:
            line = self.last_line_sent
            if not line:
                return
                
        #self.send_queued_lines()
        
        if self.settings_manager.get_value(SETTINGS.ECHO):
            self.send_line(f'@bblack> {line}@normal')


        # systems.utils.debug_print(line)

        triggered = self.trigger_manager.trigger_check_surrounding(player = self, line = line)
        if triggered:
            return

        for trans in translations:
            if line.lower().startswith(trans):
                line = translations[trans] + line[len(trans) :].lower()

        # empty lines are handled as resend last line

        # try to send answer to dialog
        # if you input something that is not a dialog answer
        # stop dialog and continue with command handling

        if self.current_dialog != None:
            if self.current_dialog.answer(line):
                return

        

        command = line.split()[0]
        command = command.lower()

        # stop everything else if a trigger got triggered
        triggered = self.trigger_manager.trigger_check_surrounding(player = self, line = line)
        if triggered:
            return


        # replace with aliases as long as it is not a settings command
        if " " + command + "" not in " settings ":
            aliases = self.settings_manager.get_value(SETTINGS.ALIAS)
            line = " " + line + " "
            alias_text = line
            for alias in aliases:
                if command != alias:
                    line.replace(alias, "say ERROR")
                    continue
                # line = line.replace(' '+alias+' ', ' '+aliases[alias]+' ')
                lines = line.split()
                length = len(lines)

                alias_text = aliases[alias]
                for i in range(0, 10):
                    to_replace = f"#{i}#"

                    if i < length - 1:
                        alias_text = alias_text.replace(
                            to_replace, lines[i + 1]
                        ).replace(to_replace, "")
                    else:
                        alias_text = alias_text.replace(to_replace, "")

                # lines[0] = aliases[alias]
                # line = ' '.join(lines)
            # line = line.strip()
            line = alias_text.strip()
            command = line.split()[0]
            command = command.lower()

        

        if command not in "settings":
            if ";" in line:
                lines = line.split(";")
                for l in lines:
                    _split_l = l.lower().split()
                    if len(_split_l) <= 1:
                        self.queued_lines.append(l)
                        continue
                    if _split_l[0] in self.settings_manager.get_value(SETTINGS.ALIAS):
                        self.send_line("An alias cannot trigger another alias")
                        continue
                    self.queued_lines.append(l)
                    # systems.utils.debug_print(l)
                

                return

        full_line = line
        line = " ".join(line.split()[1::]).strip()

        if full_line.lower() in shortcuts_to_commands:
            self.handle(shortcuts_to_commands[command])
            return

        command = command.lower()
        if command in one_letter_commands:
            script = getattr(self, commands[one_letter_commands[command]])

            
            
            self.last_command_used = one_letter_commands[command]
            self.send_line(
                commands[one_letter_commands[command]], msg_type=[MessageType.DEBUG]
            )

            triggered = self.trigger_manager.trigger_check_surrounding(player = self, line = f'{commands[one_letter_commands[command]]} {line}')
            if triggered:
                return
            script(line)
            return

        '''
        sorted_dict = dict(sorted(commands.items(), key=lambda item: len(item[0])))
        sorted_dict = dict(
            sorted(
                commands.items(),
                key=lambda item: (item[0].startswith("_"), len(item[0])),
            )
        )

        best_match, best_score = systems.utils.match_word(
            command, sorted_dict.keys(), get_score=True
        )
        '''

        

        if command not in self.best_cache:
            sorted_dict = dict(sorted(commands.items(), key=lambda item: len(item[0])))
            sorted_dict = dict(
                sorted(
                    commands.items(),
                    key=lambda item: (item[0].startswith("_"), len(item[0])),
                )
            )

            best_match, best_score = systems.utils.match_word(
                command, list(sorted_dict.keys()), get_score=True
            )

            self.best_cache[command] = [best_match, best_score]
        else:
            best_match = self.best_cache[command][0]
            best_score = self.best_cache[command][1]
            
        

        if best_score < 90 or command[0] != best_match[0]:
            if self.status == ActorStatusType.FIGHTING:
                if self.command_use(full_line, silent=True):
                    return

            self.send_line(
                f'You wrote "{command}" did you mean "{best_match}"?\nUse "help {best_match}" to learn more about this command.'
            )
            return

        script = getattr(self, commands[best_match])
        self.last_command_used = best_match
        self.send_line(
            "Command found: " + str(commands[best_match]), msg_type=[MessageType.DEBUG]
        )

        triggered = self.trigger_manager.trigger_check_surrounding(player = self, line = f'{commands[best_match]} {line}')
        if triggered:
            return

        script(line)

        if self.loaded:
            triggered = self.trigger_manager.trigger_check_surrounding(player = self, line = f'after_{commands[best_match]} {line}')


    def set_turn(self):
        if super().set_turn():
            #output_self = f"{self.prompt(self)} {Color.COMBAT_TURN}Your turn{Color.NORMAL}"
            #self.show_prompts()
            #self.send_line(output_self)

            #text = f'{Color.COMBAT_TURN}Your turn{Color.NORMAL}'
            #self.send_line(text)

            if self.status != ActorStatusType.FIGHTING:
                return

            '''
            _text = f'{Color.COMBAT_TURN}Your turn{Color.NORMAL}'
            _order = list(self.room.get_actors(players_first = True).values()).copy()
            _order.remove(self)
            _prompts = self.show_prompts(order = _order, return_gmcp=True).strip()
            _prompt = self.prompt(self)
            output_self = f"{_prompts}\n{_prompt} {_text}"
            self.send_line(output_self)
            '''


            
            if not self.protocol.enabled_godot:
                _text0 = f'{Color.COMBAT_TURN}Your turn Overview{Color.NORMAL}'
                _text1 = ''#f'{Color.COMBAT_TURN}Your turn{Color.NORMAL}'
                if self.settings_manager.get_value(SETTINGS.VIEW_ASCII_ART_COMBAT):
                    _text1 = '\n'.join(self.get_packed_icons(status = self.status))
                _prompts = self.show_prompts(return_gmcp=True, status = self.status).strip()
                output_self = f"{_text0}\n{_text1}\n{_prompts}"
                self.send_line(output_self)
            else:
                _text1 = f'{Color.COMBAT_TURN}Your turn{Color.NORMAL}'
                if self.settings_manager.get_value(SETTINGS.VIEW_ASCII_ART_COMBAT):
                    _text1 += '\n'
                    _text1 += '\n'.join(self.get_packed_icons(status = self.status))
                output_self = f"{_text1}"
                self.send_line(output_self)

        # self.send_line(self.prompt(self))

    def finish_turn(self, force_cooldown=False):
        #self.trade_manager.trade_stop(silent=True)
        #self.duel_manager.duel_stop()
        
        #self.charging_mini_game.stop()
        super().finish_turn(force_cooldown=force_cooldown)
        # self.send_line(self.prompt(self))


# Compile all player functions
# grabs all imported functions inside of actors.player_only_functions
# and adds those functions to the player object
for func_name in dir(actors.player_only_functions.commands):
    func = getattr(actors.player_only_functions.commands, func_name)
    # Only assign functions to the Player class
    if callable(func):
        setattr(Player, func_name, func)
