import json
import os


def load_map():
    nodes = {}
    edges = {}
    all_data = {"nodes": {}, "edges": {}}

    MAP_DIRECTORY = "configuration/map/"
    for root, dirs, files in os.walk(MAP_DIRECTORY):
        for filename in files:
            if filename.endswith(".json"):
                file_path = os.path.join(root, filename)
                with open(file_path, "r") as file:
                    data = json.load(file)
                    for node in data["nodes"]:
                        data["nodes"][node]["data"]["from_file"] = file_path.replace(
                            MAP_DIRECTORY, ""
                        ).replace(".json", "")
                    all_data["nodes"].update(data["nodes"])
                    all_data["edges"].update(data["edges"])
                    # all_data['file'] = file_path.replace(MAP_DIRECTORY,'')
    '''
    # add extra edges
    for node in all_data["nodes"].values():

        dirs = {
            'north': {'x': 0, 'y': 64},
            'east': {'x': -64, 'y': 0},
            'south': {'x': 0, 'y': -64},
            'west': {'x': 64, 'y': 0},
        }

        tmp = 0
        for other_node in all_data["nodes"].values():
            tmp += 1
            for _dir in dirs:
                tmp += 1
                if (
                    other_node['position']['x'] + (dirs[_dir]['x'] * 1) == node['position']['x'] and 
                    other_node['position']['y'] + (dirs[_dir]['y'] * 1) == node['position']['y'] and 
                    other_node['data']['json'] != {}
                    ):
                    all_data["edges"][str(tmp)] = {
                        'data':
                        {
                            'id':str(tmp),
                            'source': node['data']['id'], 
                            'target': other_node['data']['id'],
                            'json':{'direction':_dir}
                        }
                    }
    '''


    

    for node in all_data["nodes"].values():
        data = node["data"]
        json_data = node["data"]["json"]
        room_id = data["from_file"] + "/" + data["id"]
        room_name = "somewhere"
        room_desc = "There is nothing noteworthy here"
        room_safe = False
        room_instanced = False
        room_doorway = False
        room_spawner = []
        room_from_file = data["from_file"]
        room_wall_data = "@normal:H:1001"
        room_floor_id = "DEFAULT"

        skip_loading = False

        if "id" in json_data:
            new_id = json_data["id"]

            if len(new_id) >= 1:
                if "!" == new_id[0]:
                    new_id = new_id.replace("!", "")
                    skip_loading = True

            new_id = data["from_file"] + "/" + new_id
            room_id = new_id

        for edge in all_data["edges"].values():
            edge_data = edge["data"]
            if edge_data["source"] == data["id"]:
                all_data["edges"][edge_data["id"]]["data"]["source"] = room_id
                all_data["edges"][edge_data["id"]]["data"]["original_source"] = data['id']
            if edge_data["target"] == data["id"]:
                all_data["edges"][edge_data["id"]]["data"]["target"] = room_id
                all_data["edges"][edge_data["id"]]["data"]["original_target"] = data['id']

        if skip_loading:
            continue

        if "name" in json_data:
            room_name = json_data["name"]

        if "description" in json_data:
            if type(json_data["description"]) == str:
                room_desc = json_data["description"]
            if type(json_data["description"]) == list:
                room_desc = "\n".join(json_data["description"])

        if "instanced" in json_data:
            room_instanced = json_data["instanced"]

        if "can_be_recall_site" in json_data:
            room_safe = json_data["can_be_recall_site"]

        if "doorway" in json_data:
            room_doorway = json_data["doorway"]

        if "spawner" in json_data:
            for i in [json_data["spawner"].split("\n")]:
                for x in i:
                    room_spawner.append(x.split(", "))

        if "wall_data" in json_data:
            room_wall_data = json_data["wall_data"]

        if "floor_id" in json_data:
            room_floor_id = json_data["floor_id"]

        # systems.utils.debug_print(room_spawner)
        nodes[room_id] = {
            "id": room_id,
            "name": room_name,
            "description": room_desc,
            "exits": [],
            "can_be_recall_site": room_safe,
            "instanced": room_instanced,
            "doorway": room_doorway,
            "spawner": room_spawner,
            "from_file": room_from_file,
            "wall_data": room_wall_data,
            "floor_id": room_floor_id,
            #'items': room_items
        }


        # systems.utils.debug_print(room_from_file, room_id)

    for edge in all_data["edges"].values():
        edge_data = edge["data"]
        json_data = edge_data["json"]

        if edge_data["source"] in nodes:
            new_exit = {
                "from": edge_data["source"],
                "to_room_id": edge_data["target"],
                "direction": "edge.data.json has no direction",
                "secret": False,
                "blocked": False,
                "item_required": None,
                "item_required_consume": False,
                "active_time_of_day": None,
                "active_quest_state": None,
                "delay_text": None
            }

            if "secret" in json_data:
                new_exit["secret"] = json_data["secret"]
            if "blocked" in json_data:
                new_exit["blocked"] = json_data["blocked"]
            if "delay_text" in json_data:
                new_exit["delay_text"] = json_data["delay_text"]
            if "direction" in json_data:
                new_exit["direction"] = json_data["direction"]
            else:
                _os = edge_data['original_source']
                _ot = edge_data['original_target']
                if all_data['nodes'][_os]['position']['x'] < all_data['nodes'][_ot]['position']['x']:
                    new_exit["direction"] = 'east'
                if all_data['nodes'][_os]['position']['x'] > all_data['nodes'][_ot]['position']['x']:
                    new_exit["direction"] = 'west'
                if all_data['nodes'][_os]['position']['y'] < all_data['nodes'][_ot]['position']['y']:
                    new_exit["direction"] = 'south'
                if all_data['nodes'][_os]['position']['y'] > all_data['nodes'][_ot]['position']['y']:
                    new_exit["direction"] = 'north'
            if "item_required" in json_data:
                new_exit["item_required"] = json_data["item_required"]
            if "item_required_consume" in json_data:
                new_exit["item_required_consume"] = json_data["item_required_consume"]
            if "active_time_of_day" in json_data:
                new_exit["active_time_of_day"] = json_data["active_time_of_day"]
            if "active_quest_state" in json_data:
                new_exit["active_quest_state"] = json_data["active_quest_state"]

            nodes[edge_data["source"]]["exits"].append(new_exit)

    return nodes


'''
if __name__ == "__main__":
    systems.utils.debug_print(load_map())
'''
