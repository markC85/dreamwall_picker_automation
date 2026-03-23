from maya import cmds
import dwpicker
from dwpicker.templates import BUTTON
import json
import re
import logging
from pathlib import Path

LOG = logging.getLogger(__name__)
LOG.setLevel("DEBUG")


def generate_new_picker_file(json_path: str, rig_key_words: dict) -> None:
    """
    Generate a blank picker json file for dreamwall

    Args:
        json_path (str): This is the path to save the json file you are creating
        rig_key_words (dict): key words for the rig you are using that are unique to the rig
    """
    picker_data = {
        "general": {
            "name": rig_key_words["picker_name"],
            "version": [1, 0, 4],
            "panels.as_sub_tab": False,
            "panels.orientation": "vertical",
            "panels.zoom_locked": [False],
            "panels.colors": [None],
            "panels.names": ["Panel 1"],
            "menu_commands": [],
            "hidden_layers": [],
            "panels": [[1.0, [1.0]]],
        },
        "shapes": [],
    }

    with open(json_path, "w") as f:
        json.dump(picker_data, f, indent=2)

    LOG.info(f"Created the new Dreamwall Picker {rig_key_words['picker_name']}")
    LOG.debug(f"JSON location: {json_path}")


def read_json_file(json_path: str, rig_key_words: dict) -> dict:
    """
    This will read a json file and return its data.

    Args:
        json_path (str): this is the path to the json file
        rig_key_words (dict): key words for the rig you are using that are unique to the rig

    Returns:
        picker_data (dict): This is the data for the picker
    """
    if not Path(json_path).exists():
        LOG.info("JSON file not found so we are going to create it now.")
        LOG.debug(f"JSON file path: {json_path}")
        generate_new_picker_file(json_path, rig_key_words)

    with open(json_path, "r") as f:
        picker_data = json.load(f)

    LOG.info("We read the json file provided")
    LOG.debug(f"JSON location: {json_path}")

    return picker_data


def save_json_file(json_path: str) -> None:
    """
    save out the json file for the dreamwall picker

    Args:
        json_path (str): this is the path to save the jason file to
    """
    picker = dwpicker.current()
    doc = picker.document  # get the current picker data

    with open(json_path, "w") as f:
        json.dump(doc.data, f, indent=2)

    LOG.info("We wrote the json file provided")
    LOG.debug(f"JSON location: {json_path}")


def add_button(options: dict, rig_key_words: dict, refresh_ui: bool = True) -> None:
    """
    This will add a button to your canvase for dreamwall picker

    Args:
        options (dict): this is shape options you can see all the flags in dwpicker.templates.BUTTON
        rig_key_words (dict): key words for the rig you are using that are unique to the rig
        refresh_ui (bool): this update the ui. Can be disabled for loop purpose.
    """
    button = BUTTON.copy()
    button.update(options)
    picker = dwpicker.current()
    if picker is None and Path(json_path).exists() is False:
        LOG.info("No picker found in dreamwall creating it now.")
        generate_new_picker_file(json_path, rig_key_words)
        dwpicker.open_picker_file(json_path)
        picker = dwpicker.current()
        picker.document.add_shapes([button])
        if refresh_ui:
            picker.document.changed.emit()
    elif picker is None and Path(json_path).exists():
        dwpicker.open_picker_file(json_path)
        picker = dwpicker.current()
        picker.document.add_shapes([button])
        if refresh_ui:
            picker.document.changed.emit()
    else:
        picker.document.add_shapes([button])
        if refresh_ui:
            picker.document.changed.emit()


def limb_build_location(
    json_path: str, anchor_point: str, rig_key_words: dict
) -> None | dict:
    """
    this is used to find the 'arnchor' point to build a limb off of based on
    another part of the picker body. For example the arms are build off the location
    of the chest or the legs could be built based off the location of the hips.

    Args:
        json_path (str): this is the path to the file
        anchor_point (str): this is the name of the control that we are going to build
                            the limb off of
        rig_key_words (dict): key words for the rig you are using that are unique to the rig

    Returns:
        canvas_location (dict | None): dictionary of where the control is located on the canvas
    """
    data = read_json_file(json_path, rig_key_words)

    control_canvase_location = {}

    for item in data["shapes"]:
        if item["text.content"] == anchor_point:
            control_canvase_location["shape_left"] = item["shape.left"]
            control_canvase_location["shape_top"] = item["shape.top"]
            control_canvase_location["shape_width"] = item["shape.width"]
            control_canvase_location["shape_height"] = item["shape.height"]

            LOG.debug(f"Found the keyword {anchor_point} provided")
            return control_canvase_location

    LOG.debug(
        f"We could not find the keyword you gave in the json file. Provided key word {anchor_point}"
    )
    return None


