# ausfall.py – Die Zeilen „… geht gerade nicht“ unter dem Player und in „System prüfen“ (1.16.0, Nr. 23)
from typing import Callable, Optional

from nicegui import run, ui

import ausfaelle


def rows(box, failures: list, settings, on_done: Optional[Callable[[], None]] = None) -> None:
    """Je ausgefallenem Baustein eine Zeile: was fehlt, darunter der Grund, rechts der Knopf, der hilft."""
    box.clear()
    with box:
        for failure in failures:
            key = failure.part.key
            with ui.row().classes("w-full items-start no-wrap gap-2").mark(f"failure-{key}") as row:
                ui.icon("report_problem", color="warning").classes("q-mt-xs")
                with ui.column().classes("gap-0 col"):
                    ui.label(failure.line()).classes("text-body2 text-warning")
                    ui.label(failure.describe()).classes("text-caption text-grey-5").mark(f"failure-detail-{key}")
                ui.button(failure.part.fix or "Reparieren", icon="build",
                          on_click=lambda _, k=key, r=row: fix(k, settings, box, r, on_done)) \
                    .props("flat dense no-caps color=warning").mark(f"failure-fix-{key}") \
                    .tooltip("Neu einrichten lädt den Baustein noch einmal; Ausschalten schaltet ihn aus, bis du "
                             "ihn wieder einschaltest")
    box.set_visibility(bool(failures))


async def fix(key: str, settings, box, row, on_done: Optional[Callable[[], None]]) -> None:
    part = ausfaelle.PARTS[key]
    if part.component:
        ui.notify(f"{part.name}: richte neu ein, das kann ein paar Minuten dauern …", type="info")
    try:
        said = await run.io_bound(ausfaelle.repair, key, settings)
    except Exception as e:  # noqa: BLE001 – das Fenster soll sagen, was schiefging
        ui.notify(f"{part.name}: {e}", type="warning", multi_line=True)
        return
    ui.notify(said, type="positive", multi_line=True)
    row.delete()
    box.set_visibility(any(True for _ in box.default_slot.children))
    if on_done is not None:
        on_done()
