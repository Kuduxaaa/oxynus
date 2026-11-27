"""
Annotation use cases on one object: read, list and set (upsert).
"""

from datetime import datetime, timezone
from typing import List

from app.core.exceptions import InvalidValueError
from app.models import Annotation, AnnotationKind
from app.repositories import AnnotationFilter
from app.schemas.annotations import AnnotationRead, AnnotationUpsert
from app.services.annotations.access import AnnotationAccess, current_actor
from app.services.annotations.serialize import annotation_read, empty_read


class AnnotationService(AnnotationAccess):
    """
    Read and write the annotation of research objects.
    """

    async def list(self, vault_id: int, criteria: AnnotationFilter) -> List[AnnotationRead]:
        """
        A vault's annotations, newest first: for table rows (`kind` and
        `ids`), or every object with a tag or a bookmark across modules.

        Args:
            vault_id: Owning vault.
            criteria: Filters and cursor.

        Returns:
            Existing annotations only; objects without one are left out.

        Raises:
            InvalidValueError: `ids` without `kind`.
        """

        await self.vault(vault_id)

        if criteria.ids and criteria.kind is None:
            raise InvalidValueError('Pass kind with ids', details={'field': 'kind'})

        return [annotation_read(annotation) for annotation in await self.annotations.search(vault_id, criteria)]

    async def get(self, vault_id: int, kind: AnnotationKind, object_id: int) -> AnnotationRead:
        """
        One object's annotation.

        Args:
            vault_id: Owning vault.
            kind: Object kind.
            object_id: Object id.

        Returns:
            The annotation, or the empty state when there is none.

        Raises:
            NotFoundError: The object does not exist in this vault.
        """

        await self.vault(vault_id)
        await self.require_object(vault_id, kind, object_id)

        found = await self.annotations.for_objects(vault_id, kind, [object_id])

        return annotation_read(found[0]) if found else empty_read(vault_id, kind, object_id)

    async def set(self, vault_id: int, kind: AnnotationKind, object_id: int, payload: AnnotationUpsert) -> AnnotationRead:
        """
        Create, change or remove an object's annotation.

        Only the fields sent change: `bookmarked: null` keeps the bookmark,
        `note: null` (or empty) removes the note and `tag_ids` replaces the
        tags (`null` removes them). An annotation left with nothing is
        deleted. The writer is recorded as `actor`.

        Args:
            vault_id: Owning vault.
            kind: Object kind.
            object_id: Object id.
            payload: Fields to change.

        Returns:
            The annotation after the change (the empty state if deleted).

        Raises:
            NotFoundError: The object does not exist in this vault.
            InvalidValueError: A tag does not belong to this vault.
        """

        await self.vault(vault_id)
        await self.require_object(vault_id, kind, object_id)

        sent = payload.model_fields_set
        tags = await self.vault_tags(vault_id, payload.tag_ids or []) if 'tag_ids' in sent else None
        found = await self.annotations.for_objects(vault_id, kind, [object_id])
        annotation = found[0] if found else Annotation(vault_id=vault_id, object_kind=kind, object_id=object_id, bookmarked=False, tags=[])

        if payload.bookmarked is not None:
            annotation.bookmarked = payload.bookmarked

        if 'note' in sent:
            annotation.note = payload.note

        if tags is not None:
            annotation.tags = tags

        annotation.actor = current_actor()
        annotation.updated_at = datetime.now(timezone.utc)

        result = await self._store(annotation, persisted=bool(found))

        await self.commit()
        await self.annotations_changed(vault_id, kind, [result])

        return result

    async def _store(self, annotation: Annotation, persisted: bool) -> AnnotationRead:
        """
        Save a changed annotation, or delete it when nothing is left.

        Returns:
            Its representation after the change.
        """

        if annotation.empty:
            if persisted:
                await self.annotations.delete(annotation)

            return empty_read(annotation.vault_id, annotation.object_kind, annotation.object_id)

        if persisted:
            await self.session.flush()
            await self.session.refresh(annotation)

        else:
            await self.annotations.add(annotation)

        return annotation_read(annotation)