def build_center_body(
    json_path, center_body: dict, spacing: int, rig_key_words: dict
) -> None:
    """
    This will build out the controls
    for your characters 'center' points like
    head, neck, spine, and pelvis

    Args:
        json_path (str): this is the path to the json file to read
        center_body (dict): this is a dictionary of all
                                    the controls for your body
                                    that live down the cetner of the
                                    body
        spacing (int): this is the space between buttons
        rig_key_words (dict): key words for the rig you are using that are unique to the rig
    """
    # collect the name of all the control names in the json file
    json_data = read_json_file(json_path, rig_key_words)

    json_control_targets = [
        shape["action.targets"]
        for shape in json_data["shapes"]
        if shape["action.targets"]
    ]

    # this is the base of the button colors
    # and the size of the button
    button_base = {
        "shape.left": 0.0,
        "shape.top": 0.0,
        "bordercolor.normal": "#000000",
        "bordercolor.hovered": "#393939",
        "bordercolor.clicked": "#ffffff",
        "bgcolor.normal": "#fff000",
        "bgcolor.hovered": "#999762",
        "bgcolor.clicked": "#ff00aa",
        "text.color": "#000000",
    }

    # generate all the buttons for the center of the body
    for name, ctrl in center_body.items():
        button_base["text.content"] = name
        button_base["action.targets"] = [ctrl]

        if name == "Head":
            button_base["shape.height"] = 74.0
            button_base["shape.width"] = 68.0
            button_base["shape.left"] = button_base["shape.width"] / 2 * -1
        elif "Neck" in name:
            button_base["shape.height"] = 20.0
            button_base["shape.width"] = 40.0
            button_base["shape.left"] = button_base["shape.width"] / 2 * -1
        elif "Chest" in name:
            button_base["shape.height"] = 170.0
            button_base["shape.width"] = 140.0
            button_base["shape.left"] = button_base["shape.width"] / 2 * -1
        elif name == "COG":
            button_base["shape.height"] = 30.0
            button_base["shape.width"] = 140.0
            button_base["shape.left"] = button_base["shape.width"] / 2 * -1
            button_base["shape.top"] += 260.0
        elif name == "Hip":
            button_base["shape.height"] = 30.0
            button_base["shape.width"] = 140.0
            button_base["shape.left"] = button_base["shape.width"] / 2 * -1

        if button_base["action.targets"] not in json_control_targets:
            add_button(button_base, rig_key_words)
            LOG.debug(f"Created button {name}")
            LOG.debug(f"Curront button shape top: {button_base['shape.top']}")

        if name is "Chest":
            button_base["shape.top"] += spacing
        else:
            button_base["shape.top"] += spacing + button_base["shape.height"]

    LOG.info("Finished creating the body center controls")
    save_json_file(json_path)


