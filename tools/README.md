# tools

Render what the mod's house generator draws, without running Minecraft.

    # in the city-must-grow checkout (core is plain Java, compiles in seconds)
    JAVA_HOME=/usr/lib/jvm/java-21-openjdk ./gradlew :core:compileJava :api:compileJava
    CP=core/build/classes/java/main:api/build/classes/java/main
    javac -cp $CP -d /tmp/cls minetest/tools/HouseDump.java
    # args: out_dir, then width depth floors beds palette seed, repeated
    java -cp /tmp/cls:$CP HouseDump /tmp/houses/json  7 9 1 2 oak 1  11 13 2 4 oak_stone 2
    python minetest/tools/render_houses.py /tmp/houses/json /tmp/houses/png

Recompile HouseDump after the generator's VERSION changes: javac inlines the constant.
`render_houses.py` writes one PNG per house and a `sheet.png` with all of them, each on a
ring of grass and turned so the door's wall faces the camera.

## Layered views: the roof off, the walls off, storey by storey

`render_houses.py` shows a building from outside only. To judge what is inside it, and the outside
without what hides it, dump it with `StructureDump` (any generated type) and render its layers:

    javac -cp $CP -d /tmp/cls minetest/tools/StructureDump.java
    # args: out_dir, then type width depth floors beds palette seed, repeated
    java -cp /tmp/cls:$CP StructureDump /tmp/s/json  house 11 13 2 4 oak_stone 2  tavern 13 15 2 4 oak_stone 1
    python minetest/tools/render_layers.py /tmp/s/json /tmp/s/png

Each structure gets one sheet `<name>.png` and a folder `<name>/` with every view on its own:

| view | what it shows |
|---|---|
| `exterior`, `back` | the building as it stands, from the door's side and from behind |
| `no_roof` | the roof off, every wall standing |
| `no_walls` | the walls off: the roof, the floors and what stands on them |
| `open` | a doll's house: the roof off and the two walls towards the camera (partitions stay) |
| `interior` | only the floors, the stairs and the furniture |
| `storey N` | one per storey: that floor with all that is over it taken off |

`--views exterior,open,storeys` picks some, `--tile 32` draws bigger, `--pad`, `--cols`.

The layers come from what the generator made each cell FOR (`roles`, `indoors` and `furniture` in
the dump), never from the block: a plank roof and a plank floor are told apart, and whatever is
built over the highest room counts as roof (a tower's stone cap has no roof role). The rules are
`citymustgrow_preview_renderer.layers` (tested in `renderer/tests/test_layers.py`). A `.schem`
has no roles: for those the server's `cutaway_roof`/`cutaway_walls` (by counts) still apply.

![layers of a house](../docs/examples/layers/house_11x13_2f4b_oak_stone_2.png)
