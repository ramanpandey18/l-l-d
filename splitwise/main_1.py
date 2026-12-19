import uuid


class User:
    def __init__(self, name):
        self.id = str(uuid.uuid4())
        self.name = name
        self.balance = 0


class Expense:
    def __init__(self):
        self.users = {}
        self.transactions = {}

    def create_user(self, name):
        user = User(name)

        self.users[user.id] = user
        self.transactions[user.id] = []

        return user

    def addExpense(self, paidBy, amount, participants):

        # Validate payer
        if paidBy not in self.users:
            return False

        # Validate participants
        valid_participants = {
            user_id for user_id in participants if user_id in self.users
        }

        if len(participants) != len(valid_participants):
            return False

        balance_update = 0

        if amount > 0 and len(participants) > 0:
            balance_update = amount / len(participants)

        for user_id in participants:
            user = self.users[user_id]

            if user_id != paidBy:
                user.balance -= balance_update
            else:
                user.balance += balance_update * (len(participants) - 1)

        # Store transaction against payer
        transaction_id = str(uuid.uuid4())
        self.transactions[paidBy].append(transaction_id)

        return True

    def showBalances(self):
        return {user_id: user.balance for user_id, user in self.users.items()}

    def showTransactions(self, userId):
        return self.transactions.get(userId, [])


if __name__ == "__main__":
    expense = Expense()

    user1 = expense.create_user("A")
    user2 = expense.create_user("B")
    user3 = expense.create_user("C")
    user4 = expense.create_user("D")

    expense.addExpense(user1.id, 400, [user1.id, user2.id, user3.id, user4.id])

    print(expense.showBalances())
    print(expense.showTransactions(user1.id))
