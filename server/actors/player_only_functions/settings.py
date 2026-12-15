from configuration.constants.color import Color
from systems.utils import Table, match_word_get_list
from configuration.constants.actor_status_type import ActorStatusType
BANNED_ALIASES = [
    "settings",
    "help",
    "alias",
    "reset",
]  # this gets set in actors.player_only_functions.commands


class SETTINGS:
    GODMODE = 'Godmode'
    GMCP = "Gmcp"
    GODOT = "Godot"
    ALIAS = "Alias"
    EGO = 'Ego'
    LOOK = "Look"
    VIEW_ROOM = "ViewRoom"
    VIEW_MAP = "ViewMap"
    NEW_ROOM_SPLIT = "ClearRoom"
    VIEW_ASCII_ART = "ViewAsciiArt"
    VIEW_ASCII_ART_FLOOR = "ViewFloorArt"
    VIEW_ASCII_ART_ROOM = "ViewRoomArt"
    VIEW_ASCII_ART_COMBAT = "ViewCombatArt"
    LOOK_CODE_MANUAL = "LookOrder"
    PVP = "Pvp"
    RESET = "Reset"
    LOGOUT = "Logout"
    DEBUG = "Debug"
    #PWD = "Password"
    #USR = "Username"  # not in LIST_SETTINGS
    NAME = 'Name'
    #EMAIL = "Email"
    AUTO_BATTLER = "AutoBattler"
    SHORT_ROOM_DESCRIPTIONS = 'Brief'
    PROMPT = "Prompt"
    COLOR = "Color"
    ECHO = 'Echo'
    VOL_MASTER = 'MasterVolume'
    VOL_EFFECTS = 'EffectsVolume'
    VOL_MUSIC = 'MusicVolume'
    MUTE_WALK = 'MuteWalk'
    LIST_SETTINGS = [
        GODMODE,
        GMCP,
        GODOT,
        ECHO,
        ALIAS,
        EGO,
        VIEW_ROOM,
        VIEW_MAP,
        NEW_ROOM_SPLIT,
        VIEW_ASCII_ART,
        VIEW_ASCII_ART_FLOOR,
        VIEW_ASCII_ART_ROOM,
        VIEW_ASCII_ART_COMBAT,
        LOOK_CODE_MANUAL,
        PVP,
        RESET,
        LOGOUT,
        DEBUG,
        #PWD,
        #USR,
        NAME,
        #EMAIL,
        PROMPT,
        AUTO_BATTLER,
        SHORT_ROOM_DESCRIPTIONS,
        VOL_MASTER,VOL_EFFECTS,VOL_MUSIC,
        MUTE_WALK,
        #COLOR,  
    ]


LIST_ON = ["on", "true", "enabled", "enable", "1"]
LIST_OFF = ["off", "false", "disabled", "disable", "0"]


