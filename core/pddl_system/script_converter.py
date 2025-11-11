#!/usr/bin/env python3
"""
Script Converter Module

This module converts PDDL action plans to VirtualHome executable scripts.
It handles object name resolution, fuzzy matching, and action translation.
"""

import os
import re


class ScriptConverter:
    """
    Converts PDDL plans to VirtualHome scripts.

    Handles:
    - PDDL action parsing
    - Object ID mapping and resolution
    - Fuzzy object name matching
    - VirtualHome action formatting
    """

    def __init__(self, comm):
        """
        Initialize the script converter.

        Args:
            comm: VirtualHome simulator communication instance
        """
        self.comm = comm
        self.current_task_id = None

    def pddl_to_virtualhome_script(self, pddl_solution, should_print=True):
        """
        Convert PDDL solution to VirtualHome script.

        Args:
            pddl_solution: PDDL solution string with action plan

        Returns:
            list: VirtualHome script commands
        """
        if should_print:
            print("Step 4: Converting PDDL to VirtualHome script")
            print("*" * 60)
            print(pddl_solution)
            print("*" * 60)


        # Extract actions from PDDL solution
        actions = []
        lines = pddl_solution.strip().split('\n')

        for line in lines:
            line = line.strip()
            if line:
                parts = re.split(r'\(|\)|, ', line)
                action_name = parts[0]
                params = parts[1:]
                actions.append((action_name, params))

        # Convert to VirtualHome script with proper sequencing
        vh_script = []
        # object_id_map = self._get_object_id_mapping()
        found_objects = set()  # Track what we've found

        for action_name, params in actions:
            # Convert the actual action
            vh_action = self._convert_pddl_action_to_vh(action_name, params)
            if vh_action:
                vh_script.append(f"<char0> {vh_action}")

                # Track objects we've found
                if action_name == 'find-object' and len(params) >= 2:
                    found_objects.add(params[1])
        if should_print:
            print(f"✅ Converted to VirtualHome script with {len(vh_script)} actions")
            for i, action in enumerate(vh_script):
                print(f"  {i+1}. {action}")

        # Save VirtualHome script to task-specific directory
        task_id = self.current_task_id if self.current_task_id is not None else 'unknown'
        task_dir = f"Output/vh_scripts/task_{task_id}"
        os.makedirs(task_dir, exist_ok=True)
        script_filename = os.path.join(task_dir, "virtualhome_script.txt")
        if should_print:
            print(f"Saving VirtualHome script to: {script_filename}")
        try:
            with open(script_filename, 'w') as f:
                f.write(f"VIRTUALHOME SCRIPT:\n")
                f.write("=" * 60 + "\n")
                for i, action in enumerate(vh_script):
                    f.write(f"{i+1}. {action}\n")
        except Exception as e:

            print(f"Warning: Could not save VirtualHome script file: {e}")

        return vh_script

    def _get_object_id_mapping(self):
        """
        Get mapping from object names to VirtualHome IDs.

        Returns:
            dict: Mapping of object names to IDs and original names
        """
        if not self.comm:
            return {}

        success, graph = self.comm.environment_graph()
        if not success:
            return {}

        mapping = {}
        # Track first instance of each object type
        first_of_type = {}

        for node in graph['nodes']:
            # Use original case from VirtualHome
            original_name = node['class_name']
            base_name = original_name.lower().replace(' ', '_')
            node_id = node['id']

            # Map base name to FIRST instance of that type (for consistency)
            if base_name not in first_of_type:
                first_of_type[base_name] = node_id
                mapping[base_name] = node_id
                mapping[f"{base_name}_original"] = original_name

            # Also map with ID suffix for specific references
            name_with_id = f"{base_name}_{node_id}"
            mapping[name_with_id] = node_id
            mapping[f"{name_with_id}_original"] = original_name

            # Add common aliases for better object resolution
            if 'remote' in base_name or 'control' in base_name:
                mapping['tvremote'] = node_id
                mapping['tv-remote'] = node_id
                mapping['tv_remote'] = node_id
                mapping['tvremote_original'] = original_name
                mapping['tv-remote_original'] = original_name
                mapping['tv_remote_original'] = original_name

        # Add room mappings dynamically from scene graph
        room_mapping = {}
        for node in graph['nodes']:
            class_lower = node['class_name'].lower()
            if any(room in class_lower for room in ['kitchen', 'bedroom', 'bathroom', 'living']):
                room_name = class_lower.replace(' ', '_')
                if room_name not in room_mapping:  # Use first instance
                    room_mapping[room_name] = node['id']

        # Add known room mappings
        if 'kitchen' in room_mapping:
            mapping['kitchen'] = room_mapping['kitchen']
        if 'bedroom' in room_mapping:
            mapping['bedroom'] = room_mapping['bedroom']
        if 'bathroom' in room_mapping:
            mapping['bathroom'] = room_mapping['bathroom']
        if 'livingroom' in room_mapping:
            mapping['livingroom'] = room_mapping['livingroom']

        # Fallback for home_office (usually bedroom)
        mapping['home_office'] = room_mapping.get('bedroom', mapping.get('bedroom', 74))

        return mapping

    def _fuzzy_object_match(self, target_name, object_map):
        """
        Fuzzy match object name with multiple strategies including spelling variations.

        Args:
            target_name: Target object name to match
            object_map: Dictionary of available objects

        Returns:
            tuple: (object_id, original_name) or (None, None) if not found
        """
        target_lower = target_name.lower().replace('-', '_').replace(' ', '_')

        # Strategy 0: Strip ID suffix if present (bedroom_74 -> bedroom)
        base_target = re.sub(r'_\d+$', '', target_lower)  # Remove _### at end

        # Strategy 1: Try base name without ID
        if base_target in object_map and base_target != target_lower:
            print(f"  Matched '{target_name}' to base '{base_target}'")
            return object_map[base_target], object_map.get(f"{base_target}_original", base_target)

        # Strategy 2: Exact match
        if target_lower in object_map:
            return object_map[target_lower], object_map.get(f"{target_lower}_original", target_name)

        # Strategy 3: Try variations (spacing, punctuation)
        variations = [
            target_lower.replace('_', ''),
            target_lower.replace('_', '-'),
            target_name.lower(),
            base_target.replace('_', ''),
            base_target.replace('_', '-')
        ]

        for var in variations:
            if var in object_map:
                print(f"  Variation matched '{target_name}' to '{var}'")
                return object_map[var], object_map.get(f"{var}_original", var)

        # Strategy 4: Comprehensive semantic aliases and spelling variations
        # This handles common synonyms AND spelling variations (e.g., coffeemaker vs coffe_maker)
        aliases = {
            # Electronics and appliances
            'tv': ['television', 'tv_stand', 'tvstand'],
            'computer': ['pc', 'desktop', 'laptop', 'cpuscreen'],
            'fridge': ['refrigerator', 'icebox'],
            'remote': ['remote_control', 'tv_remote', 'controller', 'remotecontrol'],
            'phone': ['cellphone', 'cell_phone', 'telephone', 'smartphone'],
            'coffeemaker': ['coffee_maker', 'coffe_maker', 'coffemachine', 'coffee_machine'],

            # Furniture
            'couch': ['sofa'],
            'desk': ['table', 'worktable', 'work_table'],
            'bookshelf': ['bookcase', 'book_shelf'],

            # Containers and receptacles
            'cup': ['mug', 'glass', 'drinkglass'],
            'glass': ['cup', 'drinkglass', 'drinking_glass'],
            'bowl': ['dish'],

            # Reading materials
            'book': ['novel', 'textbook', 'magazine'],

            # Lights
            'lamp': ['light', 'ceilinglamp', 'ceiling_lamp', 'floorlamp', 'floor_lamp'],
            'light': ['lamp', 'ceilinglamp', 'ceiling_lamp'],

            # Bathroom items
            'sink': ['washbasin', 'basin'],
            'toothbrush': ['tooth_brush'],

            # Kitchen items
            'stove': ['cooker', 'oven'],
            'microwave': ['micro_wave'],

            # Wearables
            'glasses': ['eyeglasses', 'spectacles'],
        }

        # Check if target or any of its aliases match
        for alias_base, synonyms in aliases.items():
            # If target matches the base or any synonym
            if base_target == alias_base or base_target in synonyms:
                # Try all variations of the base and synonyms
                for synonym in [alias_base] + synonyms:
                    if synonym in object_map:
                        print(f"  Semantic matched '{target_name}' to '{synonym}'")
                        return object_map[synonym], object_map.get(f"{synonym}_original", synonym)

            # Also check reverse: if any key in object_map matches the alias group
            for key in object_map.keys():
                if '_original' not in key:
                    # Check if the key matches the base or any synonym
                    if key == alias_base or key in synonyms:
                        if base_target == alias_base or base_target in synonyms:
                            print(f"  Semantic matched '{target_name}' to '{key}' via aliases")
                            return object_map[key], object_map.get(f"{key}_original", key)

        # Strategy 5: Partial substring match (relaxed)
        for key in object_map.keys():
            if '_original' not in key:
                # Match if target is substring of key or vice versa (minimum 4 chars)
                if len(base_target) >= 4 and len(key) >= 4:
                    if base_target in key or key in base_target:
                        print(f"  Fuzzy matched '{target_name}' to '{key}'")
                        return object_map[key], object_map.get(f"{key}_original", key)

        # Strategy 6: Levenshtein distance for spelling errors
        # Only calculate for reasonable length matches to avoid performance issues
        if len(base_target) >= 4:
            best_match = None
            best_distance = float('inf')

            for key in object_map.keys():
                if '_original' not in key and len(key) >= 4:
                    # Calculate simple edit distance (Levenshtein)
                    distance = self._levenshtein_distance(base_target, key)
                    # Accept if distance is <= 2 (allows for 1-2 character typos)
                    if distance <= 2 and distance < best_distance:
                        best_distance = distance
                        best_match = key

            if best_match:
                print(f"  Spelling matched '{target_name}' to '{best_match}' (distance: {best_distance})")
                return object_map[best_match], object_map.get(f"{best_match}_original", best_match)

        # Failure
        print(f"  ⚠️ Object '{target_name}' not found in scene")
        available = [k for k in object_map.keys() if '_original' not in k][:20]
        print(f"  Available objects: {available}")
        return None, None

    def _levenshtein_distance(self, s1, s2):
        """
        Calculate Levenshtein distance between two strings for spelling correction.

        Args:
            s1: First string
            s2: Second string

        Returns:
            int: Edit distance between strings
        """
        if len(s1) < len(s2):
            return self._levenshtein_distance(s2, s1)

        if len(s2) == 0:
            return len(s1)

        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                # Cost of insertions, deletions, or substitutions
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        return previous_row[-1]

    def convert_raw_object_name_to_name_and_id(self, raw_name):
        # examples for raw_name: 'fridge_289', 'kitchen_counter_230', 'dining_room_201', 'food_food_1000'
        # the id is the last part after the last underscore
        # the name is the rest of the string before the last underscore (and may contain underscores)
        parts = raw_name.rsplit('_', 1)
        if len(parts) == 2 and parts[1].isdigit():
            name = parts[0]
            obj_id = int(parts[1])
            return name, obj_id
        return raw_name, None





    def _convert_pddl_action_to_vh(self, action_name, params):
        """
        Converts a PDDL action to a VirtualHome (VH) script action.
        """
        if action_name == "walk-to-static-object":
            # (walk-to-static-object agent object) -> [WALK] <object> (id)
            if len(params) >= 2:
                destination = params[1]
                obj_name, obj_id = self.convert_raw_object_name_to_name_and_id(destination)
                return f"[WALK] <{obj_name}> ({obj_id})"

        elif action_name == "walk-to-surface-object":
            # (walk-to-surface-object agent object surface) -> [WALK] <surface> (id)
            if len(params) >= 3:
                surface = params[2]
                obj_name, obj_id = self.convert_raw_object_name_to_name_and_id(surface)
                return f"[WALK] <{obj_name}> ({obj_id})"

        elif action_name == "walk-to-inside-container-object":
            # (walk-to-inside-container-object agent object container) -> [WALK] <container> (id)
            if len(params) >= 3:
                container = params[2]
                obj_name, obj_id = self.convert_raw_object_name_to_name_and_id(container)
                return f"[WALK] <{obj_name}> ({obj_id})"

        elif action_name == "walk-to-inside-room-object":
            # (walk-to-inside-room-object agent object room) -> [WALK] <room> (id)
            if len(params) >= 3:
                room = params[2]
                obj_name, obj_id = self.convert_raw_object_name_to_name_and_id(room)
                return f"[WALK] <{obj_name}> ({obj_id})"

        elif action_name == "sit":
            # (sit agent furniture) -> [SIT] <furniture> (id)
            if len(params) >= 2:
                furniture_name = params[1]
                obj_name, obj_id = self.convert_raw_object_name_to_name_and_id(furniture_name)
                return f"[SIT] <{obj_name}> ({obj_id})"

        elif action_name == "standup":
            # (standup agent) -> [STANDUP]
            return "[STANDUP]"

        elif action_name == "grab-from-surface":
            # (grab-from-surface agent object surface) -> [GRAB] <object> (id)
            if len(params) >= 3:
                obj_raw_name = params[1]
                obj_name, obj_id = self.convert_raw_object_name_to_name_and_id(obj_raw_name)
                if obj_id is None:
                    obj_id = 1
                    original_name = obj_name
                return f"[GRAB] <{obj_name}> ({obj_id})"

        elif action_name == "grab-from-container":
            # (grab-from-container agent object container) -> [GRAB] <object> (id)
            if len(params) >= 3:
                obj_raw_name = params[1]
                obj_name, obj_id = self.convert_raw_object_name_to_name_and_id(obj_raw_name)
                return f"[GRAB] <{obj_name}> ({obj_id})"

        elif action_name == "grab-from-room":
            # (grab-from-room agent object room) -> [GRAB] <object> (id)
            if len(params) >= 3:
                obj_raw_name = params[1]
                obj_name, obj_id = self.convert_raw_object_name_to_name_and_id(obj_raw_name)
                return f"[GRAB] <{obj_name}> ({obj_id})"

        elif action_name == "put-on-surface":
            # (put-on-surface agent object surface) -> [PUTON] <object> (obj_id) <surface> (surface_id)
            if len(params) >= 3:
                obj_raw_name = params[1]
                surface_raw_name = params[2]
                obj_name, obj_id = self.convert_raw_object_name_to_name_and_id(obj_raw_name)
                surface_name, surface_id = self.convert_raw_object_name_to_name_and_id(surface_raw_name)
                return f"[PUTON] <{obj_name}> ({obj_id}) <{surface_name}> ({surface_id})"


        elif action_name == "put-in-container":
            # (put-in-container agent object container) -> [PUTIN] <object> (obj_id) <container> (container_id)
            if len(params) >= 3:
                obj_raw_name = params[1]
                container_raw_name = params[2]
                obj_name, obj_id = self.convert_raw_object_name_to_name_and_id(obj_raw_name)
                container_name, container_id = self.convert_raw_object_name_to_name_and_id(container_raw_name)
                return f"[PUTIN] <{obj_name}> ({obj_id}) <{container_name}> ({container_id})"

        elif action_name == "open-container":
            # (open-container agent container) -> [OPEN] <container> (id)
            if len(params) >= 2:
                container_raw_name = params[1]
                container_name, container_id = self.convert_raw_object_name_to_name_and_id(container_raw_name)
                return f"[OPEN] <{container_name}> ({container_id})"

        elif action_name == "close-container":
            # (close-container agent container) -> [CLOSE] <container> (id)
            if len(params) >= 2:
                container_raw_name = params[1]
                container_name, container_id = self.convert_raw_object_name_to_name_and_id(container_raw_name)
                return f"[CLOSE] <{container_name}> ({container_id})"


        elif action_name == "switchon":
            # (switchon agent appliance) -> [SWITCHON] <appliance> (id)
            if len(params) >= 2:
                appliance_raw_name = params[1]
                appliance_name, appliance_id = self.convert_raw_object_name_to_name_and_id(appliance_raw_name)
                return f"[SWITCHON] <{appliance_name}> ({appliance_id})"

        elif action_name == "switchoff":
            # (switchoff agent appliance) -> [SWITCHOFF] <appliance> (id)
            if len(params) >= 2:
                appliance_raw_name = params[1]
                appliance_name, appliance_id = self.convert_raw_object_name_to_name_and_id(appliance_raw_name)
                return f"[SWITCHOFF] <{appliance_name}> ({appliance_id})"

        return None