def build_arm(
    json_path: str,
    anchor_point: str,
    side: str,
    spacing: int,
    rig_key_words: dict,
    arm_parts: dict,
    finger_names: dict,
) -> None:
    """
    Builds arm section for the dreamwall picker

    Args:
        json_path (str): this is the path of the json file
        anchor_point (str): this is the point to build the limb out from
        side (str): this is the string that is recognised for what side your building out on
        spacing (int): this is the amount of space between buttons
        rig_key_words (dict): key words for the rig you are using that are unique to the rig
        arm_parts (dict): this is a dictionary with button name key with value to the control to map to the button
        finger_names (dict): this is a dictionary of all the finger keywords used to build there controls
    """
    # collect the name of all the control names in the json file
    json_data = read_json_file(json_path, rig_key_words)

    if not json_data:
        raise ValueError(f"Could not find json file at {json_path}")

    json_control_targets = [
        shape["action.targets"]
        for shape in json_data["shapes"]
        if shape["action.targets"]
    ]

    control_canvase_location = limb_build_location(
        json_path, anchor_point, rig_key_words
    )

    if not control_canvase_location:
        raise ValueError(
            f"We could not find the key word you used. Could not find control with name {anchor_point}."
        )

    button_base = {
        "shape.left": 0.0,
        "shape.top": control_canvase_location["shape_top"],
        "shape.height": 30.0,
        "shape.width": 30.0,
        "bordercolor.normal": "#000000",
        "bordercolor.hovered": "#393939",
        "bordercolor.clicked": "#ffffff",
        "bgcolor.normal": "#fff000",
        "bgcolor.hovered": "#999762",
        "bgcolor.clicked": "#ff00aa",
        "text.color": "#000000",
    }

    if side is "left":
        button_base["shape.left"] = (
            control_canvase_location["shape_left"]
            + control_canvase_location["shape_width"]
            + spacing
        )
        button_base["bgcolor.normal"] = "#ff000f"
        button_base["bgcolor.hovered"] = "#f57b7b"
        button_base["text.color"] = "#ffffff"

    elif side is "right":
        button_base["shape.left"] = control_canvase_location["shape_left"] - spacing
        button_base["bgcolor.normal"] = "#000fff"
        button_base["bgcolor.hovered"] = "#87e1fa"
        button_base["text.color"] = "#ffffff"

    for name, ctrl in arm_parts.items():
        button_base["text.content"] = name
        button_base["action.targets"] = [ctrl]

        if name is "Collar":
            button_base["shape.height"] = 50.0
            button_base["shape.width"] = 100.0
            if side == "right":
                button_base["shape.left"] -= button_base["shape.width"]
        elif name is "T_Arm":
            button_base["shape.height"] = 100.0
            button_base["shape.width"] = 50.0
            if side == "left":
                button_base["shape.left"] += 50
        elif name is "B_Arm":
            button_base["shape.height"] = 100.0
            button_base["shape.width"] = 50.0
        elif name is "Hand":
            button_base["shape.height"] = 60.0
            button_base["shape.width"] = 90.0
            if side == "right":
                button_base["shape.left"] -= 40

        if button_base["action.targets"] not in json_control_targets:
            add_button(button_base, rig_key_words)
            LOG.info(f"Created button {name}")

        button_base["shape.top"] += spacing + button_base["shape.height"]

    # build the fingers
    finger_parts = finger_names["finger_parts"]
    # finger_parts = ['Thumb','Index','Mid','Ring','Pinkie']
    button_size = 100 / len(finger_parts) - spacing
    finger_base_location = button_base["shape.top"]

    if side == "right":
        button_base["shape.left"] += 90.0 - button_size

    # meta_tag = 'Meta'
    meta_tag = finger_names["meta_tag"]
    for finger in finger_parts:
        LOG.debug("\nThis is the pattern we are using for meta carpals:")
        LOG.debug(
            rf"^{rig_key_words['ctrl_id']}_{rig_key_words[side]}_F_{finger}_\d+_\d+$"
        )
        pattern = re.compile(
            # rf'^{rig_key_words["ctrl_id"]}_{rig_key_words[side]}_F_{finger}_\d+_\d+$'
            rf"^FK{finger}Finger\d+_{rig_key_words[side]}"
        )
        fingers = [item for item in cmds.ls(type="transform") if pattern.match(item)]

        LOG.debug(f"Fingers found: {fingers}")

        # check to see if meta carpals exsist for your finger
        pattern = re.compile(
            rf"^{rig_key_words['ctrl_id']}_{rig_key_words[side]}_F_{meta_tag}_{finger}_\d+_\d+$"
        )
        LOG.debug("This is the pattern we are using for meta carpals:")
        LOG.debug(
            rf"^{rig_key_words['ctrl_id']}_{rig_key_words[side]}_F_{meta_tag}_{finger}_\d+_\d+$"
        )
        meta_figners = [
            item for item in cmds.ls(type="transform") if pattern.match(item)
        ]
        if meta_figners:
            fingers = meta_figners + fingers

        for finger_ctrl in fingers:
            button_base["shape.height"] = button_size
            button_base["shape.width"] = button_size
            button_base["text.content"] = ""
            button_base["action.targets"] = [finger_ctrl]

            if side is "left":
                button_base["bgcolor.normal"] = "#ff000f"
                button_base["bgcolor.hovered"] = "#f57b7b"
                button_base["text.color"] = "#ffffff"

            elif side is "right":
                button_base["bgcolor.normal"] = "#000fff"
                button_base["bgcolor.hovered"] = "#87e1fa"
                button_base["text.color"] = "#ffffff"

            if button_base["action.targets"] not in json_control_targets:
                add_button(button_base, rig_key_words)
                LOG.info(f"Created button for the following ctrsl: {finger_ctrl}")

            button_base["shape.top"] += spacing + button_base["shape.height"]

        button_base["shape.height"] = button_size
        button_base["shape.width"] = button_size
        button_base["text.content"] = ""
        button_base["action.targets"] = fingers
        button_base["bgcolor.normal"] = "#7a0060"
        button_base["bgcolor.hovered"] = "#fa87c7"

        if button_base["action.targets"] not in json_control_targets:
            add_button(button_base, rig_key_words)
            LOG.info(f"Created button group for {finger}")

        if side == "right":
            button_base["shape.left"] -= spacing + button_size
        elif side == "left":
            button_base["shape.left"] += spacing + button_size
        button_base["shape.top"] = finger_base_location

    LOG.info(f">> Finished creating the {side} arm picker")
    save_json_file(json_path)


