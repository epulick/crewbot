from abc import ABC, abstractmethod
from constants import DeckSchema
from state import State

class MissionTask(ABC):
    def __init__(self, id, difficulty, **kwargs):
        self.task_id = id
        self.task_difficulty = difficulty

    @abstractmethod
    def compile(self, bit_offset):
        pass

    @abstractmethod
    def get_required_bits(self):
        pass

class SpecificTask(MissionTask):
    def __init__(self, id, difficulty, params, **kwargs):
        super().__init__(id, difficulty)
        self.type = 'specific'
        self.target_cards = [(c['color'],c['value']) for c in params["cards"]]

    def get_required_bits(self):
        return len(self.target_cards)
    
    def compile(self, bit_offset, owner_id):
        logic_map = {}
        for i, card_tuple in enumerate(self.target_cards):
            card_bit = DeckSchema.get_offset(*card_tuple)
            tracker_bit = bit_offset + i
            logic_map[card_bit] = tracker_bit 
        
        return SpecificRule(logic_map, owner_id)
        
## SpecificTask - win specific cards in won tricks
## ContentTask - win a trick with specific properties
## TemporalTask - win a trick with time-based properties (first, streak, last)
## ComparisonTask - compare properties of your won tricks to themselves/others
## --> QuantityTask??
## ConstraintTask - don't do something

class SpecificRule:
    def __init__(self, logic_map, owner_id):
        self.mapping = logic_map
        self.owner_id = owner_id

    def check_viability():
        pass

    def apply(self, state, trick_summary):
        owner_won = (trick_summary.winner == self.owner_id)
        new_data = state.data

        for card_id in trick_summary.card_list:
            if card_id in self.mapping:
                if owner_won:
                    new_data |= (1 << self.mapping[card_id])
                else:
                    return None
            
        if new_data == state.data:
            return state
        
        return State(new_data)