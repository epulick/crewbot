class DeckSchema:
    """
    Bitmap
    0-8: Pink 1-9
    9-17: Yellow 1-9
    18-26: Green 1-9
    27-35: Blue 1-9
    36-39: Submarine 1-4
    """
    SUITS = ['pink','yellow','blue','green']
    CARDS_PER_SUIT = 9

    @staticmethod
    def _generate_card_map():
        suits = ['pink','yellow','blue','green']
        cards_per_suit = 9

        map = {
            (suit,val+1): (s_idx * cards_per_suit) + (val)
            for s_idx,suit in enumerate(suits)
            for val in range(cards_per_suit)
        }
        
        for val in range(4):
            map[('submarine',val)] = 36+val
        
        return map
    
    CARD_TO_OFFSET = _generate_card_map()

    @classmethod
    def get_offset(cls,suit,value):
        return cls.CARD_TO_OFFSET.get((suit,value))

class StateLayout:
    CARD_COUNT = 40
    PLAYED_MASK = (1 << (CARD_COUNT+1)) - 1