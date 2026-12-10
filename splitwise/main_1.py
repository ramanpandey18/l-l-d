
import uuid
import math
import threading

class User:
    def __init__(self, name):
        self.name = name
        self.id = uuid.uuid4()


class Expense:
    def __init__(self):
        self.transactions = {1: [], 2: [], 3: [], 4: []}

        # Changed from list to dictionary
        self.users = {
            1: {"id": 1, "name": "A", "balance": 0},
            2: {"id": 2, "name": "B", "balance": 0},
            3: {"id": 3, "name": "C", "balance": 0},
            4: {"id": 4, "name": "D", "balance": 0},
        }

    def addExpense(self, paidBy, amount, participants):
        valid_paid_by = False
        valid_participants = set()

        for user_id, user in self.users.items():
            if user_id == paidBy:
                valid_paid_by = True
            if user_id in participants:
                valid_participants.add(user_id)

        if not valid_paid_by:
            return False

        if len(participants) != len(valid_participants):
            return False

        balance_update = 0

        if amount > 0 and len(participants) > 0:
            balance_update = amount / len(participants)

        for user_id in participants:
            if user_id != paidBy:
                self.users[user_id]["balance"] -= balance_update
            else:
                self.users[user_id]["balance"] += (
                    balance_update * (len(participants) - 1)
                )

        if paidBy in self.transactions:
            transaction_id = uuid.uuid4()
            self.transactions[paidBy].append(transaction_id)
        else:
            transaction_id = uuid.uuid4()
            self.transactions[paidBy] = [transaction_id]

        return True

    def showBalances(self):
        res = {}
        for user_id, user in self.users.items():
            res[user_id] = user["balance"]
        return res

    def showTransactions(self, userId):
        transactions = self.transactions.get(userId, [])
        return transactions


if __name__ == "__main__":
    expense = Expense()

    print(expense.showTransactions(1))

    expense.addExpense(1, 100, [1, 2, 3, 4])

    print(expense.showTransactions(1))
    print(expense.showTransactions(2))
    print(expense.showTransactions(3))
    print(expense.showBalances())



  