def test_convert_pddl_action_to_vh():
    example_pddl_plan = """
walk-to-static-object(obj_agent_0, freezer_289)
open-container(obj_agent_0, freezer_289)
reset-move(obj_agent_0, freezer_289)
walk-to-static-object(obj_agent_0, trashcan_99)
open-container(obj_agent_0, trashcan_99)
reset-move(obj_agent_0, trashcan_99)
walk-to-surface-object(obj_agent_0, food_food_2016, kitchen_counter_230)
grab-from-surface(obj_agent_0, food_food_2016, kitchen_counter_230)
reset-move(obj_agent_0, food_food_2016)
walk-to-static-object(obj_agent_0, freezer_289)
put-in-container(obj_agent_0, food_food_2016, freezer_289)
reset-move(obj_agent_0, freezer_289)
walk-to-inside-container-object(obj_agent_0, food_onion_2012, trashcan_99)
grab-from-container(obj_agent_0, food_onion_2012, trashcan_99)
reset-move(obj_agent_0, food_onion_2012)
walk-to-static-object(obj_agent_0, freezer_289)
put-in-container(obj_agent_0, food_onion_2012, freezer_289)
reset-move(obj_agent_0, freezer_289)
walk-to-inside-container-object(obj_agent_0, food_food_1000, trashcan_99)
grab-from-room(obj_agent_0, food_food_1000, dining_room_201)
reset-move(obj_agent_0, food_food_1000)
walk-to-static-object(obj_agent_0, freezer_289)
put-in-container(obj_agent_0, food_food_1000, freezer_289)"""
    converter = ScriptConverter(comm=None)  # comm not needed for this test
    object_map = {
        'freezer_289': 289,
        'trashcan_99': 99,
        'food_food_2016': 2016,
        'kitchen_counter_230': 230,
        'food_onion_2012': 2012,
        'food_food_1000': 1000,
        'dining_room_201': 201
    }
    lines = example_pddl_plan.strip().split('\n')
    for line in lines:
        line = line.strip()
        if line:
            parts = re.split(r'\(|\)|, ', line)
            action_name = parts[0]
            params = parts[1:]
            vh_action = converter._convert_pddl_action_to_vh(action_name, params, object_map)
            print(f"PDDL: {line} -> VH: {vh_action}")


