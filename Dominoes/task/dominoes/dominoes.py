from __future__ import annotations

import collections
import dataclasses
import itertools
import random
from abc import ABC, abstractmethod
from enum import Enum


class BoardSide(Enum):
    LEFT = 0
    RIGHT = 1


class WinState(Enum):
    DRAW = 0
    COMPUTER_WIN = 1
    USER_WIN = 2


@dataclasses.dataclass(order=True)
class Domino:
    values: tuple[int, int]

    def __repr__(self) -> str:
        return str(list(self.values))

    def switch(self):
        self.values = (self.values[1], self.values[0])

    def is_matchable(self, another_domino: Domino, board_side) -> tuple[bool, bool]:
        check_dict = {
            BoardSide.LEFT: {
                (1, 0): (True, False),
                (0, 0): (True, True),
            },
            BoardSide.RIGHT: {
                (0, 1): (True, False),
                (1, 1): (True, True),
            }
        }

        for indices, response in check_dict[board_side].items():
            if self.values[indices[0]] == another_domino.values[indices[1]]:
                return response

        return False, False

    @property
    def is_double(self) -> bool:
        return self.values[0] == self.values[1]


class Player(ABC):
    def __init__(self, dominoes: list[Domino] | None = None):
        self.dominoes = dominoes or []

    @abstractmethod
    def move(self, domino_snake: list[Domino]) -> tuple[Domino, BoardSide]:
        raise NotImplementedError


class ComputerPlayer(Player):

    def __str__(self) -> str:
        return "computer"

    def sort_dominoes_by_rank(self, domino_snake):
        domino_rank_count = collections.defaultdict(int)
        for domino in domino_snake + self.dominoes:
            domino_rank_count[domino.values[0]] += 1
            domino_rank_count[domino.values[1]] += 1
        self.dominoes.sort(key=lambda x: domino_rank_count[x.values[0]] + domino_rank_count[x.values[1]], reverse=True)

    def move(self, domino_snake: list[Domino]) -> tuple[Domino, BoardSide] | None:
        self.sort_dominoes_by_rank(domino_snake)

        for board_side, edge_domino in zip(BoardSide, (domino_snake[0], domino_snake[-1])):
            for domino in self.dominoes:
                is_match, is_switchable = domino.is_matchable(edge_domino, board_side)
                if is_match:
                    if is_switchable:
                        domino.switch()
                    return domino, board_side

        return None


class UserPlayer(Player):

    def __str__(self) -> str:
        return "player"

    def move(self, domino_snake: list[Domino]) -> tuple[Domino, BoardSide] | None:
        first_domino, last_domino = domino_snake[0], domino_snake[-1]

        while True:
            while True:
                try:
                    user_choice = int(input())
                    if abs(user_choice) > len(self.dominoes):
                        raise ValueError
                    break
                except ValueError:
                    print("Invalid input. Please try again.")

            if user_choice < 0:
                board_side = BoardSide.LEFT
                match_domino = first_domino
            elif user_choice > 0:
                board_side = BoardSide.RIGHT
                match_domino = last_domino
            else:
                return None

            user_domino = self.dominoes[abs(user_choice) - 1]
            is_match, is_switchable = user_domino.is_matchable(match_domino, board_side)
            if is_match:
                if is_switchable:
                    user_domino.switch()
                return user_domino, board_side

            print("Illegal move. Please try again.")