class Settings:
    def __init__(self, actor):
        self.actor = actor
        self.info = {   
            SETTINGS.GODMODE:                   "only for admins, obviously",
            SETTINGS.GMCP:                      "Use gmcp",
            SETTINGS.GODOT:                     "Use godot client features",
            SETTINGS.ECHO:                      "Echo the last input sent",
            SETTINGS.VIEW_ROOM:                 "Display room information on movement",
            SETTINGS.VIEW_MAP:                  "Display ascii map on movement",
            SETTINGS.NEW_ROOM_SPLIT:            "Clear the screen when entering new room (godot only)",
            SETTINGS.VIEW_ASCII_ART:            "Display icons for mobs",
            SETTINGS.VIEW_ASCII_ART_FLOOR:      "Display floor ascii art when looking",
            SETTINGS.VIEW_ASCII_ART_ROOM:       "Display icons when looking in rooms",
            SETTINGS.VIEW_ASCII_ART_COMBAT:     "Display icons during combat",
            SETTINGS.LOOK_CODE_MANUAL:          "Order of room information",
            SETTINGS.DEBUG:                     "Debug information",
            SETTINGS.ALIAS:                     "Shortcuts for long commands, \"help alias\" for more info",
            #SETTINGS.EGO:                      "EXP gain increased by 25% of ego, damage taken +100% of ego, damage dealt is damage/ego",
            SETTINGS.EGO:                       "Increase the difficulty (and rewards) for yourself only",
            SETTINGS.PROMPT:                    "\"Help prompt\" for more info",
            #SETTINGS.EMAIL:                    "Recovery email address",
            #SETTINGS.AUTO_BATTLER:             "Automatically use offensive skills in combat, disables itself if you do ANYTHING in combat",
            SETTINGS.AUTO_BATTLER:              "Automatically use offensive skills in combat",
            SETTINGS.SHORT_ROOM_DESCRIPTIONS:   'Shorten room descriptions',
            SETTINGS.VOL_MASTER:                "The Master volume, ranging from 0 to 100",
            SETTINGS.VOL_EFFECTS:               "The Sound Effect volume, ranging from 0 to 100",
            SETTINGS.VOL_MUSIC:                 "The Music volume, ranging from 0 to 100",
            SETTINGS.MUTE_WALK:                 "Dont print player movement",
            }
        self.defaults = {
            SETTINGS.GODMODE: False,
            SETTINGS.GMCP: True,
            SETTINGS.GODOT: False,
            SETTINGS.ECHO: True,
            SETTINGS.VIEW_ROOM: True,
            SETTINGS.NEW_ROOM_SPLIT: True,
            SETTINGS.VIEW_MAP: True,
            SETTINGS.VIEW_ASCII_ART: True,
            SETTINGS.VIEW_ASCII_ART_FLOOR: True,
            SETTINGS.VIEW_ASCII_ART_ROOM: False,
            SETTINGS.VIEW_ASCII_ART_COMBAT: False,
            SETTINGS.LOOK_CODE_MANUAL: "edabcf",
            SETTINGS.DEBUG: False,
            SETTINGS.ALIAS: {},
            SETTINGS.EGO: 1,
            SETTINGS.PROMPT: "p0",
            SETTINGS.AUTO_BATTLER: False,
            SETTINGS.SHORT_ROOM_DESCRIPTIONS: True,
            #SETTINGS.EMAIL: "",
            SETTINGS.VOL_MASTER: 100,
            SETTINGS.VOL_EFFECTS: 75,
            SETTINGS.VOL_MUSIC: 50,
            SETTINGS.MUTE_WALK: False,
            SETTINGS.COLOR: {
                "@normal":              "",
                #"@back":                "\x1b[0;00x",
                "@error":               "",
                "@important":           "",
                "@tooltip":             "",
                "@description":         "",
                "@name_player":         "",
                "@name_admin":          "",
                "@name_enemy":          "",
                "@name_npc":            "",
                "@room_name":           "",
                "@room_description":    "",
                "@room_name_safe":      "",
                "@room_name_instanced": "",
                "@quest_name":          "",
                "@quest_description":   "",
                "@map_player":          "",
                "@map_important":       "",
                "@map_normal":          "",
                "@map_room":            "",
                "@map_path":            "",
                "@item_keep":           "",
                "@item_equipped":       "",
                "@item_trading":        "",
                "@item_new":            "",
                "@item_material":       "",
                "@damage_pure":         "",
                "@damage_physical":     "",
                "@damage_magical":      "",
                "@damage_healing":      "",
                "@combat_turn":         "",
                "@stat_life":           "",
                "@stat_hold":           "",
                "@stat_ward":           "",
            },
        }

        # self.prompt_default2 = '[@bred#HP#@normal/@bred#HPMAX#@normal | @bred#PHYARM#@normal/@bred#PHYARMMAX#@normal] [@bcyan#MP#@normal/@bcyan#MPMAX#@normal | @bcyan#MAGARM#@normal/@bcyan#MAGARMMAX#@normal]>'
        # self.prompt_default = '[@bred#HP%#@normal% | @bred#PHYARM%#@normal%] [@bcyan#MP%#@normal% | @bcyan#MAGARM%#@normal%]>' + self.prompt_default2
        # self.prompt_default = '[@bred#HP%#@normal%|@bred#PHYARM%#@normal%] [@bcyan#MP%#@normal%|@bcyan#MAGARM%#@normal%]>'
        self.prompt_default = {
            "p2": "<@green#LIFE#/#LLIFEMAX#@bgreenL@yellow#HOLD#/#LHOLDMAX#@byellowH@cyan#WARD#/#LWARDMAX#@bcyanW@normal>",
            "p1": "<@green#LIFE%#@bgreen% @yellow#HOLD%#@byellow% @cyan#WARD%#@bcyan%@normal>",
            "p0": "<@green#LIFE#@bgreenL@yellow#HOLD#@byellowH@cyan#WARD#@bcyanW@normal>",
        }

        self.settings = {}

    def true_or_false(self, value):
        _value = str(value)
        if _value.lower() in LIST_ON:
            return True
        if _value.lower() in LIST_OFF:
            return False
        return False

    def true_or_false_or_str(self, value):
        _value = str(value)
        if _value.lower() in LIST_ON:
            return True
        if _value.lower() in LIST_OFF:
            return False
        return value

    def get_value(self, key):
        if key not in self.defaults:
            return 0

        if key not in self.settings:
            val = self.defaults[key]
        else:
            val = self.settings[key]
        return val

    def command_settings(self, line):
        original_line = line
        line = line.split()

        command = match_word_get_list(line[0], SETTINGS.LIST_SETTINGS)
        command = command[0][0]
        # self.actor.send_line(f'{line}, {command}')
        match command:
            case SETTINGS.RESET:
                self.actor.send_line("All settings reset to default")
                #email = self.actor.settings_manager.get_value(SETTINGS.EMAIL)
                self.actor.settings_manager = Settings(self.actor)
                #self.actor.settings_manager.settings[SETTINGS.EMAIL] = email
                return

            case SETTINGS.GODMODE:
                if len(line) == 1:
                    self.actor.send_line("GODMODE setting needs an argument (on or off?)")
                    return
                value = line[1]
                self.settings[SETTINGS.GODMODE] = self.true_or_false(value)
                self.actor.protocol.enabled_gmcp = self.true_or_false(value)
                self.actor.send_line(f"GODMODE enabled: {self.true_or_false(value)}")
            
            case SETTINGS.ECHO:
                if len(line) == 1:
                    self.actor.send_line(
                        "Echo setting needs an argument (on or off?)"
                    )
                    return
                value = line[1]
                self.settings[SETTINGS.ECHO] = self.true_or_false(value)
                self.actor.send_line(
                    f"Echo enabled: {self.settings[SETTINGS.ECHO]}"
                )

            case SETTINGS.COLOR:
                if len(line) == 1:  # view aliases
                    self.actor.send_line("View colors")
                    output = ""
                    if SETTINGS.COLOR not in self.settings:
                        self.actor.send_line("No colors")
                        return
                    for alias in self.settings[SETTINGS.COLOR]:
                        output += f"{alias} = {self.settings[SETTINGS.COLOR][alias]}\n"
                    self.actor.send_line(output)
                    return
                if len(line) == 2:  # clear an alias
                    alias = line[1]
                    if alias in self.settings[SETTINGS.COLOR]:
                        self.actor.send_line(f'Clear color "{alias}"')
                        del self.settings[SETTINGS.COLOR][alias]
                    return
                if len(line) >= 3:  # set an alias
                    alias = line[1]
                    string = " ".join(line[2::]).strip()
                    self.actor.send_line(f"{alias} = {string}")
                    if SETTINGS.COLOR not in self.settings:
                        self.settings[SETTINGS.COLOR] = {}
                    self.settings[SETTINGS.COLOR][alias] = string
                    return

            case SETTINGS.ALIAS:
                if len(line) == 1:  # view aliases
                    self.actor.send_line("View aliasses")
                    output = ""
                    if SETTINGS.ALIAS not in self.settings:
                        self.actor.send_line("No aliases")
                        return

                    for alias in self.settings[SETTINGS.ALIAS]:
                        output += f"{alias} = {self.settings[SETTINGS.ALIAS][alias]}\n"
                    self.actor.send_line(output)
                    return
                if len(line) == 2:  # clear an alias
                    alias = line[1]
                    if alias in self.get_value(SETTINGS.ALIAS):
                        self.actor.send_line(f'Clear alias "{alias}"')
                        del self.settings[SETTINGS.ALIAS][alias]
                    else:
                        self.actor.send_line(f'No "{alias}" alias')
                    return
                if len(line) >= 3:  # set an alias
                    alias = line[1]
                    if alias in BANNED_ALIASES:
                        self.actor.send_line(f"You can't set {alias} as an alias")
                        return

                    string = " ".join(line[2::]).strip()
                    self.actor.send_line(f"{alias} = {string}")
                    if SETTINGS.ALIAS not in self.settings:
                        self.settings[SETTINGS.ALIAS] = {}
                    self.settings[SETTINGS.ALIAS][alias] = string
                    return
            
            case SETTINGS.EGO:
                if self.actor.status == ActorStatusType.FIGHTING:
                    self.actor.send_line('You cannot set ego while fighting')
                    return

                try:
                    value = line[1]
                    value = float(value)
                    if value < 1:
                        self.actor.send_line('You cannot set your ego below 1 ("set ego 1" is default)')
                        return
                    if value > 10:
                        self.actor.send_line('You cannot set your ego above 10 ("set ego 1" is default)')
                        return
                    if not type(self.actor.room).__name__ == 'tavern_room':
                        self.actor.send_line('You can only set ego in the tavern ("set ego 1" is default)')
                        return
                    self.actor.send_line(f"Ego: {value}")
                    self.settings[SETTINGS.EGO] = value
                except (ValueError, IndexError):
                    self.actor.send_line(f"Ego: {self.get_value(SETTINGS.EGO)}")

            case SETTINGS.GMCP:
                if len(line) == 1:
                    self.actor.send_line("GMCP setting needs an argument (on or off?)")
                    return
                value = line[1]
                self.settings[SETTINGS.GMCP] = self.true_or_false(value)
                self.actor.protocol.enabled_gmcp = self.true_or_false(value)
                self.actor.send_line(f"GMCP enabled: {self.true_or_false(value)}")

            case SETTINGS.GODOT:
                if len(line) == 1:
                    self.actor.send_line("GODOT setting needs an argument (on or off?)")
                    return
                value = line[1]
                self.settings[SETTINGS.GODOT] = self.true_or_false(value)
                self.actor.protocol.enabled_godot = self.true_or_false(value)
                self.actor.send_line(f"GODOT enabled: {self.true_or_false(value)}")

            case SETTINGS.VIEW_MAP:
                if len(line) == 1:
                    self.actor.send_line(
                        "View Map setting needs an argument (on or off?)"
                    )
                    return
                value = line[1]
                self.settings[SETTINGS.VIEW_MAP] = self.true_or_false(value)
                self.actor.send_line(
                    f"View Map enabled: {self.settings[SETTINGS.VIEW_MAP]}"
                )

            case SETTINGS.NEW_ROOM_SPLIT:
                if len(line) == 1:
                    self.actor.send_line(
                        "Clear Room setting needs an argument (on or off?)"
                    )
                    return
                value = line[1]
                self.settings[SETTINGS.NEW_ROOM_SPLIT] = self.true_or_false(value)
                self.actor.send_line(
                    f"Clear Room enabled: {self.settings[SETTINGS.NEW_ROOM_SPLIT]}"
                )


            case SETTINGS.VIEW_ASCII_ART:
                if len(line) == 1:
                    self.actor.send_line(
                        "View Ascii Art setting needs an argument (on or off?)"
                    )
                    return
                value = line[1]
                self.settings[SETTINGS.VIEW_ASCII_ART] = self.true_or_false(value)
                self.actor.send_line(
                    f"View Ascii Art enabled: {self.settings[SETTINGS.VIEW_ASCII_ART]}"
                )

            case SETTINGS.VIEW_ASCII_ART_FLOOR:
                if len(line) == 1:
                    self.actor.send_line(
                        "View Floor Art setting needs an argument (on or off?)"
                    )
                    return
                value = line[1]
                self.settings[SETTINGS.VIEW_ASCII_ART_FLOOR] = self.true_or_false(value)
                self.actor.send_line(
                    f"View Floor Art enabled: {self.settings[SETTINGS.VIEW_ASCII_ART_FLOOR]}"
                )
            
            case SETTINGS.VIEW_ASCII_ART_ROOM:
                if len(line) == 1:
                    self.actor.send_line(
                        "View Ascii Art Room setting needs an argument (on or off?)"
                    )
                    return
                value = line[1]
                self.settings[SETTINGS.VIEW_ASCII_ART_ROOM] = self.true_or_false(value)
                self.actor.send_line(
                    f"View Ascii Art Room enabled: {self.settings[SETTINGS.VIEW_ASCII_ART_ROOM]}"
                )

            case SETTINGS.VIEW_ASCII_ART_COMBAT:
                if len(line) == 1:
                    self.actor.send_line(
                        "View Ascii Art Combat setting needs an argument (on or off?)"
                    )
                    return
                value = line[1]
                self.settings[SETTINGS.VIEW_ASCII_ART_COMBAT] = self.true_or_false(value)
                self.actor.send_line(
                    f"View Ascii Art Combat enabled: {self.settings[SETTINGS.VIEW_ASCII_ART_COMBAT]}"
                )

            case SETTINGS.LOOK_CODE_MANUAL:
                prompt = " ".join(original_line.split()[1:])
                from configuration.constants.look_codes import CODES
                string = []
                for c in CODES:
                    string.append(f'{c} = {CODES[c]}')
                string = '\n'.join(string)
                self.actor.send_line(
                    f'Look Codes:\n{string}"'
                )
                if prompt != " " and prompt != "":
                    self.settings[SETTINGS.LOOK_CODE_MANUAL] = prompt
                self.actor.send_line(
                    f'Default Look Order is: "{self.defaults[SETTINGS.LOOK_CODE_MANUAL]}"'
                )
                self.actor.send_line(
                    f'Current Look Order is: "{self.get_value(SETTINGS.LOOK_CODE_MANUAL)}"'
                )
                return
                

            case SETTINGS.VIEW_ROOM:
                if len(line) == 1:
                    self.actor.send_line(
                        "View Room setting needs an argument (on or off?)"
                    )
                    return
                value = line[1]
                self.settings[SETTINGS.VIEW_ROOM] = self.true_or_false(value)
                self.actor.send_line(
                    f"View Room enabled: {self.settings[SETTINGS.VIEW_ROOM]}"
                )

            case SETTINGS.DEBUG:
                if len(line) == 1:
                    self.actor.send_line("Debug setting needs an argument (on or off?)")
                    return
                value = line[1]
                self.settings[SETTINGS.DEBUG] = self.true_or_false(value)
                self.actor.send_line(f"Debug enabled: {self.settings[SETTINGS.DEBUG]}")

            case SETTINGS.LOGOUT:
                proto = self.actor.protocol
                proto.unload_actor()
                proto.change_state(proto.LOGIN_OR_REGISTER)

                """
                case SETTINGS.USR:
                    proto = self.actor.protocol
                    password = proto.password
                    username = " ".join(original_line.split()[1:])
                    succ = proto.register_account_changes(username, password)
                    if succ and proto.guest:
                        proto.guest = False
                        proto.actor.send_line(
                            f'{Color.GOOD}This account is no longer a guest account\n{Color.IMPORTANT}REMEMBER: You should set a password with "settings password <new password>"{Color.NORMAL}'
                        )
                        
                case SETTINGS.PWD:
                    proto = self.actor.protocol
                    if proto.guest:
                        proto.actor.send_line(
                            f"{Color.BAD}You are currently a guest, you need to set a new username before changing your password{Color.NORMAL}"
                        )
                        return

                    password = " ".join(original_line.split()[1:])
                    username = proto.username
                    # proto.guest = False
                    proto.register_account_changes(username, password)

                

                case SETTINGS.EMAIL:
                    proto = self.actor.protocol
                    if proto.guest:
                        proto.actor.send_line(
                            f"{Color.BAD}You are currently a guest, you need to set a new username before changing your email{Color.NORMAL}"
                        )
                        return

                    # print(original_line)
                    email = " ".join(original_line.split()[1:])
                    if email == "":
                        if SETTINGS.EMAIL in self.settings:
                            self.actor.send_line(
                                f'Your current email is "{Color.GOOD}{self.settings[SETTINGS.EMAIL]}{Color.NORMAL}".'
                            )
                        else:
                            self.actor.send_line(
                                f'You dont have email set, please set your email with "{Color.GOOD}settings email [your@email.com]{Color.NORMAL}".'
                            )
                        return
                    self.settings[SETTINGS.EMAIL] = email
                    password = proto.password
                    username = proto.username
                    succ = proto.register_account_changes(username, password)
                    self.actor.send_line(
                        f'Your email is now "{Color.GOOD}{self.settings[SETTINGS.EMAIL]}{Color.NORMAL}".'
                    )
                """

            case SETTINGS.NAME:
                if len(line) == 1:
                    self.actor.send_line(
                        "Name settings needs a new value for a name"
                    )
                    return
                _name = line[1]
                succ = self.actor.protocol.try_this_actor_name(_name)
                if not succ:
                    
                    return
                self.actor.send_line(
                    f"New name set to \"{_name}\""
                )
                self.actor.name = _name

            case SETTINGS.PROMPT:
                prompt = " ".join(original_line.split()[1:])
                if prompt == " " or prompt == "":
                    self.actor.send_line(
                        f'Current prompt is: "{self.get_value(SETTINGS.PROMPT)}"',
                        color=False,
                    )
                    if self.get_value(SETTINGS.PROMPT) in self.prompt_default:
                        self.actor.send_line(
                            f'\nPrompt {self.get_value(SETTINGS.PROMPT)} is a builting prompt\nWhich looks like this:"{self.prompt_default[self.get_value(SETTINGS.PROMPT)]}"',
                            color=False,
                        )
                    return
                if prompt in self.prompt_default:
                    self.settings[SETTINGS.PROMPT] = self.defaults[SETTINGS.PROMPT]
                else:
                    self.settings[SETTINGS.PROMPT] = prompt
                # proto.register_account_changes(username, password)
            
            case SETTINGS.AUTO_BATTLER:
                if len(line) == 1:
                    self.actor.send_line(
                        "AutoBattler setting needs an argument (on or off?)"
                    )
                    return
                value = line[1]
                self.settings[SETTINGS.AUTO_BATTLER] = self.true_or_false(value)
                self.actor.send_line(
                    f"AutoBattler enabled: {self.settings[SETTINGS.AUTO_BATTLER]}"
                )

            case SETTINGS.SHORT_ROOM_DESCRIPTIONS:
                if len(line) == 1:
                    self.actor.send_line(
                        "Brief setting needs an argument (on or off?)"
                    )
                    return
                value = line[1]
                self.settings[SETTINGS.SHORT_ROOM_DESCRIPTIONS] = self.true_or_false(value)
                self.actor.send_line(
                    f"Brief enabled: {self.settings[SETTINGS.SHORT_ROOM_DESCRIPTIONS]}"
                )

            case SETTINGS.VOL_MASTER:
                if len(line) == 1:
                    self.actor.send_line(
                        "MasterVolume needs value 0-100"
                    )
                    return
                try:
                    value = int(line[1])
                    if value < 0 or value > 100: value = int('lol')
                except ValueError:
                    self.actor.send_line(
                        "MasterVolume needs value 0-100"
                    )
                    return
                self.settings[SETTINGS.VOL_MASTER] = value
                _master = self.actor.settings_manager.get_value(SETTINGS.VOL_MASTER)
                _effects = self.actor.settings_manager.get_value(SETTINGS.VOL_EFFECTS)
                _music = self.actor.settings_manager.get_value(SETTINGS.VOL_MUSIC)
                self.actor.protocol.send_gmcp({"vol": _master},   "Client.Media.VolumeMaster")
                self.actor.protocol.send_gmcp({"vol": _effects},  "Client.Media.VolumeEffects")
                self.actor.protocol.send_gmcp({"vol": _music},    "Client.Media.VolumeMusic")
                self.actor.send_line(f'MasterVolume set to: {value}')
            case SETTINGS.VOL_EFFECTS:
                if len(line) == 1:
                    self.actor.send_line(
                        "EffectsVolume needs value 0-100"
                    )
                    return
                try:
                    value = int(line[1])
                    if value < 0 or value > 100: value = int('lol')
                except ValueError:
                    self.actor.send_line(
                        "EffectsVolume needs value 0-100"
                    )
                    return
                self.settings[SETTINGS.VOL_EFFECTS] = value
                _master = self.actor.settings_manager.get_value(SETTINGS.VOL_MASTER)
                _effects = self.actor.settings_manager.get_value(SETTINGS.VOL_EFFECTS)
                _music = self.actor.settings_manager.get_value(SETTINGS.VOL_MUSIC)
                self.actor.protocol.send_gmcp({"vol": _master},   "Client.Media.VolumeMaster")
                self.actor.protocol.send_gmcp({"vol": _effects},  "Client.Media.VolumeEffects")
                self.actor.protocol.send_gmcp({"vol": _music},    "Client.Media.VolumeMusic")
                self.actor.send_line(f'EffectsVolume set to: {value}')
            case SETTINGS.VOL_MUSIC:
                if len(line) == 1:
                    self.actor.send_line(
                        "MusicVolume needs value 0-100"
                    )
                    return
                try:
                    value = int(line[1])
                    if value < 0 or value > 100: value = int('lol')
                except ValueError:
                    self.actor.send_line(
                        "MusicVolume needs value 0-100"
                    )
                    return
                self.settings[SETTINGS.VOL_MUSIC] = value
                _master = self.actor.settings_manager.get_value(SETTINGS.VOL_MASTER)
                _effects = self.actor.settings_manager.get_value(SETTINGS.VOL_EFFECTS)
                _music = self.actor.settings_manager.get_value(SETTINGS.VOL_MUSIC)
                self.actor.protocol.send_gmcp({"vol": _master},   "Client.Media.VolumeMaster")
                self.actor.protocol.send_gmcp({"vol": _effects},  "Client.Media.VolumeEffects")
                self.actor.protocol.send_gmcp({"vol": _music},    "Client.Media.VolumeMusic")
                self.actor.send_line(f'MusicVolume set to: {value}')
            case SETTINGS.MUTE_WALK:
                if len(line) == 1:
                    self.actor.send_line(
                        "MuteWalk setting needs an argument (on or off?)"
                    )
                    return
                value = line[1]
                self.settings[SETTINGS.MUTE_WALK] = self.true_or_false(value)
                self.actor.send_line(
                    f"MuteWalk enabled: {self.settings[SETTINGS.MUTE_WALK]}"
                )



