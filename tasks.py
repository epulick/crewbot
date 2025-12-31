from abc import ABC, abstractmethod
from constants import DeckSchema
from state import State
from utils import TrickEngine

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

    def check_viability(self, state, trick_cards, trick_mask, leader_id, player_count, init_hands, total_mask):
        owner_hand = init_hands[self.owner_id] & ~total_mask
        targets_in_trick = [c for c in trick_cards if c in self.mapping]

        if not targets_in_trick:
            return True
        
        trick_len = len(trick_cards)
        lead_card = trick_cards[0]

        winning_card = TrickEngine.get_winning_card(trick_mask, lead_card)
        rel_winning_idx = trick_cards.index(winning_card)
        winning_id = (leader_id + rel_winning_idx) % player_count

        for target_card in targets_in_trick:
            if winning_id == self.owner_id:
                continue

            owner_offset = (self.owner_id - leader_id) % player_count
            if owner_offset < trick_len:
                return False
            
            lead_mask = TrickEngine.get_suit_mask(lead_card)
            winnable_mask = ~((1 << (winning_card + 1)) -1)

            if owner_hand & lead_mask:
                valid_winners = owner_hand & lead_mask & winnable_mask
            else:
                valid_winners = owner_hand & (lead_mask | TrickEngine.SUBMARINE_MASK) & winnable_mask

            if valid_winners == 0:
                return False
        
        return True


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