class Game:
    def __init__(self):
        self.computer_player = None
        self.user_player = None
        self.current_player = None
        self.domino_stock = []
        self.domino_snake = []

        self._define_dominoes()

    def _define_dominoes(self):
        for values in list(itertools.combinations_with_replacement(range(0, 7), 2)):
            self.domino_stock.append(Domino(values))
        random.shuffle(self.domino_stock)

    def _shuffle_dominoes(self):
        for player in self.computer_player, self.user_player:
            while len(player.dominoes) < 7:
                player.dominoes.append(random.choice(self.domino_stock))
                self.domino_stock.remove(player.dominoes[-1])

    def define_start_domino(self):
        donated_player, biggest_domino = None, None
        for player in self.computer_player, self.user_player:
            doubles_dominoes = [domino for domino in player.dominoes if domino.is_double]
            if not doubles_dominoes:
                continue
            player_biggest_domino = max(doubles_dominoes, key=lambda x: x.values[0])
            if biggest_domino is None or player_biggest_domino > biggest_domino:
                biggest_domino = player_biggest_domino
                donated_player = player

        if biggest_domino is None:
            raise ValueError("No biggest domino")

        donated_player.dominoes.remove(biggest_domino)
        self.current_player = self.computer_player if donated_player != self.computer_player else self.user_player
        self.domino_snake.append(biggest_domino)

    def reset_game(self):
        if self.computer_player is not None:
            self.domino_stock += self.computer_player.dominoes
        if self.user_player is not None:
            self.domino_stock += self.user_player.dominoes
        self.domino_stock += self.domino_snake

        self.computer_player = ComputerPlayer()
        self.user_player = UserPlayer()
        self.domino_snake = []

    def prepare_game(self):
        try:
            self._shuffle_dominoes()
            self.define_start_domino()
        except ValueError:
            self.prepare_game()

    def is_end_game(self):
        if not self.computer_player.dominoes:
            return WinState.COMPUTER_WIN

        if not self.user_player.dominoes:
            return WinState.USER_WIN

        if self.head_domino.values[0] == self.tail_domino.values[1]:
            number = self.tail_domino.values[1]
            count_of_number = 0
            for domino in self.domino_snake:
                if domino.values[0] == number:
                    count_of_number += 1
                if domino.values[1] == number:
                    count_of_number += 1

            if count_of_number == 8:
                return WinState.DRAW

        return None

    def switch_turn(self):
        if self.current_player == self.user_player:
            self.current_player = self.computer_player
            return
        self.current_player = self.user_player

    def start(self):
        self.reset_game()
        self.prepare_game()

        while not (win_state := self.is_end_game()):
            self.show_game_state()
            player_move = self.current_player.move(self.domino_snake)

            if player_move is not None:
                domino, board_side = player_move
                self.current_player.dominoes.remove(domino)

                if board_side.value:
                    self.domino_snake.append(domino)
                else:
                    self.domino_snake.insert(0, domino)
            elif self.domino_stock:
                self.current_player.dominoes.append(self.domino_stock.pop())

            self.switch_turn()

        self.show_game_state()
        self.show_game_over(win_state)

    def show_game_over(self, win_state: WinState | None):
        end_msg = "Status: The game is over. "
        match win_state:
            case WinState.DRAW:
                end_msg += "It's a draw!"
            case WinState.COMPUTER_WIN:
                end_msg += "The computer won!"
            case WinState.USER_WIN:
                end_msg += "You won!"
        print(end_msg)

    def show_player_turn(self):
        print()
        if self.current_player == self.computer_player:
            print("Status: Computer is about to make a move. Press Enter to continue...")
            input()
        else:
            print("Status: It's your turn to make a move. Enter your command.")

    def show_header(self):
        print("======================================================================")

    def show_user_dominoes(self):
        print("Your pieces: ")
        for i, domino in enumerate(self.user_player.dominoes, start=1):
            print(f"{i}:{domino}")

    def show_game_board(self):
        print(f"Stock size: {len(self.domino_stock)}")
        print(f"Computer pieces: {len(self.computer_player.dominoes)}")

        print("")
        show_dominoes = self.domino_snake
        if len(show_dominoes) >= 6:
            show_dominoes = [*show_dominoes[:3], "...", show_dominoes[-3], show_dominoes[-2], show_dominoes[-1]]

        print("".join(map(str, show_dominoes)))
        print("")

    def show_game_state(self):
        self.show_header()
        self.show_game_board()
        self.show_user_dominoes()
        self.show_player_turn()

    @property
    def head_domino(self):
        if self.domino_snake:
            return self.domino_snake[0]
        return None

    @property
    def tail_domino(self):
        if self.domino_snake:
            return self.domino_snake[-1]
        return None


def main():
    Game().start()


if __name__ == '__main__':
    main()