def build_leg(
    json_path: str,
    anchor_point: str,
    side: str,
    spacing: int,
    rig_key_words: dict,
    leg_parts: dict,
) -> None:
    """
    Builds leg section for the dreamwall picker

    Args:
        json_path (str): this is the path of the json file
        anchor_point (str): this is the point to build the limb out from
        side (str): this is the string that is recognised for what side your building out on
        spacing (int): this is the amount of space between buttons
        rig_key_words (dict): key words for the rig you are using that are unique to the rig
        leg_parts (dict): this is a dictionary with button name key with value to the control to map to the button
    """
    # collect the name of all the control names in the json file
    json_data = read_json_file(json_path, rig_key_words)

    json_control_targets = [
        shape["action.targets"]
        for shape in json_data["shapes"]
        if shape["action.targets"]
    ]

    control_canvase_location = limb_build_location(
        json_path, anchor_point, rig_key_words
    )

    if not control_canvase_location:
        raise ValueError(
            f"We could not find the key word you used."
            " Could not find control with name {anchor_point}."
        )

    button_width = (control_canvase_location["shape_width"] - 20 - spacing) / 2

    button_base = {
        "shape.top": control_canvase_location["shape_top"]
        + control_canvase_location["shape_height"]
        + spacing,
        "shape.height": 150.0,
        "shape.width": button_width,
        "bordercolor.normal": "#000000",
        "bordercolor.hovered": "#393939",
        "bordercolor.clicked": "#ffffff",
        "bgcolor.normal": "#fff000",
        "bgcolor.hovered": "#999762",
        "bgcolor.clicked": "#ff00aa",
        "text.color": "#000000",
    }

    if side is "left":
        button_base["shape.left"] = (
            control_canvase_location["shape_left"]
            + control_canvase_location["shape_width"]
            - button_width
        )
        button_base["bgcolor.normal"] = "#ff000f"
        button_base["bgcolor.hovered"] = "#f57b7b"
        button_base["text.color"] = "#ffffff"

    elif side is "right":
        button_base["shape.left"] = control_canvase_location["shape_left"]
        button_base["bgcolor.normal"] = "#000fff"
        button_base["bgcolor.hovered"] = "#87e1fa"
        button_base["text.color"] = "#ffffff"

    for name, ctrl in leg_parts.items():
        button_base["text.content"] = name
        button_base["action.targets"] = [ctrl]

        if name is "Ankle":
            button_base["shape.height"] = 50.0
        elif name is "Toe":
            button_base["shape.height"] = 50.0
            button_base["shape.width"] = 50.0

        if button_base["action.targets"] not in json_control_targets:
            add_button(button_base, rig_key_words)
            LOG.info(f"Created button {name}")

        if name is "Ankle" and side is "left":
            button_base["shape.left"] += spacing + button_base["shape.width"]
        elif name is "Ankle" and side is "right":
            button_base["shape.left"] -= 50 + spacing
        else:
            button_base["shape.top"] += spacing + button_base["shape.height"]

    LOG.info(f"Finished creating the {side} LEG picker part")
    save_json_file(json_path)