def command_settings(self, line):
    if line == "":
        output = ""

        s0 = self.settings_manager.defaults
        s1 = self.settings_manager.settings
        t = Table(3, 1)

        t.add_data("Setting")
        t.add_data("Value")
        t.add_data("Hint")

        for i in s0:
            if i == SETTINGS.COLOR:
                continue

            _default = True
            s = s0
            col = Color.NORMAL
            #col = Color.BAD
            if i in s1:
                _default = False
                s = s1
                #col = Color.GOOD

            t.add_data(i, col=col)
                
            if i in [SETTINGS.COLOR, SETTINGS.ALIAS, SETTINGS.PROMPT, SETTINGS.LOOK_CODE_MANUAL]:
                t.add_data(f"Special")
                if i in self.settings_manager.info:
                    t.add_data(self.settings_manager.info[i])
                else:
                    t.add_data("")
                continue

            t.add_data(s[i])

            if i in self.settings_manager.info:
                t.add_data(self.settings_manager.info[i])
            else:
                t.add_data("")

            

        output = t.get_table() + '\nType "set <setting>" to view vlaue of "Special"'
        output += '\nType "set username <new username>" to change your name'
        output += '\nType "set password <new password>" to change your name'
        output += '\nType "set logout" to log out of jorm'
        output += '\nType "set reset" reset all settings'
        self.send_line(output)
        return

    self.settings_manager.command_settings(line)
