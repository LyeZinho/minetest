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