def build_utility_buttons(json_path: str, rig_key_words: dict):
    """
    This is a group of utility buttons for the picker

    Args:
        json_path (str): path to the json file for the picker
        rig_key_words (dict): dictionary of the key words for the rig
    """
    json_data = read_json_file(json_path, rig_key_words)

    geo_top_coordinates = set()
    geo_left_coordinates = set()

    # build a ancor point to build out the utility buttons
    for item in json_data["shapes"]:
        geo_top_coordinates.add(item["shape.top"])
        geo_left_coordinates.add(item["shape.left"])

    # get a list of all the controls that can be keyed
    all_ctrls = [
        item
        for item in cmds.ls(type="transform")
        if item.startswith(f"{rig_key_words['ctrl_id']}_")
        if cmds.listRelatives(item, type="nurbsCurve")
        if cmds.listAttr(item, keyable=True)
    ]

    button_base = {
        "shape.left": min(geo_left_coordinates),
        "shape.top": min(geo_top_coordinates) - 40 - spacing,
        "shape.height": 30.0,
        "shape.width": 100.0,
        "bordercolor.normal": "#000000",
        "bordercolor.hovered": "#393939",
        "bordercolor.clicked": "#ffffff",
        "bgcolor.normal": "#888888",
        "bgcolor.hovered": "#AAAAAA",
        "bgcolor.clicked": "#DDDDDD",
        "text.color": "#FFFFFF",
        "text.content": "Select All Ctrls",
        "action.targets": all_ctrls,
    }

    # collect the name of all the control names in the json file
    json_control_targets = [
        shape["action.targets"]
        for shape in json_data["shapes"]
        if shape["action.targets"]
    ]

    if button_base["action.targets"] not in json_control_targets:
        add_button(button_base, rig_key_words)
        LOG.info(f"Created button for all select control")


if __name__ == "__main__":
    """
    This is test code to get the functions working for
    building out a template for the dreamwall picker
    """
    # this is the json file that stores or creates the picker file
    json_path = r"D:\storage\rigs\stormtrooper\stormtrooper_dreamwall_picker.json"

    # save the file for reloading purposes
    try:
        save_json_file(json_path)
    except AttributeError:
        LOG.error("JSON file doesn't exist so we can't save it.")

    # this is the rig keywords that are unique to each rig
    rig_key_words = {
        "ctrl_id": "",
        "left": "L",
        "right": "R",
        "picker_name": "Stormtrooper",
    }

    # space between the character
    spacing = 10

    ###########################################
    ## Build Center Buttons
    ###########################################
    center_body = {
        "Head": "FKHead_M",
        "Neck_1": "FKNeck_M",
        "Chest_1": "FKChest_M",
        "Chest_2": "FKSpine1_M",
        "COG": "RootX_M",
        "Hip": "HipSwinger_M",
    }

    # build_center_body(json_path, center_body, spacing, rig_key_words)

    ###########################################
    ## Build Arm Buttons
    ###########################################
    anchor_point = "Chest_1"  # name of the controller in Dreamwall to look for

    # build the names out for the finger
    finger_names = {
        "finger_parts": ["Thumb", "Index", "Middle", "Ring", "Pinky"],
        "meta_tag": "",
    }

    arm_left = {
        "Collar": "FKScapula_L",
        "T_Arm": "FKShoulder_L",
        "B_Arm": "FKElbow_L",
        "Hand": "FKWrist_L",
    }
    side = "left"

    # build_arm(json_path, anchor_point, side, spacing, rig_key_words, arm_left, finger_names)

    arm_right = {
        "Collar": "FKScapula_R",
        "T_Arm": "FKShoulder_R",
        "B_Arm": "FKElbow_R",
        "Hand": "FKWrist_R",
    }
    side = "right"

    # build_arm(json_path, anchor_point, side, spacing, rig_key_words, arm_right,finger_names)

    ###########################################
    ## Build Leg Buttons
    ###########################################
    anchor_point = "Hip"
    leg_parts = {
        "T_Leg": "FKHip_L",
        "B_Leg": "FKKnee_L",
        "Ankle": "FKAnkle_L",
        "Toe": "FKToes_L",
    }
    side = 'left'
    build_leg(json_path, anchor_point, side, spacing, rig_key_words, leg_parts)

    leg_parts = {
        'T_Leg':'FKHip_R',
        'B_Leg':'FKKnee_R',
        'Ankle':'FKAnkle_R',
        'Toe':'FKToes_R'
    }
    side = 'right'
    build_leg(json_path, anchor_point, side, spacing, rig_key_words, leg_parts)

    ###########################################
    ## Build Utility Buttons
    ###########################################

    #build_utility_buttons(json_path, rig_key_words)
