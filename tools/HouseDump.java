import com.devscafe.citymustgrow.core.structure.*;
import com.devscafe.citymustgrow.core.building.Placement;
import java.nio.file.*;
import java.util.*;

/** Dumps generated houses (stack-top generator: floors, beds, tiered palettes) as JSON grids. */
public class HouseDump {
    record Job(int width, int depth, int floors, int beds, String palette, long seed) {}

    public static void main(String[] args) throws Exception {
        Path outDir = Path.of(args[0]);
        Files.createDirectories(outDir);
        List<Job> jobs = new ArrayList<>();
        for (int i = 1; i + 5 < args.length + 1; i += 6) {
            jobs.add(new Job(Integer.parseInt(args[i]), Integer.parseInt(args[i + 1]), Integer.parseInt(args[i + 2]),
                    Integer.parseInt(args[i + 3]), args[i + 4], Long.parseLong(args[i + 5])));
        }
        for (Job job : jobs) {
            var recipe = new StructureRecipe(HouseGenerator.TYPE, HouseGenerator.VERSION, job.width(), job.depth(),
                    job.floors(), job.beds(), job.palette(), job.seed());
            String name = "house_" + job.width() + "x" + job.depth() + "_" + job.floors() + "f" + job.beds() + "b_"
                    + job.palette() + "_" + job.seed();
            var outcome = Structures.generate(recipe);
            if (!(outcome instanceof Outcome.Built built)) {
                System.out.println("SKIP " + name + ": " + outcome);
                continue;
            }
            var palette = Palettes.find(job.palette()).orElseThrow();
            var emission = Emission.of(built.plan(), palette);
            var blueprint = emission.blueprint();
            var states = emission.states();
            int w = blueprint.width(), h = blueprint.height(), d = blueprint.depth();
            String[][][] grid = new String[h][d][w];
            for (Placement p : blueprint.placements()) {
                grid[p.y()][p.z()][p.x()] = p.state() == Placement.NO_STATE ? "minecraft:grass_block" : states.get(p.state());
            }
            StringBuilder json = new StringBuilder();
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
            json.append("]}");
            Files.writeString(outDir.resolve(name + ".json"), json.toString());
            System.out.println("WROTE " + name + " " + w + "x" + h + "x" + d + " front=" + blueprint.front());
        }
    }
}
