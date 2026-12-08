"""Exceptions métier."""


class CreneauIntrouvableException(Exception):
    def __init__(self, creneau_id: int):
        super().__init__(f"Créneau {creneau_id} introuvable")
        self.creneau_id = creneau_id


class ConflitReservationException(Exception):
    def __init__(self, creneau_id: int):
        super().__init__(f"Le créneau {creneau_id} est déjà réservé")
        self.creneau_id = creneau_id


class CreneauPasseException(Exception):
    """Bug #20 : le créneau a déjà commencé, il ne peut plus être réservé."""
    def __init__(self, creneau_id: int):
        super().__init__(f"Le créneau {creneau_id} a déjà commencé")
        self.creneau_id = creneau_id

# --- Parties ouvertes (UC7, UC8, UC9) ---------------------------------------

class JoueurIntrouvableException(Exception):
    def __init__(self, joueur_id: int):
        super().__init__(f"Joueur {joueur_id} introuvable")
        self.joueur_id = joueur_id


class NiveauInvalideException(Exception):
    """Niveau hors de 1–7, ou niveau minimum supérieur au maximum."""


class PartieIntrouvableException(Exception):
    def __init__(self, partie_id: int):
        super().__init__(f"Partie {partie_id} introuvable")
        self.partie_id = partie_id


class ReservationNonAutoriseeException(Exception):
    """UC7-A1 : le créneau n'est pas réservé par ce joueur."""


class PartieDejaOuverteException(Exception):
    """UC7-A2 : une partie existe déjà sur ce créneau."""


class InscriptionsFermeesException(Exception):
    """RG8 : moins de 6 heures avant le créneau."""


class NonInscritException(Exception):
    """Quitter une partie : le joueur n'est pas inscrit à cette partie."""


class DecisionImpossibleException(Exception):
    """RG8 : décision hors de la fenêtre H-6 / H-2, ou partie qui n'est plus OUVERTE."""


class ChoixInvalideException(Exception):
    """RG8 : le choix de l'organisateur n'est ni MAINTENIR ni ANNULER."""


class NiveauIncompatibleException(Exception):
    """RG5 : le niveau du joueur n'est pas dans la fourchette de la partie."""


class DejaInscritException(Exception):
    """RG6 : le joueur est déjà inscrit à cette partie."""


class PartieCompleteException(Exception):
    """RG7 : plus aucune place libre."""


class ActionNonAutoriseeException(Exception):
    """Action réservée à l'organisateur, ou interdite à l'organisateur (ex. quitter sa propre partie)."""

# --- Annulation de reservation (UC4) ------------------------

class ReservationIntrouvableException(Exception):
    def __init__(self, reservation_id: int):
        super().__init__(
            f"Reservation {reservation_id} introuvable"
        )
        self.reservation_id = reservation_id


class ReservationDejaAnnuleeException(Exception):
    def __init__(self, reservation_id: int):
        super().__init__(
            f"La reservation {reservation_id} est deja annulee"
        )
        self.reservation_id = reservation_id


# --- UC1 – S'inscrire / s'authentifier ----------------------------------------

class InscriptionInvalideException(Exception):
    """UC1-A1 : email au mauvais format ou mot de passe trop court."""


class EmailDejaUtiliseException(Exception):
    """UC1-A2 / RG10 : un email ne peut être associé qu'à un seul compte."""


class IdentifiantsIncorrectsException(Exception):
    """UC1-A3 / RG12 : email inconnu ou mauvais mot de passe (même message dans les deux cas)."""
    def __init__(self):
        super().__init__("Email ou mot de passe incorrect")


class NonAuthentifieException(Exception):
    """UC1-A4 : jeton absent, inconnu ou révoqué."""
    def __init__(self):
        super().__init__("Authentification requise")


# --- UC4 – Payer la réservation en ligne ---------------------------------------

class ReservationNonPayableException(Exception):
    """UC4 : la réservation n'est pas EN_ATTENTE_PAIEMENT (déjà payée, annulée ou paiement en cours)."""


class PaiementRefuseException(Exception):
    """UC4-A1 : le système de paiement a refusé ; la réservation est annulée et le créneau libéré."""
    def __init__(self, reservation_id: int, motif: str | None):
        super().__init__(f"Paiement refusé pour la réservation {reservation_id}"
                         + (f" : {motif}" if motif else ""))
        self.reservation_id = reservation_id
        self.motif = motif


class PaiementIndisponibleException(Exception):
    """UC4-A2 : le système de paiement ne répond pas ; la réservation reste EN_ATTENTE_PAIEMENT."""


# --- #16 – Partage du paiement en 4 --------------------------------------------

class PartieNonPayableException(Exception):
    """#16 : la partie n'est ni COMPLETE ni MAINTENUE, ou sa réservation n'est plus en attente de paiement."""


class PartDejaPayeeException(Exception):
    """#16 : le joueur a déjà payé sa part, ou un paiement de sa part est en cours (double clic)."""


class PartRefuseeException(Exception):
    """#16 : le système de paiement a refusé la part ; le joueur peut réessayer avec un autre moyen."""
    def __init__(self, partie_id: int, joueur_id: int, motif: str | None):
        super().__init__(f"Paiement de la part du joueur {joueur_id} refusé (partie {partie_id})"
                         + (f" : {motif}" if motif else ""))
        self.partie_id = partie_id
        self.joueur_id = joueur_id
        self.motif = motif


class CompositionFigeeException(Exception):
    """#16 : une part a été payée, plus personne ne peut quitter la partie (pas de remboursement, RG3)."""


class ReservationDejaPayeeException(Exception):
    """#16 : la réservation est déjà payée en entier (UC4) ou en cours de paiement : pas de partie ouverte dessus."""

# --- UC6 : Gestion des terrains et des créneaux ----------------

class TerrainIntrouvableException(Exception):
    """UC6 : le terrain demandé n'existe pas."""

    def __init__(self, terrain_id: int):
        super().__init__(f"Terrain {terrain_id} introuvable")
        self.terrain_id = terrain_id


class TerrainDejaExistantException(Exception):
    """UC6 : un terrain porte déjà ce nom."""


class TerrainInvalideException(Exception):
    """UC6 : le nom du terrain est invalide."""

# --- UC6 : Gestion des créneaux --------------------------------

class CreneauInvalideException(Exception):
    """UC6 : les informations du créneau sont invalides."""


class CreneauReserveException(Exception):
    """UC6 : un créneau réservé ne peut pas être modifié ou supprimé."""


class CreneauNonSupprimableException(Exception):
    """UC6 : le créneau possède un historique ou une référence existante."""
