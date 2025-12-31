import random
from itertools import cycle,islice

class SolverTracer:
    MINIMAL = 1
    VERBOSE = 2

    def __init__(self,player_count, mode=1):
        self.player_count = player_count
        self.suits = ['pink', 'yellow','blue','green']
        self.mode = mode

        self.nodes_explored = 0
        self.memo_hits = 0 
        self.max_depth_reached = 0
        self.prunes = 0
        self.reporting_interval = 10000
    
    def report_progress(self, state):
        self.nodes_explored += 1
        played_count = (state.data & 0xFFFFFFFFFF).bit_count()
        if played_count > self.max_depth_reached:
            self.max_depth_reached = played_count
        
        if self.nodes_explored % self.reporting_interval == 0:
            print(f">>> [PROGRESS REPORT] Nodes: {self.nodes_explored:,} | "
                  f"Max Depth: {self.max_depth_reached}/40 | "
                  f"Memo Hits: {self.memo_hits:,}")
    
    def card_to_str(self, card_id):
        if card_id is None:
            return "None"
        if card_id >= 36:
            return f"SUB-{card_id - 35}"
        suit = self.suits[card_id // 9]
        val = (card_id % 9) + 1
        return f"{suit[0]}{val}"
    
    def format_trick(self, trick, leader_id):
        parts = []
        for i, card_id in enumerate(trick):
            p_id = (leader_id + i) % self.player_count
            parts.append(f"P{p_id}:{self.card_to_str(card_id)}")
        return " | ".join(parts)
    
    def trace(self, state, trick, msg=""):
        if self.mode < self.VERBOSE:
            return
        
        played_count = (state.data & 0xFFFFFFFFFF).bit_count()
        depth = played_count + len(trick)
        indent = "   " * depth

        curr_p = ""
        if len(trick) < self.player_count:
            p_id = (state.lead_player + len(trick)) % self.player_count
            curr_p = f"[P{p_id}'s turn]"

        print(f"{indent}{msg} {curr_p} Table: [{self.format_trick(trick,state.lead_player)}]")

    def log_resolution(self, winner_id, trick, state):

        if self.mode < self.VERBOSE:
            return
        
        played_count = (state.data & 0xFFFFFFFFFF).bit_count()
        indent = "   " * (played_count)
        cards = ", ".join([self.card_to_str(c) for c in trick])
        print(f"{indent}>>> Trick won by P{winner_id} with cards: {cards}")
        print(f"{indent}    Tricks remaining: {9 - played_count//self.player_count}")


    def log_cache_hit(self, state, result):
        if self.mode < self.VERBOSE:
            return
        played_count = (state.data & 0xFFFFFFFFFF).bit_count()
        indent = "   " * played_count
        status = "POSSIBLE" if result else "IMPOSSIBLE"
        print(f"{indent}>>> [CACHE HIT] Previously determined: {status}")

    def report_failure(self, state, rule):
        if self.mode < self.VERBOSE:
            return
        played_count = (state.data & 0xFFFFFFFFFF).bit_count()
        indent = "   " * played_count
        print(f"{indent} RULE FAILURE for owner {rule.owner_id}: {rule.mapping}")

    def final_summary(self):
        print("\n" + "="*40)
        print("        SEARCH SUMMARY")
        print("="*40)
        print(f"Total Nodes Explored: {self.nodes_explored:,}")
        print(f"Total Memo Hits:      {self.memo_hits:,}")
        print(f"Total Rule Prunes:    {self.prunes:,}")
        print(f"Max Card Depth:       {self.max_depth_reached}")
        efficiency = (self.memo_hits / self.nodes_explored *100)
        print(f"Cache Efficiency:     {efficiency:.2f}%")
        print("="*40 + "\n")

def random_deck_deal(player_count,dealer_idx):
    """Create bitmasks for an initial deal for the given player count and dealer index.

    Args:
        player_count (int): Number of players, 3-5
        dealer_idx (int): Fixed index of the current dealer, 0-(player_count-1)

    Raises:
        ValueError: If the provided dealer index is not valid for the given player count, raise an error.

    Returns:
        list of ints: Returns a list of length player_count with the 
    """
    # Auto-check correctness of inputs
    if player_count not in [3,4,5] or dealer_idx not in list(range(player_count)):
        raise ValueError("Invalid player count/dealer input.")
    # Create a deck and shuffle it
    deck = list(range(40))
    #print(deck)
    random.shuffle(deck)
    #print(deck)

    # Pre-allocate the masks (represented as ints)
    masks = [0] * player_count

    # Get the deal order (+1 denotes 1 clockwise from dealer)
    deal_order = get_deal_order(player_count,dealer_idx)
    print(dealer_idx, list(islice(deal_order,player_count)))

    # Iterate over the cards in the deck and deal them out
    for card in deck:
        recipient_idx = next(deal_order)
        #print(card, recipient_idx)
        masks[recipient_idx] |= (1 << card)
    return masks


def get_deal_order(player_count,dealer_idx):
    # Base ordering 0-4
    order = list(range(player_count))
    # Person to the left of the dealer gets the first card
    starting_recipient = (dealer_idx+1)%player_count
    # Re-order to start with this person
    new_order = order[starting_recipient:]+order[:starting_recipient]
    # Turn into a cycle iterator and return
    return cycle(new_order)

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
        
    @staticmethod
    def get_winning_card(trick_mask, lead_card):
        valid_mask = TrickEngine.get_suit_mask(lead_card)
        winning_card = (trick_mask & valid_mask).bit_length() - 1
        return winning_card