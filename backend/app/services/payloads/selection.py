"""
Resolve a bulk selection to item ids.
"""

from typing import List

from app.models import PayloadCollection
from app.repositories import PayloadItemRepository
from app.schemas.payloads import ItemSelection


async def selected_ids(items: PayloadItemRepository, collection: PayloadCollection, selection: ItemSelection) -> List[int]:
    """
    The ids of the selected items of one collection.

    Ids of other collections are ignored, so a selection can never touch
    another collection's items; ranges are read in the current order.

    Args:
        items: Item repository of the unit of work.
        collection: Collection entity.
        selection: Ids and index ranges (`all` is handled by the caller).

    Returns:
        Distinct item ids, ids first, then ranges in order.
    """

    ids = [item.id for item in await items.in_collection(collection.id, selection.ids)] if selection.ids else []

    for span in selection.ranges:
        ids += await items.ids_in_range(collection.id, span.start, span.end)

    return list(dict.fromkeys(ids))
