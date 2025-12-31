class State:
    """
    0-39: Card play status (1=played, 0=unplayed)
    40-42: Current lead (0-4, supports 3-5 players)
    43: Failure bit (immediate prune?)
    44-: Task-specific bit reservations
    """
    __slots__ = ['data']

    def __init__(self, data=0):
        self.data = data

    @property
    def lead_player(self):
        return (self.data >> 40) & 0x7
    
    @property
    def is_failed(self):
        return bool(self.data & (1 << 43))
    
    @property
    def played_mask(self):
        return self.data & 0xFFFFFFFFFF

    def update_after_trick(self, winner_id, trick_mask, task_updates, failed=False):
        new_data = self.data & ~((0x7 << 40) | (1 << 43))

        new_data |= trick_mask

        new_data |= (winner_id << 40)

        # Refactor
        new_data |= task_updates
        if failed:
            new_data |= (1 << 43)

        return State(new_data)