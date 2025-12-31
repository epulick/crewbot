import yaml
from utils import SolverTracer,random_deck_deal,get_deal_order,TrickEngine
from mechanics import TaskManager, TrickSummary
from state import State

class GameManager():
    @staticmethod
    def bit_list(mask):
        indices = []

        while mask:
            lsb = mask & -mask
            indices.append(lsb.bit_length() - 1)
            mask ^= lsb
        
        return indices

    def __init__(self, cv=False, player_count=4, dealer_idx=0, debug=False, tracer_mode=1):
        # Gather in the inputs
        self.player_count = player_count
        self.dealer_idx = dealer_idx
        self.debug = debug

        if self.debug:
            self.tracer = SolverTracer(self.player_count, tracer_mode)
        else:
            self.tracer = None

        # Get an initial deal
        # Computer vision placeholder
        if cv:
            pass
        # Non-CV setup
        else:
            # Get the initial player hands
            self.init_hands = random_deck_deal(self.player_count, self.dealer_idx)
            # Set up the challenge tasks
            self.task_mgr = TaskManager('tasks.yaml')
            task_list = self.task_mgr.generate_random_mission(10,self.player_count,10)
            deal_order = get_deal_order(player_count,dealer_idx) # refactor
            task_assignments = {}
            for task in task_list:
                current_recipient = next(deal_order)
                task_id = task.task_id
                task_assignments[task_id] = current_recipient
            self.task_mgr.compile_mission(task_list, task_assignments, 44) ## refactor, hardcoded
        
    def evaluate_mission_feasibility(self):
        captain_id = next(i for i,hand in enumerate(self.init_hands) if hand & (1 << 39))

        initial_state = State()
        initial_state = initial_state.update_after_trick(captain_id, 0, 0)

        self.memo = {}

        is_possible = self.solve(initial_state,())

        if self.tracer:
            self.tracer.final_summary()
        return is_possible

    def solve(self, state, current_trick=(), current_trick_mask = 0):

        if self.tracer:
            self.tracer.report_progress(state)
            self.tracer.trace(state,current_trick, msg="Exploring:")

        state_bits = state.data
        played_count = (state_bits & 0xFFFFFFFFFF).bit_count()
        current_trick_card_count = len(current_trick)

        if current_trick_card_count == 0:
            if state_bits in self.memo:
                cached_result = self.memo[state_bits]
                if self.tracer:
                    self.tracer.memo_hits += 1
                    self.tracer.log_cache_hit(state,cached_result)
                return cached_result
            if played_count == 40:
                success = (state_bits & self.task_mgr.goal_mask) == self.task_mgr.goal_mask
                return success
            
        if state.is_failed:
            if self.tracer:
                self.tracer.prunes += 1
            return False
        
        leader_id = state.lead_player
        current_id = (current_trick_card_count + leader_id) % self.player_count

        moves = self.get_legal_moves(state, current_id, current_trick)

        for card_id in moves:
            updated_trick = current_trick + (card_id,)
            updated_trick_mask = current_trick_mask | (1 << card_id)
            
            total_mask = state.played_mask
            if len(updated_trick) == self.player_count:
                winner_id, _ = TrickEngine.determine_winner(updated_trick, leader_id)
                if self.debug:
                    self.tracer.log_resolution(winner_id, updated_trick, state)

                next_state = self.apply_tasks(state, updated_trick, winner_id, updated_trick_mask)
                
                if self.solve(next_state,()):
                    # if current_trick_card_count == 0:
                    self.memo[state.data] = True
                    return True
            else:
                if len(updated_trick) > 1:
                    total_mask = state.played_mask | updated_trick_mask
                    viable = self.viability_tasks(state, updated_trick, updated_trick_mask,
                                                  leader_id, total_mask) 
                    if not viable:
                        if self.tracer:
                            self.tracer.prunes += 1
                        continue
                if self.solve(state, updated_trick, updated_trick_mask):
                    return True
                
        if current_trick_card_count == 0:
            self.memo[state.data] = False
        return False

    def viability_tasks(self, state, trick_cards, trick_mask,leader_id, total_mask):
        for rule in self.task_mgr.compiled_rules:
            if not rule.check_viability(state, trick_cards, trick_mask,leader_id,
                                             self.player_count,self.init_hands, total_mask):
                return False
        return True

    def get_legal_moves(self, state, player_id, current_trick):
        played_mask = state.data & 0xFFFFFFFFFF
        hand = self.init_hands[player_id] & ~played_mask

        if len(current_trick) == 0:
            return self.bit_list(hand)

        lead_card_id = current_trick[0]
        suit_mask = TrickEngine.get_suit_mask(lead_card_id)

        follow_cards = hand & suit_mask
        if follow_cards:
            return self.bit_list(follow_cards)
        else:
            return self.bit_list(hand)

    def apply_tasks(self, state, trick_cards, winner_id, trick_mask):

        summary = TrickSummary(winner=winner_id, card_list=trick_cards)

        current_task_bits = state.data & ~((1 << 44) -1)
        new_task_bits = current_task_bits
        mission_failed = False

        for rule in self.task_mgr.compiled_rules:
            updated_state = rule.apply(State(new_task_bits),summary)

            if updated_state is None:
                if self.debug:
                    self.tracer.report_failure(state,rule)
                mission_failed = True
                break

            new_task_bits |= updated_state.data

        return state.update_after_trick(
            winner_id=winner_id,
            trick_mask=trick_mask,
            task_updates=new_task_bits,
            failed=mission_failed
        )
    