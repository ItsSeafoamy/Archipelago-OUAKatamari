from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Location
from rule_builder.rules import HasAny
from math import floor
from . import collectionsanity_data, game_data
from .options import Collectionsanity, CollectionsanityCowbearLogic
from .rules import CollectionRule

if TYPE_CHECKING:
    from .world import OUAKatamariWorld

locations_all = {}


class OUAKatamariLocation(Location):
    game = "Once Upon a Katamari"


def define_locations() -> None:
    # level based locations
    for level_name, level_data in game_data.data.items():
        locations_all[f"{level_name} - Clear"] = level_data["id"] + game_data.LEVEL_OFFSET
        locations_all[f"{level_name} - Planet"] = level_data["id"] + game_data.PLANET_OFFSET

        for cousin_name, cousin_id in level_data["cousins"].items():
            locations_all[f"{level_name} - Cousin: {cousin_name}"] = cousin_id + game_data.COUSIN_OFFSET

        for present_name, present_id in level_data["present"].items():
            locations_all[f"{level_name} - Present"] = present_id + game_data.PRESENT_OFFSET

        if "crown_index" in level_data:
            for i in range(3):
                locations_all[f"{level_name} - Crown {str(i+1)}"] = level_data["crown_index"] + i + game_data.CROWN_OFFSET

        if "meteor_time" in level_data:
            locations_all[f"{level_name} - Meteor (<{level_data["meteor_time"]})"] = level_data["id"] + game_data.METEOR_OFFSET

    # collectionsanity locations
    count = 0
    for object_name, object_data in collectionsanity_data.object_data.items():
        count += 1
        locations_all[f"Collectionsanity: {object_name}"] = object_data["id"] + game_data.COLLECTIONSANITY_INDIVIDUAL_OFFSET
        locations_all[f"Collectionsanity: {count} objects"] = count + game_data.COLLECTIONSANITY_MILESTONE_OFFSET


def create_locations(world: OUAKatamariWorld) -> None:
    for level_name, level_data in game_data.data.items():
        if level_name not in world.included_levels: continue

        region = world.get_region(level_name)

        # level clear check
        loc = OUAKatamariLocation(
            world.player,
           f"{level_name} - Clear",
            level_data["id"] + game_data.LEVEL_OFFSET,
            region
        )
        region.locations.append(loc)

        # planet check
        if world.options.planet_clear:
            loc = OUAKatamariLocation(
                world.player,
                f"{level_name} - Planet",
                level_data["id"] + game_data.PLANET_OFFSET,
                region
            )
            loc.place_locked_item(world.create_item("Planet"))
            region.locations.append(loc)

        # cousin checks
        if world.options.cousins:
            for cousin_name, cousin_id in level_data["cousins"].items():
                loc = OUAKatamariLocation(
                    world.player,
                    f"{level_name} - Cousin: {cousin_name}",
                    cousin_id + game_data.COUSIN_OFFSET,
                    region
                )
                region.locations.append(loc)

        # present checks
        if world.options.presents:
            for present_name, present_id in level_data["present"].items():
                loc = OUAKatamariLocation(
                    world.player,
                    f"{level_name} - Present",
                    present_id + game_data.PRESENT_OFFSET,
                    region
                )
                region.locations.append(loc)

        # crown checks
        if world.options.crowns and "crown_index" in level_data:
            for i in range(3):
                loc = OUAKatamariLocation(
                    world.player,
                    f"{level_name} - Crown {str(i+1)}",
                    level_data["crown_index"] + i + game_data.CROWN_OFFSET,
                    region
                )
                region.locations.append(loc)

        # meteor checks
        if world.options.meteors and "meteor_time" in level_data:
            loc = OUAKatamariLocation(
                world.player,
                f"{level_name} - Meteor (<{level_data["meteor_time"]})",
                level_data["id"] + game_data.METEOR_OFFSET,
                region
            )
            region.locations.append(loc)

    # collectionsanity
    if world.options.collectionsanity.value != Collectionsanity.option_disabled:
        region = world.get_region("Menu")
        collectionsanity_locations = []

        # shuffle objects order in individual mode for easy sampling
        # unnecessary for milestones so lets not waste effort randomizing there
        if world.options.collectionsanity.value == Collectionsanity.option_individual:
            collectionsanity_objects = list(collectionsanity_data.object_data.items())
            world.random.shuffle(collectionsanity_objects)
        else:
            collectionsanity_objects = collectionsanity_data.object_data.items()

        required = 0
        for object_name, object_data in collectionsanity_objects:
            if (world.options.collectionsanity.value == Collectionsanity.option_individual
                    and world.options.collectionsanity_individual_checks.value <= len(collectionsanity_locations)
                    and not getattr(world.multiworld, "generation_is_fake", False)
            ):
                break

            levels = []
            for level_name in object_data["levels"]:
                if level_name not in world.included_levels: continue
                if level_name == "That Hole...": continue
                if level_name == "Cowbear Pasture":
                    if world.options.collectionsanity_cowbear_logic.value == CollectionsanityCowbearLogic.option_exclude_all:
                        continue
                    if world.options.collectionsanity_cowbear_logic.value == CollectionsanityCowbearLogic.option_exclude_cowbears:
                        if object_data["cowbear"]: continue

                levels.append(level_name)

            if not levels: continue

            if world.options.collectionsanity.value == Collectionsanity.option_individual:
                loc = OUAKatamariLocation(
                    world.player,
                    f"Collectionsanity: {object_name}",
                    object_data["id"] + game_data.COLLECTIONSANITY_INDIVIDUAL_OFFSET,
                    region
                )

                region.locations.append(loc)
                world.set_rule(loc, HasAny(*levels))
                collectionsanity_locations.append(loc)
            else: # milestones
                required += 1
                count = required - world.options.collectionsanity_out_of_logic.value

                if count > 0 and count % world.options.collectionsanity_milestones.value == 0:
                    loc = OUAKatamariLocation(
                        world.player,
                        f"Collectionsanity: {count} objects",
                        count + game_data.COLLECTIONSANITY_MILESTONE_OFFSET,
                        region
                    )

                    region.locations.append(loc)
                    world.set_rule(loc, CollectionRule(required, world.options.collectionsanity_cowbear_logic.value))
                    collectionsanity_locations.append(loc)

        local_fill_count = floor(len(collectionsanity_locations) * (world.options.collectionsanity_local_fill.value / 100.0))
        world.random.shuffle(collectionsanity_locations)

        while local_fill_count > 0:
            loc = collectionsanity_locations.pop()
            loc.place_locked_item(world.create_item("Stardust"))
            local_fill_count -= 1
