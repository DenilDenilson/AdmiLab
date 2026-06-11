"""Small in-memory state helpers for Telegram confirmation flows."""

from __future__ import annotations

from collections.abc import Iterator, MutableMapping
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Callable

from admilab.telegram_bot.models import PendingGeneration


Clock = Callable[[], datetime]


class PendingGenerationStore(MutableMapping[int, PendingGeneration]):
    """In-memory pending-generation store with optional expiration.

    The store intentionally behaves like a plain mapping so older handler tests
    and simple runtime wiring can keep using ``chat_id in store`` and
    ``store[chat_id] = pending``.
    """

    def __init__(
        self,
        initial: MutableMapping[int, PendingGeneration] | None = None,
        *,
        ttl_seconds: int | None = None,
        clock: Clock | None = None,
    ) -> None:
        self._items: dict[int, PendingGeneration] = dict(initial or {})
        self.ttl_seconds = ttl_seconds
        self._clock = clock or (lambda: datetime.now(UTC))

    def __getitem__(self, chat_id: int) -> PendingGeneration:
        pending = self._items[chat_id]
        if self.is_expired(pending):
            del self._items[chat_id]
            raise KeyError(chat_id)
        return pending

    def __setitem__(self, chat_id: int, pending: PendingGeneration) -> None:
        self._items[chat_id] = self._with_timestamps(pending)

    def __delitem__(self, chat_id: int) -> None:
        del self._items[chat_id]

    def __iter__(self) -> Iterator[int]:
        self._purge_expired()
        return iter(self._items)

    def __len__(self) -> int:
        self._purge_expired()
        return len(self._items)

    def put(self, pending: PendingGeneration) -> PendingGeneration:
        """Store pending state and return the timestamped value."""

        stored = self._with_timestamps(pending)
        self._items[pending.chat_id] = stored
        return stored

    def get_pending(self, chat_id: int) -> PendingGeneration | None:
        """Return pending state when present and not expired."""

        try:
            return self[chat_id]
        except KeyError:
            return None

    def claim(self, chat_id: int) -> PendingGeneration | None:
        """Atomically consume pending state for one confirmation attempt."""

        status, pending = self.claim_status(chat_id)
        return pending if status == "claimed" else None

    def claim_status(self, chat_id: int) -> tuple[str, PendingGeneration | None]:
        """Consume pending state and distinguish missing from expired."""

        pending = self._items.pop(chat_id, None)
        if pending is None:
            return "missing", None
        if self.is_expired(pending):
            return "expired", None
        return "claimed", pending

    def discard(self, chat_id: int) -> bool:
        """Remove pending state and report whether anything was cleared."""

        pending = self._items.pop(chat_id, None)
        return pending is not None and not self.is_expired(pending)

    def is_expired(self, pending: PendingGeneration) -> bool:
        """Return whether a pending generation can no longer be confirmed."""

        expires_at = _parse_datetime(pending.expires_at)
        if expires_at is not None:
            return self._now() >= expires_at

        if self.ttl_seconds is None:
            return False
        created_at = _parse_datetime(pending.created_at)
        if created_at is None:
            return False
        return self._now() >= created_at + timedelta(seconds=self.ttl_seconds)

    def _with_timestamps(self, pending: PendingGeneration) -> PendingGeneration:
        now = self._now()
        created_at = pending.created_at or now.isoformat()
        expires_at = pending.expires_at
        if expires_at is None and self.ttl_seconds is not None:
            expires_at = (now + timedelta(seconds=self.ttl_seconds)).isoformat()
        if created_at == pending.created_at and expires_at == pending.expires_at:
            return pending
        return replace(pending, created_at=created_at, expires_at=expires_at)

    def _purge_expired(self) -> None:
        expired_chat_ids = [
            chat_id
            for chat_id, pending in self._items.items()
            if self.is_expired(pending)
        ]
        for chat_id in expired_chat_ids:
            del self._items[chat_id]

    def _now(self) -> datetime:
        now = self._clock()
        if now.tzinfo is None:
            return now.replace(tzinfo=UTC)
        return now


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed


__all__ = [
    "PendingGenerationStore",
]
