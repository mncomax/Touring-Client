"""Custom Exceptions für den Routing-Service."""
from __future__ import annotations


class RoutingError(Exception):
    """Basis-Exception für alle Routing-Fehler."""


class NoRouteFoundError(RoutingError):
    """OSRM konnte keine Route zwischen den gegebenen Koordinaten finden (Code != 'Ok')."""

    def __init__(self, message: str = "Keine Route gefunden") -> None:
        super().__init__(message)


class RoutingBackendUnavailableError(RoutingError):
    """Weder Self-Hosted- noch Cloud-Backend sind erreichbar."""

    def __init__(self, self_hosted_error: str, cloud_error: str | None = None) -> None:
        self.self_hosted_error = self_hosted_error
        self.cloud_error = cloud_error
        detail = f"Self-Hosted OSRM nicht erreichbar: {self_hosted_error}"
        if cloud_error:
            detail += f" | Cloud-Fallback fehlgeschlagen: {cloud_error}"
        else:
            detail += " | Kein Cloud-Fallback konfiguriert."
        super().__init__(detail)


class GeocodingError(RoutingError):
    """Fehler beim Geocoding-Request (nicht: 0 Ergebnisse, das ist kein Error)."""
