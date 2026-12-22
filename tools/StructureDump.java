import com.devscafe.citymustgrow.core.building.Placement;
import com.devscafe.citymustgrow.core.structure.*;
import java.nio.file.*;
import java.util.*;

/**
 * Dumps any generated structure as a JSON grid for render_houses.py.
 *
 * args: out_dir, then groups of 7: type width depth floors beds palette seed
 * (the version is the generator's current one, looked up by type, so no recompiling on a bump).
 */
public class StructureDump {
    public static void main(String[] args) throws Exception {
        Path outDir = Path.of(args[0]);
        Files.createDirectories(outDir);
        for (int i = 1; i + 6 < args.length + 1; i += 7) {
            String type = args[i];
            int width = Integer.parseInt(args[i + 1]);
            int depth = Integer.parseInt(args[i + 2]);
            int floors = Integer.parseInt(args[i + 3]);
            int beds = Integer.parseInt(args[i + 4]);
            String paletteKey = args[i + 5];
            long seed = Long.parseLong(args[i + 6]);
            var generator = Structures.generator(type).orElseThrow(() -> new IllegalArgumentException("no generator " + type));
            var recipe = new StructureRecipe(type, generator.version(), width, depth, floors, beds, paletteKey, seed);
            String name = type + "_" + width + "x" + depth + "_" + floors + "f" + beds + "b_" + paletteKey + "_" + seed;
            var outcome = Structures.generate(recipe);
            if (!(outcome instanceof Outcome.Built built)) {
                System.out.println("SKIP " + name + ": " + outcome);
                continue;
            }
            var emission = Emission.of(built.plan(), Palettes.find(paletteKey).orElseThrow());
            var blueprint = emission.blueprint();
            var states = emission.states();
            int w = blueprint.width(), h = blueprint.height(), d = blueprint.depth();
            String[][][] grid = new String[h][d][w];
            for (Placement p : blueprint.placements()) {
                grid[p.y()][p.z()][p.x()] = p.state() == Placement.NO_STATE ? "minecraft:grass_block" : states.get(p.state());
            }
            var json = new StringBuilder();
            json.append("{\"width\":").append(w).append(",\"height\":").append(h).append(",\"depth\":").append(d)
                    .append(",\"recipe\":\"").append(recipe.id()).append("\",\"front\":\"").append(blueprint.front())
                    .append("\",\"grid\":[");
            for (int y = 0; y < h; y++) {
                json.append(y > 0 ? "," : "").append('[');
                for (int z = 0; z < d; z++) {
                    json.append(z > 0 ? "," : "").append('[');
                    for (int x = 0; x < w; x++) {
                        String block = grid[y][z][x];
                        json.append(x > 0 ? "," : "").append('"').append(block == null ? "" : block).append('"');
                    }
                    json.append(']');
                }
                json.append(']');
            }
            json.append("]");
            // What each cell is for and which cells are indoors: the layered views (render_layers.py)
            // take the roof or the walls off by role, never by the block a role became.
            var cells = built.plan().grid();
            var indoors = Indoors.of(built.plan());
            json.append(",\"roles\":[");
            for (int y = 0; y < h; y++) {
                json.append(y > 0 ? "," : "").append('[');
                for (int z = 0; z < d; z++) {
                    json.append(z > 0 ? "," : "").append('[');
                    for (int x = 0; x < w; x++) {
                        json.append(x > 0 ? "," : "").append('"').append(cells.role(x, y, z).name()).append('"');
                    }
                    json.append(']');
                }
                json.append(']');
            }
            json.append("],\"indoors\":[");
            boolean first = true;
            for (var cell : indoors) {
                json.append(first ? "" : ",").append('[').append(cell.x()).append(',').append(cell.y()).append(',')
                        .append(cell.z()).append(']');
                first = false;
            }
            json.append("],\"furniture\":[");
            first = true;
            for (Role role : Role.values()) {
                if (role.matter() == Role.Matter.FURNITURE) {
                    json.append(first ? "" : ",").append('"').append(role.name()).append('"');
                    first = false;
                }
            }
            json.append("]}");
            Files.writeString(outDir.resolve(name + ".json"), json.toString());
            System.out.println("WROTE " + name + " " + w + "x" + h + "x" + d + " front=" + blueprint.front());
        }
    }
}
