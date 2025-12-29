import random, yaml
from collections import namedtuple
TrickSummary = namedtuple('TrickSummary',['winner','card_list'])

from tasks import SpecificTask

class TaskManager:
    TASK_REGISTRY = {
        "specific": SpecificTask,
    }

    def __init__(self,yaml_path):
        self._raw_task_pool = self._load_from_yaml(yaml_path)

    def _load_from_yaml(self, path):
        with open(path, 'r') as f:
            raw_data = yaml.safe_load(f)
        return {entry['id']: entry for entry in raw_data}
    
    def _instantiate(self, data):
        task_type = data['type']
        cls = self.TASK_REGISTRY[task_type]
        return cls(**data)
    
    def generate_random_mission(self,target_difficulty_sum,player_count,max_card_difficulty=10):
        difficulty_idx = player_count - 3

        selected_raw_tasks = []
        current_difficulty_sum = 0

        # print(self._raw_task_pool)

        pool_ids = list(self._raw_task_pool.keys())
        # print(pool_ids)
        random.shuffle(pool_ids)
        
        print("Generating mission")
        for id in pool_ids:
            print("Current difficulty...{}".format(current_difficulty_sum))
            task_data = self._raw_task_pool[id]
            task_difficulty = task_data['difficulty'][difficulty_idx]

            if task_difficulty <= max_card_difficulty and (current_difficulty_sum + task_difficulty) <= target_difficulty_sum:
                selected_raw_tasks.append(task_data)
                current_difficulty_sum += task_difficulty

            if current_difficulty_sum == target_difficulty_sum:
                break
            #print([t['id'] for t in selected_raw_tasks])
        return [self._instantiate(task_data) for task_data in selected_raw_tasks]
    
    def compile_mission(self, selected_tasks, player_assignments,task_starting_offset):
        current_offset = task_starting_offset
        compiled_rules = []
        goal_mask = 0
        print(player_assignments)

        for task in selected_tasks:
            bits_needed = task.get_required_bits()
            owner = player_assignments[task.task_id]
            rule = task.compile(current_offset, owner)
            compiled_rules.append(rule)

            task_mask = ((1<<bits_needed)-1) << current_offset
            goal_mask |= task_mask

            current_offset += bits_needed
        
        self.compiled_rules = compiled_rules
        self.goal_mask = goal_mask

class TrickEngine:
    SUBMARINE_MASK = 0xF << 36
    SUIT_MASKS = [0x1FF << (i*9) for i in range(4)]

    @staticmethod
    def determine_winner(trick_cards, leader_id):
        lead_card = trick_cards[0]
        
        if lead_card >= 36:
            filter = TrickEngine.SUBMARINE_MASK
        else:
            filter = TrickEngine.SUIT_MASKS[lead_card//9]|TrickEngine.SUBMARINE_MASK

        best_val = -1
        winner_idx = 0

        for i, card_id in enumerate(trick_cards):
            if (1 << card_id) & filter:
                if card_id > best_val:
                    best_val = card_id
                    winner_idx = i

        winner_id = (leader_id + winner_idx) % len(trick_cards)
        return winner_id, best_val
    
    @staticmethod
    def get_suit_mask(lead_card):
        if lead_card >= 36:
            return TrickEngine.SUBMARINE_MASK
        else:
            idx = lead_card // 9
            return TrickEngine.SUIT_MASKS[idx]