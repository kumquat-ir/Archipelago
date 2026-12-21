import dataclasses
from .interpreter import LispState, LispSymbol
from typing import Any
import re

def noop(*_args, **_kwargs): pass

@dataclasses.dataclass
class ItemInfo:
    name: str
    id: int
    decryptor_id: str | None = None
    card_id: int | None = None
    phase_amount: int | None = None

@dataclasses.dataclass
class LocationInfo:
    name: str
    id: int | None
    region: str
    coords: list[int] | None = None
    include_option: str | None = None
    condition: str | None = None
    decryptor_id: str | None = None
    card_id: int | None = None
    ambush_coords: list[int] | None = None
    health_upgrade_id: str | None = None
    phase_upgrade_id: str | None = None
    orb_id: str | None = None

@dataclasses.dataclass
class RegionInfo:
    name: str
    connections: dict[str, str | None]

def item(name: str, id: int, *_args, decryptor_id: str | None = None, card_id: int | None = None, phase_amount: int | None = None, **_kwargs) -> ItemInfo:
    return ItemInfo(name, id, decryptor_id, card_id, phase_amount)

decryptor_names: dict[str, str] = {}
card_names: dict[str, int] = {}

def item_list(*items: ItemInfo) -> tuple[dict[int, str], dict[int, int], dict[int, int]]:
    decryptor_ids: dict[int, str] = {}
    card_ids: dict[int, int] = {}
    phase_refills: dict[int, int] = {}

    for item in items:
        if item.decryptor_id is not None:
            decryptor_ids[item.id] = item.decryptor_id
            decryptor_names[item.name] = item.decryptor_id
        elif item.card_id is not None:
            card_ids[item.id] = item.card_id
            card_names[item.name] = item.card_id
        elif item.phase_amount is not None:
            phase_refills[item.id] = item.phase_amount

    return (decryptor_ids, card_ids, phase_refills)

def location(name: str, id: int, *_args,
             region: str,
             condition: str | None = None,
             coords: list[int] | None = None,
             include_option: str | None = None,
             decryptor_id: str | None = None,
             card_id: int | None = None,
             ambush_coords: list[int] | None = None,
             health_upgrade_id: str | None = None,
             phase_upgrade_id: str | None = None,
             orb_id: str | None = None,
             **_kwargs) -> LocationInfo:
    return LocationInfo(name, id, region, coords, include_option, condition, decryptor_id, card_id, ambush_coords, health_upgrade_id, phase_upgrade_id, orb_id)

def location_list(*locations: LocationInfo):
    location_rules: dict[tuple[int, ...], list[str | None]] = {}
    location_completion: dict[tuple[int, ...], dict[int, str | None]] = {}
    decryptor_ids: dict[str, int] = {}
    card_ids: dict[int, int] = {}
    ambush_locations: dict[tuple[int, int], int] = {}
    health_locations: dict[str, int] = {}
    phase_locations: dict[str, int] = {}
    orb_locations: dict[str, int] = {}

    for location in locations:
        coords = tuple(location.coords or location.ambush_coords or (-1, -1))
        prefix = ""
        if location.id is not None:
            location_completion.setdefault(coords, {})[location.id] = location.include_option
            prefix += f"!found({location.id}) && "
            if location.include_option is not None:
                prefix += f"option(\"{location.include_option}\", true) && "

        location_rules.setdefault(coords, []).append(
             prefix + region_access(location.region) + " && " + (location.condition or "true")
        )

        if location.id is None:
            pass
        elif location.decryptor_id is not None:
            decryptor_ids[location.decryptor_id] = location.id
        elif location.card_id is not None:
            card_ids[location.card_id] = location.id
        elif location.ambush_coords is not None:
            ambush_locations[(location.ambush_coords[0], location.ambush_coords[1])] = location.id
        elif location.health_upgrade_id is not None:
            health_locations[location.health_upgrade_id] = location.id
        elif location.phase_upgrade_id is not None:
            phase_locations[location.phase_upgrade_id] = location.id
        elif location.orb_id is not None:
            orb_locations[location.orb_id] = location.id

    return (location_rules, location_completion, decryptor_ids, card_ids, ambush_locations, health_locations, phase_locations, orb_locations)

def item_condition(item: str) -> str:
    if item in decryptor_names:
        return f"Vars.abilityKnown(Decryptor.ID.{decryptor_names[item]})"
    elif item in card_names:
        return f"Vars.creatureCardFound({card_names[item]})"
    else:
        return "???"

def logic_data(regions, locations, **_kwargs):
    return (regions, locations)

def items(*names: str) -> str:
    names = tuple([item_condition(n) for n in names])
    return _and(*names)

def any_item(*names: str) -> str:
    names = tuple([item_condition(n) for n in names])
    return _or(*names)

def region_access(name: str) -> str:
    return f'region("{name}")'

entrances_to_generate: list[tuple[str, str]] = []
def entrance_access(from_region: str, to_region: str) -> str:
    entrances_to_generate.append((from_region, to_region))
    return f'entrance(("{from_region}", "{to_region}"))'

def _and(*args: str) -> str:
    return f"({" && ".join(args)})"

def _or(*args: str) -> str:
    return f"({" || ".join(args)})"

def _true() -> str:
    return "true"

def option(option: LispSymbol, value: Any) -> str:
    return f"option(\"{re.sub(r'([a-z])([A-Z])', r'\1_\2', option[:]).lower()}\", {str(value).lower()})"

def connection(to: str, condition: str | None = None) -> tuple[str, str | None]:
    return (to, condition)

def region(name: str, *connections: tuple[str, str | None]) -> RegionInfo:
    return RegionInfo(name, dict(connections))

def region_list(*regions: RegionInfo) -> tuple[dict[str, dict[str, str | None]], dict[str, str | None]]:
    reverse_connections: dict[str, dict[str, str | None]] = {}
    entrances: dict[str, str | None] = {}
    for region in regions:
        for connection in region.connections:
            reverse_connections.setdefault(connection, {})[region.name] = region.connections[connection]
            if (region.name, connection) in entrances_to_generate:
                entrances[f"(\"{region.name}\", \"{connection}\")"] = region_access(region.name) + " && " + (region.connections[connection] or "true")

    return ({region.name: reverse_connections.get(region.name, {}) for region in regions},
            entrances)

def event(location_name: str, item_name: str, region: str, coords: list[int], condition: str | None = None, **_kwargs) -> LocationInfo:
    return LocationInfo(location_name, None, region, coords, condition, None, item_name, None)

def use() -> None:
    global entrances_to_generate, decryptor_names, card_names
    LispState.reset()
    entrances_to_generate = []
    decryptor_names = {}
    card_names = {}
    LispState.register_global(noop, "if-option")
    LispState.register_global(item)
    LispState.register_global(item_list, "item-list")
    LispState.register_global(items)
    LispState.register_global(any_item, "any-item")
    LispState.register_global(region_access, "region?")
    LispState.register_global(entrance_access, "entrance?")
    LispState.register_global(_and, "and")
    LispState.register_global(_or, "or")
    LispState.register_global(_true, "true")
    LispState.register_global(option)
    LispState.register_global(connection, "->")
    LispState.register_global(region)
    LispState.register_global(region_list, "region-list")
    LispState.register_global(location)
    LispState.register_global(event)
    LispState.register_global(location_list, "location-list")
    LispState.register_global(logic_data, "logic-data")