def test_pddl_to_virtualhome_script():
    example_pddl_solution = """
walk-to-static-object(obj_agent_0, freezer_289)
open-container(obj_agent_0, freezer_289)
reset-move(obj_agent_0, freezer_289)
walk-to-static-object(obj_agent_0, trashcan_99)
open-container(obj_agent_0, trashcan_99)
reset-move(obj_agent_0, trashcan_99)
walk-to-surface-object(obj_agent_0, food_food_2016, kitchen_counter_230)
grab-from-surface(obj_agent_0, food_food_2016, kitchen_counter_230)
reset-move(obj_agent_0, food_food_2016)
walk-to-static-object(obj_agent_0, freezer_289)
put-in-container(obj_agent_0, food_food_2016, freezer_289)
reset-move(obj_agent_0, freezer_289)
walk-to-inside-container-object(obj_agent_0, food_onion_2012, trashcan_99)
grab-from-container(obj_agent_0, food_onion_2012, trashcan_99)
reset-move(obj_agent_0, food_onion_2012)
walk-to-static-object(obj_agent_0, freezer_289)
put-in-container(obj_agent_0, food_onion_2012, freezer_289)
reset-move(obj_agent_0, freezer_289)
walk-to-inside-container-object(obj_agent_0, food_food_1000, trashcan_99)
grab-from-room(obj_agent_0, food_food_1000, dining_room_201)
reset-move(obj_agent_0, food_food_1000)
walk-to-static-object(obj_agent_0, freezer_289)
put-in-container(obj_agent_0, food_food_1000, freezer_289)"""
    converter = ScriptConverter(comm=None)  # comm not needed for this test
    vh_script = converter.pddl_to_virtualhome_script(example_pddl_solution)
    print("Generated VirtualHome Script:")
    for line in vh_script:
        print(line)




# Run test if executed directly
if __name__ == '__main__':
    # test_convert_pddl_action_to_vh()
    test_pddl_to_virtualhome_script()