"""Consulta de versiones por vigencia y fecha de conocimiento."""
from dataclasses import dataclass
from datetime import date


def _day(value):
    if not isinstance(value, str) or len(value) != 10:
        raise ValueError("Fecha ISO AAAA-MM-DD requerida")
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("Fecha ISO AAAA-MM-DD requerida")
    return parsed


@dataclass(frozen=True)
class CitationVersion:
    document_id: str
    version: str
    text: str
    valid_from: str
    recorded_from: str
    valid_to: str | None = None
    recorded_to: str | None = None

    def __post_init__(self):
        if not self.document_id or not self.version or not self.text:
            raise ValueError("Identificador, versión y texto requeridos")
        for start, end in ((self.valid_from, self.valid_to), (self.recorded_from, self.recorded_to)):
            first = _day(start)
            if end is not None and _day(end) <= first:
                raise ValueError("Los intervalos deben ser no vacíos")


def lookup(versions, document_id, *, valid_on, known_on):
    """Los intervalos incluyen el inicio y excluyen el final."""
    valid, known = _day(valid_on), _day(known_on)
    matches = [v for v in versions if v.document_id == document_id
               and _day(v.valid_from) <= valid and (v.valid_to is None or valid < _day(v.valid_to))
               and _day(v.recorded_from) <= known and (v.recorded_to is None or known < _day(v.recorded_to))]
    if len(matches) > 1:
        raise ValueError("Versiones ambiguas para las fechas solicitadas")
    return matches[0] if matches else None


def verify_quote(versions, document_id, quote, *, valid_on, known_on):
    if not isinstance(quote, str) or not quote.strip():
        raise ValueError("Cita no vacía requerida")
    found = lookup(versions, document_id, valid_on=valid_on, known_on=known_on)
    if found is None:
        return {"status": "unresolved", "version": None}
    return {"status": "exact" if quote in found.text else "mismatch", "version": found.version}
