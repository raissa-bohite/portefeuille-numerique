class JWTException(Exception):
    def __init__(self, message: str = "Invalid token"):
        self.message = message
        super().__init__(self.message)

class MontantInvalideError(Exception):
    pass


class SoldeInsuffisantError(Exception):
    pass


class PlafondDepasseError(Exception):
    """Extension E2 : le plafond de retrait journalier serait dépassé."""
    pass


class DeviseInconnueError(Exception):
    """Aucun taux de change disponible (ni API, ni fichier de secours)."""
    pass
