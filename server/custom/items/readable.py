from configuration.constants.item_type import ItemType
from items.misc import Item
from custom.utils import CustomDialogQuestionList

class CustomReadable(Item):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.trigger_manager.trigger_add('read', self.trigger_read)

    def trigger_read(self, player, line):
        if len(line.split())<=1:
            return False
        items = player.get_item(line = " ".join(line.split()[1:]).strip(), search_mode='self_and_room')
        if items == None:
            return False
        if items[0] == self:
            output = items[0].identify(identifier=player)
            player.send_line(f"{player.pretty_name(identifier = player)} look at " + output)
            return True
        return False