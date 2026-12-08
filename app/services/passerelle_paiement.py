"""UC4 – Passerelle vers le système de paiement externe.

Le service de paiement ne dépend que de l'interface `PasserellePaiement` : on peut
brancher un vrai prestataire plus tard sans toucher à la logique métier, et les tests
la remplacent par un bouchon.

`PasserelleSimulee` est utilisée par défaut (aucun prestataire réel dans ce projet) :
- jeton "tok_refuse"       -> paiement refusé (fonds insuffisants)
- jeton "tok_indisponible" -> le système de paiement ne répond pas
- tout autre jeton         -> paiement accepté
"""
import uuid
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ResultatPaiement:
    accepte: bool
    transaction_id: str | None = None
    motif: str | None = None


class SystemePaiementIndisponible(Exception):
    """Le système de paiement externe n'a pas répondu (panne, délai dépassé)."""


class PasserellePaiement(Protocol):
    def debiter(self, montant: float, reference: str, jeton_paiement: str) -> ResultatPaiement:
        """Débite `montant` ; `reference` identifie la réservation chez le prestataire.

        `jeton_paiement` représente le moyen de paiement (carte tokenisée côté client) :
        l'API ne reçoit jamais de numéro de carte.
        Lève SystemePaiementIndisponible si le prestataire ne répond pas.
        """
        ...


class PasserelleSimulee:
    def debiter(self, montant: float, reference: str, jeton_paiement: str) -> ResultatPaiement:
        if jeton_paiement == "tok_indisponible":
            raise SystemePaiementIndisponible("Système de paiement indisponible")
        if jeton_paiement == "tok_refuse":
            return ResultatPaiement(accepte=False, motif="Fonds insuffisants")
        return ResultatPaiement(accepte=True, transaction_id=f"sim_{uuid.uuid4().hex[:12]}")
